"""Phân tích kiểm chứng v2: ngưỡng vốn, Monte Carlo, stress test, OOS, độ nhạy.

Module này chứa các phép đo "giới hạn" mà đợt kiểm thử v1 chưa làm kỹ:
- Vốn tối thiểu từng phương pháp từng năm (công thức giải tích + kiểm
  chứng bằng backtest thật).
- Monte Carlo xáo trộn thứ tự lệnh (permutation + bootstrap).
- Stress test giai đoạn vàng điều chỉnh mạnh cuối 2026.
- Đánh giá out-of-sample (năm 2026 giữ riêng, không dùng để chỉnh gì).
- Độ nhạy phí / trượt giá / tham số (chạy trên dữ liệu tới 2025).

Mọi con số trong module này đều tính từ dữ liệu và engine thật, không
ước lượng bằng tay.
"""

import math

import numpy as np
import pandas as pd

from . import config
from .backtest import run_backtest


# ----------------------------------------------------------------- vốn tối thiểu
def required_equity(entry: float, sl_dist: float, risk_pct: float,
                    vol_factor: float, contract_size: float = 100.0,
                    min_lot: float = 0.01,
                    max_exposure_pct: float = config.MAX_EXPOSURE_PCT) -> float:
    """Vốn tối thiểu (giải tích) để một tín hiệu vào lệnh được.

    Engine làm tròn lot HAI lần (xem risk_manager.lots_from_risk rồi
    backtest.run_backtest): lần 1 theo rủi ro (floor về bội min_lot),
    lần 2 sau khi nhân hệ số vol. Muốn lots cuối >= min_lot cần số bước
    lot sau lần 1 là k sao cho floor(k*vol_factor) >= 1, tức
    k >= ceil(1/vol_factor). Do đó:
    - Ràng buộc rủi ro: E >= ceil(1/vol_factor)*min_lot*sl_dist*cs/risk_pct
    - Ràng buộc phơi nhiễm: E >= min_lot*cs*entry/max_exposure_pct
    Trả về max của hai ràng buộc; inf nếu vol_factor = 0 hoặc sl_dist <= 0
    (không thể vào lệnh với bất kỳ vốn nào).
    Hệ quả thực tế: khi vol_factor < 1 (biến động cao), làm tròn kép làm
    vốn tối thiểu cao gấp ~2 lần so với công thức một lần làm tròn.
    """
    if sl_dist <= 0 or vol_factor is None or vol_factor <= 0 or risk_pct <= 0:
        return float("inf")
    steps = math.ceil(1.0 / vol_factor)
    risk_bound = steps * min_lot * sl_dist * contract_size / risk_pct
    exposure_bound = min_lot * contract_size * entry / max_exposure_pct
    return max(risk_bound, exposure_bound)


def signal_required_equities(sig: pd.DataFrame,
                             contract_size: float = 100.0,
                             min_lot: float = 0.01) -> pd.DataFrame:
    """Vốn tối thiểu cần cho từng tín hiệu enter trong DataFrame tín hiệu.

    Mỗi tín hiệu tại phiên t-1 được khớp ở giá mở cửa phiên t; dùng
    sl_dist/vol_factor/risk_pct của phiên t-1 và entry = Open phiên t.
    Trả về DataFrame có cột: date (phiên khớp), entry, sl_dist,
    vol_factor, required_equity.
    """
    rows = []
    for i in range(1, len(sig)):
        prev = sig.iloc[i - 1]
        if not bool(prev.get("enter", False)):
            continue
        req = required_equity(
            entry=float(sig.iloc[i]["Open"]),
            sl_dist=float(prev["sl_dist"]),
            risk_pct=float(prev["risk_pct"]),
            vol_factor=float(prev["vol_factor"]),
            contract_size=contract_size, min_lot=min_lot,
        )
        rows.append({
            "date": sig.index[i],
            "entry": float(sig.iloc[i]["Open"]),
            "sl_dist": float(prev["sl_dist"]),
            "vol_factor": float(prev["vol_factor"]),
            "required_equity": req,
        })
    # Luôn có đủ cột kể cả khi không có tín hiệu nào (ví dụ QM-06 năm 2021
    # chưa có dự báo ML nên enter luôn False).
    return pd.DataFrame(rows, columns=["date", "entry", "sl_dist",
                                       "vol_factor", "required_equity"])


