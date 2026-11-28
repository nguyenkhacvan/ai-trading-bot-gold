"""Kiểm chứng bằng tay 1 giao dịch QM-01: tự tính lại EMA/ATR/tín hiệu/lot/P&L
bằng công thức độc lập (không dùng hàm của src) rồi đối chiếu với engine.

Chạy:  .venv/bin/python -m scripts.verify_trade [MARKET]
  MARKET mặc định XAUUSD (bản v1); v3 thêm USOIL (dầu) và BTCUSD để kiểm
  chứng tay 1 giao dịch trên thị trường mới, dùng contract_size và số ngày
  năm hoá của thị trường đó từ config.
In ra bảng đối chiếu và kết luận KHỚP / LỆCH từng hạng mục.
"""

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import config, data_loader, strategies
from src.backtest import run_backtest


def manual_ema(close: pd.Series, period: int) -> pd.Series:
    """EMA tính tay bằng vòng lặp (alpha = 2/(n+1)), không dùng pandas ewm."""
    alpha = 2.0 / (period + 1)
    out = pd.Series(np.nan, index=close.index, dtype=float)
    prev = close.iloc[0]
    out.iloc[0] = prev
    for i in range(1, len(close)):
        prev = alpha * close.iloc[i] + (1 - alpha) * prev
        out.iloc[i] = prev
    return out


def manual_atr(high, low, close, period=14):
    """ATR Wilder tính tay — cùng định nghĩa với src: làm trơn ewm alpha=1/n
    từ TR đầu tiên (TR[0] = High-Low vì chưa có giá đóng trước đó)."""
    tr = pd.Series(np.nan, index=close.index, dtype=float)
    tr.iloc[0] = high.iloc[0] - low.iloc[0]
    for i in range(1, len(close)):
        tr.iloc[i] = max(high.iloc[i] - low.iloc[i],
                         abs(high.iloc[i] - close.iloc[i - 1]),
                         abs(low.iloc[i] - close.iloc[i - 1]))
    atr = pd.Series(np.nan, index=close.index, dtype=float)
    atr.iloc[0] = tr.iloc[0]
    for i in range(1, len(close)):
        atr.iloc[i] = (atr.iloc[i - 1] * (period - 1) + tr.iloc[i]) / period
    return atr, tr


def main(market: str = "XAUUSD"):
    spec = config.MARKETS[market]
    cs = spec["contract_size"]
    dpy = spec["days_per_year"]
    df = data_loader.load_or_download(market)
    sig = strategies.qm01_trend_ema(df, days_per_year=dpy)
    res = run_backtest(sig, "QM-01", "1x", config.FEE_BPS_1X,
                       contract_size=cs, market_key=market)
    assert res.trades, "Không có lệnh nào để kiểm chứng!"
    t = res.trades[0]
    print(f"[{market}] Lệnh đầu tiên của engine: vào {t.entry_date.date()} @ "
          f"{t.entry_price:.2f}, ra {t.exit_date.date()} @ {t.exit_price:.2f} "
          f"({t.exit_reason}), {t.lots} lot, P/L ròng {t.pnl_net:.2f} USD")

    # --- Tính tay tại phiên tín hiệu (phiên trước ngày vào lệnh) ---
    idx = df.index.get_indexer([t.entry_date], method="bfill")[0]
    sig_idx = idx - 1
    sig_day = df.index[sig_idx]
    close = df["Close"]
    ema20_m = manual_ema(close, 20)
    ema100_m = manual_ema(close, 100)
    atr_m, _ = manual_atr(df["High"], df["Low"], close, 14)

    print("\n--- Đối chiếu tại phiên tín hiệu", sig_day.date(), "---")
    checks = []
    for name, manual, engine in [
        ("EMA20", ema20_m.iloc[sig_idx], sig.iloc[sig_idx]["ema20"]),
        ("EMA100", ema100_m.iloc[sig_idx], sig.iloc[sig_idx]["ema100"]),
        ("ATR14", atr_m.iloc[sig_idx], sig.iloc[sig_idx]["atr14"]),
    ]:
        ok = abs(manual - engine) < 0.01
        checks.append(ok)
        print(f"  {name}: tay={manual:.4f} | engine={engine:.4f} | "
              f"{'KHỚP' if ok else 'LỆCH'}")
    signal_m = ema20_m.iloc[sig_idx] > ema100_m.iloc[sig_idx]
    ok = signal_m == bool(sig.iloc[sig_idx]["enter"])
    checks.append(ok)
    print(f"  Tín hiệu vào (EMA20>EMA100): tay={signal_m} | engine={bool(sig.iloc[sig_idx]['enter'])} | "
          f"{'KHỚP' if ok else 'LỆCH'}")

    # --- Tính tay cỡ lệnh ---
    entry = df.iloc[idx]["Open"]
    sl_dist = 2.5 * atr_m.iloc[sig_idx]
    sl = entry - sl_dist
    equity_at_entry = config.INITIAL_EQUITY  # lệnh đầu tiên, vốn chưa đổi
    raw_lots = (equity_at_entry * 0.01) / (sl_dist * cs)
    lots_m = math.floor(raw_lots / 0.01) * 0.01
    vol = df["Close"].pct_change().rolling(30).std().iloc[sig_idx] * np.sqrt(dpy)
    vol_factor = min(1.0, 0.12 / vol) if vol > 0 else 1.0
    lots_m = math.floor(lots_m * vol_factor / 0.01) * 0.01
    print("\n--- Đối chiếu cỡ lệnh ---")
    print(f"  Giá vào (Open phiên sau): {entry:.2f}")
    print(f"  SL = {entry:.2f} - 2,5xATR({atr_m.iloc[sig_idx]:.2f}) = {sl:.2f}")
    print(f"  Lot thô theo rủi ro 1%: {raw_lots:.4f} -> làm tròn xuống: {math.floor(raw_lots/0.01)*0.01:.2f}")
    print(f"  Vol 30 phiên năm hoá ({dpy} ngày): {vol*100:.1f}% -> hệ số vol: {vol_factor:.3f}")
    print(f"  Lot tay tính: {lots_m:.2f} | engine: {t.lots:.2f} | "
          f"{'KHỚP' if abs(lots_m - t.lots) < 0.005 else 'LỆCH'}")
    checks.append(abs(lots_m - t.lots) < 0.005)

    # --- Tính tay P/L ---
    fee_rate = (8 + 2) / 10000
    units = t.lots * cs
    gross_m = units * (t.exit_price - t.entry_price)
    fees_m = units * t.entry_price * fee_rate + units * t.exit_price * fee_rate
    pnl_m = gross_m - fees_m
    print("\n--- Đối chiếu P/L ---")
    print(f"  P/L gộp tay: {gross_m:.2f} | engine: {t.pnl_gross:.2f}")
    print(f"  Phí tay: {fees_m:.2f} | engine: {t.fees:.2f}")
    print(f"  P/L ròng tay: {pnl_m:.2f} | engine: {t.pnl_net:.2f} | "
          f"{'KHỚP' if abs(pnl_m - t.pnl_net) < 0.05 else 'LỆCH'}")
    checks.append(abs(pnl_m - t.pnl_net) < 0.05)
    checks.append(abs(gross_m - t.pnl_gross) < 0.05)

    print("\nKẾT LUẬN:", "TẤT CẢ KHỚP ✓" if all(checks) else "CÓ MỤC LỆCH — CẦN XEM LẠI")
    return all(checks)


if __name__ == "__main__":
    market = sys.argv[1] if len(sys.argv) > 1 else "XAUUSD"
    ok = main(market)
    sys.exit(0 if ok else 1)