def verified_min_capital(sig_window: pd.DataFrame, method: str, fee_bps: float,
                         grid: list | None = None,
                         contract_size: float = 100.0,
                         min_lot: float = 0.01) -> float | None:
    """Vốn khởi đầu nhỏ nhất (kiểm chứng bằng backtest thật) để trong cửa
    sổ có ít nhất 1 lệnh.

    Quét lưới vốn tăng dần, lấy mức đầu tiên có >= 1 lệnh, rồi chia đôi
    (bisection) giữa mức đó và mức lưới trước nó. Kiểm tra cuối: chạy lại
    ở mức trả về phải có >= 1 lệnh; nếu không, trả về mức lưới.
    Trả về None nếu tới 500.000 USD vẫn 0 lệnh.
    """
    if grid is None:
        grid = [1_000, 2_000, 3_000, 5_000, 7_500, 10_000, 15_000, 20_000,
                30_000, 40_000, 60_000, 80_000, 100_000, 150_000, 200_000,
                300_000, 500_000]

    def n_trades(equity: float) -> int:
        return run_backtest(sig_window, method, "1x", fee_bps,
                            initial_equity=equity,
                            contract_size=contract_size,
                            min_lot=min_lot).n_trades

    lo, hi = 0.0, None
    for g in grid:
        if n_trades(float(g)) >= 1:
            hi = float(g)
            break
        lo = float(g)
    if hi is None:
        return None
    # Bisection giữa lo (0 lệnh) và hi (>= 1 lệnh) tới sai số 100 USD.
    while hi - lo > 100:
        mid = (lo + hi) / 2.0
        if n_trades(mid) >= 1:
            hi = mid
        else:
            lo = mid
    # Kiểm tra cuối; nếu bisection lệch (không đơn điệu) thì dùng mức lưới.
    if n_trades(hi) >= 1:
        return hi
    for g in grid:
        if n_trades(float(g)) >= 1:
            return float(g)
    return None


def min_capital_by_year(sig: pd.DataFrame, method: str, fee_bps: float,
                        years: list[int],
                        contract_size: float = 100.0,
                        min_lot: float = 0.01) -> list[dict]:
    """Ngưỡng vốn tối thiểu từng năm cho một phương pháp.

    Mỗi năm trả về: số tín hiệu, vốn tối thiểu giải tích (min/median/max
    qua các tín hiệu, và tại tín hiệu đầu tiên), và vốn tối thiểu đã kiểm
    chứng bằng backtest thật (binary search).
    """
    out = []
    for year in years:
        window = sig[sig.index.year == year]
        reqs = signal_required_equities(window, contract_size, min_lot)
        req_vals = pd.to_numeric(reqs["required_equity"], errors="coerce")
        finite = reqs[np.isfinite(req_vals)]
        verified = verified_min_capital(window, method, fee_bps,
                                        contract_size=contract_size,
                                        min_lot=min_lot)
        out.append({
            "year": year,
            "n_signals": int(len(reqs)),
            "n_signals_tradable": int(len(finite)),
            "analytic_min_usd": (round(float(finite["required_equity"].min()), 2)
                                 if len(finite) else None),
            "analytic_median_usd": (round(float(finite["required_equity"].median()), 2)
                                    if len(finite) else None),
            "analytic_max_usd": (round(float(finite["required_equity"].max()), 2)
                                 if len(finite) else None),
            "analytic_first_signal_usd": (round(float(finite["required_equity"].iloc[0]), 2)
                                          if len(finite) else None),
            "verified_min_usd": (round(verified, 2) if verified is not None
                                 else None),
        })
    return out


# ---------------------------------------------------------------- Monte Carlo
def monte_carlo(trades_pnl: list[float], initial_equity: float,
                n_iter: int = 1000, seed: int = 42) -> dict:
    """Monte Carlo trên danh sách P/L ròng từng lệnh (USD).

    - Permutation: xáo trộn thứ tự lệnh (không lặp) — tổng lợi nhuận giữ
      nguyên, phân phối max drawdown thay đổi theo thứ tự.
    - Bootstrap: lấy mẫu có hoàn lại cùng số lệnh — tổng lợi nhuận cũng
      thay đổi.
    Trả về phân vị 5/25/50/75/95 của return cuối kỳ và max drawdown, cùng
    P(return < 0) và P(MaxDD < -10%). Dùng seed cố định để tái lập được.
    Ghi chú: mô phỏng ở mức lệnh, bỏ qua khoảng trống thời gian giữa các
    lệnh và lãi kép trong lệnh — đây là xấp xỉ, không phải mô phỏng đầy đủ.
    """
    pnl = np.asarray(trades_pnl, dtype=float)
    rng = np.random.default_rng(seed)
    n = len(pnl)
    if n == 0:
        return {"n_trades": 0, "note": "không có lệnh để mô phỏng"}

    def path_stats(order: np.ndarray) -> tuple[float, float]:
        curve = initial_equity + np.cumsum(order)
        curve = np.concatenate([[initial_equity], curve])
        total_return = curve[-1] / initial_equity - 1.0
        max_dd = float((curve / np.maximum.accumulate(curve) - 1.0).min())
        return total_return, max_dd

    perm_ret, perm_dd, boot_ret, boot_dd = [], [], [], []
    for _ in range(n_iter):
        r, d = path_stats(rng.permutation(pnl))
        perm_ret.append(r)
        perm_dd.append(d)
        r, d = path_stats(rng.choice(pnl, size=n, replace=True))
        boot_ret.append(r)
        boot_dd.append(d)

    def _pct(a):
        a = np.asarray(a)
        return {f"p{p}": round(float(np.percentile(a, p)), 4)
                for p in (5, 25, 50, 75, 95)}

    return {
        "n_trades": n,
        "n_iter": n_iter,
        "seed": seed,
        "permutation": {
            "final_return": _pct(perm_ret),
            "max_drawdown": _pct(perm_dd),
            "p_return_negative": round(float(np.mean(np.asarray(perm_ret) < 0)), 4),
            "p_maxdd_below_minus10pct": round(float(np.mean(np.asarray(perm_dd) < -0.10)), 4),
        },
        "bootstrap": {
            "final_return": _pct(boot_ret),
            "max_drawdown": _pct(boot_dd),
            "p_return_negative": round(float(np.mean(np.asarray(boot_ret) < 0)), 4),
            "p_maxdd_below_minus10pct": round(float(np.mean(np.asarray(boot_dd) < -0.10)), 4),
        },
    }


# -------------------------------------------------------------- stress test
def find_worst_drawdown_window(df: pd.DataFrame) -> dict:
    """Cửa sổ giảm sâu nhất toàn kỳ: đỉnh Close cao nhất tới đáy Low thấp
    nhất sau đỉnh đó (mức giảm % lớn nhất). Dùng để chọn cửa sổ stress
    test từng thị trường từ dữ liệu thật (thay vì số tra cứu web)."""
    peak_price, trough_price = -1.0, None
    peak_date, trough_date = None, None
    best = {"decline_pct": 0.0}
    for date, row in df.iterrows():
        if row["Close"] > peak_price:
            peak_price, peak_date = float(row["Close"]), date
            trough_price, trough_date = float(row["Low"]), date
        elif row["Low"] < trough_price:
            trough_price, trough_date = float(row["Low"]), date
            decline = (trough_price / peak_price - 1.0) * 100
            if decline < best["decline_pct"]:
                best = {
                    "start": str(peak_date.date()),
                    "end": str(trough_date.date()),
                    "peak_close": round(peak_price, 2),
                    "trough_low": round(trough_price, 2),
                    "decline_pct": round(decline, 2),
                    "n_bars": int(len(df.loc[peak_date:trough_date])),
                }
    return best


def measure_window(df: pd.DataFrame, start: str, end: str) -> dict:
    """Đo cửa sổ cho trước từ dữ liệu: đỉnh Close cao nhất trong cửa sổ
    tới đáy Low thấp nhất sau đỉnh đó. Dùng để kiểm chứng các cửa sổ stress
    test đề xuất trong research-v3 §6.4 (số tra cứu web) bằng dữ liệu thật."""
    w = df.loc[start:end]
    peak_date = w["Close"].idxmax()
    peak_price = float(w.loc[peak_date, "Close"])
    after = df.loc[peak_date:end]
    trough_date = after["Low"].idxmin()
    trough_price = float(after.loc[trough_date, "Low"])
    return {
        "start": str(peak_date.date()),
        "end": str(trough_date.date()),
        "peak_close": round(peak_price, 2),
        "trough_low": round(trough_price, 2),
        "decline_pct": round((trough_price / peak_price - 1.0) * 100, 2),
        "n_bars": int(len(df.loc[peak_date:trough_date])),
    }


def find_correction_window(df: pd.DataFrame,
                           since: str = "2026-10-01") -> dict:
    """Cửa sổ điều chỉnh mạnh cuối 2026: đỉnh Close cao nhất từ `since`
    tới đáy Low thấp nhất sau đỉnh đó. Trả về ngày/gia/mức giảm/số nến."""
    w = df.loc[since:]
    peak_date = w["Close"].idxmax()
    peak_price = float(w.loc[peak_date, "Close"])
    after = df.loc[peak_date:]
    trough_date = after["Low"].idxmin()
    trough_price = float(after.loc[trough_date, "Low"])
    return {
        "start": str(peak_date.date()),
        "end": str(trough_date.date()),
        "peak_close_usd": round(peak_price, 2),
        "trough_low_usd": round(trough_price, 2),
        "decline_pct": round((trough_price / peak_price - 1.0) * 100, 2),
        "n_bars": int(len(df.loc[peak_date:trough_date])),
    }


# ------------------------------------------------------------------- tiện ích
def summarize(res, fee_label: str, window: str, **extra) -> dict:
    """Đưa một BacktestResult (hoặc dict QM-05 cũ) về dòng JSON chuẩn."""
    def _get(obj, key, default=None):
        if hasattr(obj, key):
            return getattr(obj, key)
        if isinstance(obj, dict):
            return obj.get(key, default)
        return default

    pf = _get(res, "profit_factor")
    row = {
        "method": _get(res, "method"),
        "fee": fee_label,
        "window": window,
        "start": str(_get(res, "start").date()),
        "end": str(_get(res, "end").date()),
        "initial_equity": round(float(_get(res, "initial_equity")), 2),
        "final_equity": round(float(_get(res, "final_equity")), 2),
        "total_return_pct": round(float(_get(res, "total_return")) * 100, 2),
        "cagr_pct": round(float(_get(res, "cagr")) * 100, 2),
        "max_drawdown_pct": round(float(_get(res, "max_drawdown")) * 100, 2),
        "sharpe": round(float(_get(res, "sharpe")), 2),
        "win_rate_pct": round(float(_get(res, "win_rate")) * 100, 1),
        "profit_factor": (round(float(pf), 2)
                          if pf is not None and abs(float(pf)) != float("inf")
                          else None),
        "n_trades": int(_get(res, "n_trades")),
        "n_wins": int(_get(res, "n_wins")),
        "n_losses": int(_get(res, "n_losses")),
        "avg_win_usd": round(float(_get(res, "avg_win")), 2),
        "avg_loss_usd": round(float(_get(res, "avg_loss")), 2),
        "avg_hold_days": round(float(_get(res, "avg_hold_days")), 1),
        "kill_switch_trips": int(_get(res, "kill_switch_trips")),
    }
    row.update(extra)
    return row
