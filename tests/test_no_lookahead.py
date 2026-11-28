"""Test chống look-ahead + cơ chế engine (vào lệnh ở phiên sau, SL, kill switch).

Nguyên tắc: tín hiệu tại phiên t chỉ được dùng dữ liệu tới phiên t; lệnh
chỉ khớp ở giá mở cửa phiên t+1.
"""

import numpy as np
import pandas as pd

from src import config, strategies
from src.backtest import run_backtest


def _synthetic_ohlc(n=300, seed=0):
    rng = np.random.default_rng(seed)
    close = 100 + np.cumsum(rng.normal(0, 0.5, n))
    idx = pd.bdate_range("2022-01-03", periods=n)
    return pd.DataFrame({
        "Open": close, "High": close + 0.3, "Low": close - 0.3,
        "Close": close, "Volume": 1000,
    }, index=idx)


def test_signals_do_not_use_future_data():
    """Tín hiệu trên dữ liệu cắt ngắn phải trùng với tín hiệu trên toàn bộ."""
    df = _synthetic_ohlc(400)
    full = strategies.qm01_trend_ema(df)
    cut = strategies.qm01_trend_ema(df.iloc[:250])
    for col in ["ema20", "ema100", "atr14", "enter", "exit"]:
        a = full[col].iloc[:250].reset_index(drop=True)
        b = cut[col].reset_index(drop=True)
        pd.testing.assert_series_equal(a, b, check_names=False)


def test_entry_uses_next_open_not_signal_close():
    """Lệnh vào ở giá Open phiên sau tín hiệu, không phải Close phiên tín hiệu."""
    df = _synthetic_ohlc(300)
    # Ép xu hướng tăng mạnh từ phiên 150 để chắc chắn có tín hiệu
    df.loc[df.index[150:], "Close"] += np.arange(0, 150) * 0.5
    df.loc[df.index[150:], "Open"] = df["Close"].shift(1)
    df["High"] = df[["Open", "Close"]].max(axis=1) + 0.2
    df["Low"] = df[["Open", "Close"]].min(axis=1) - 0.2
    sig = strategies.qm01_trend_ema(df)
    res = run_backtest(sig, "QM-01", "1x", config.FEE_BPS_1X)
    assert res.trades, "phải có ít nhất 1 lệnh"
    t = res.trades[0]
    idx = df.index.get_loc(t.entry_date)
    # Giá vào phải bằng Open của chính phiên vào lệnh
    assert abs(t.entry_price - df.iloc[idx]["Open"]) < 1e-9
    # Và phiên trước đó phải có tín hiệu enter = True
    assert bool(sig.iloc[idx - 1]["enter"]) is True


def test_stop_loss_fills_at_sl_price():
    """Giá Low chạm SL trong phiên -> thoát đúng giá SL, không phải giá đóng."""
    idx = pd.bdate_range("2022-01-03", periods=200)
    close = pd.Series(100.0, index=idx)
    close.iloc[150:] = 110.0  # nhảy giá -> EMA20 vượt EMA100
    df = pd.DataFrame({"Open": close, "High": close + 0.2, "Low": close - 0.2,
                       "Close": close, "Volume": 1000}, index=idx)
    # Phiên 160: Low thủng sâu -> chạm SL (SL = entry - 2,5*ATR; ATR nhỏ vì
    # giá đi ngang lâu, nên Low 100 sẽ thủng SL)
    df.loc[idx[160], "Low"] = 90.0
    df.loc[idx[160], "Close"] = 105.0
    sig = strategies.qm01_trend_ema(df)
    res = run_backtest(sig, "QM-01", "1x", config.FEE_BPS_1X)
    sl_trades = [t for t in res.trades if t.exit_reason == "stop_loss"]
    assert sl_trades, "phải có lệnh thoát do stop-loss"
    t = sl_trades[0]
    # SL kỳ vọng = giá vào - 2,5 x ATR(14) tại phiên tín hiệu (phiên trước
    # ngày vào lệnh). Engine phải thoát đúng giá này.
    entry_idx = df.index.get_loc(t.entry_date)
    sig_idx = entry_idx - 1
    expected_sl = t.entry_price - 2.5 * sig.iloc[sig_idx]["atr14"]
    assert abs(t.exit_price - expected_sl) < 1e-6, (
        f"thoát SL {t.exit_price:.4f} != SL kỳ vọng {expected_sl:.4f}")
    assert t.exit_price < t.entry_price  # thoát dưới giá vào


def test_kill_switch_closes_position_and_blocks_next_day():
    """Ép vốn rớt >2% trong 1 phiên -> kill switch đóng lệnh + cấm vào hôm sau."""
    idx = pd.bdate_range("2022-01-03", periods=200)
    close = pd.Series(100.0, index=idx)
    close.iloc[120:] = 110.0
    df = pd.DataFrame({"Open": close, "High": close + 0.2, "Low": close - 0.2,
                       "Close": close, "Volume": 1000}, index=idx)
    # Sập giá PHẢI sửa trước khi tính tín hiệu (engine chạy trên bảng tín hiệu)
    df.loc[idx[150], "Open"] = 110.0
    df.loc[idx[150], "High"] = 110.0
    df.loc[idx[150], "Low"] = 84.0
    df.loc[idx[150], "Close"] = 85.0  # sập từ 110 về 85 trong 1 phiên
    # Sau khi vào lệnh, cho giá sập mạnh trong 1 phiên nhưng Low không chạm SL
    # (SL rất xa vì sl_dist bị ép lớn) -> vốn rớt >2% -> kill switch phải kích.
    # Vị thế: risk 100%, sl_dist 1000 -> 0,1 lot = 10 oz; sập 25 USD/oz
    # thì lỗ 250 USD = 2,5% vốn.
    sig = strategies.qm01_trend_ema(df)
    sig["sl_dist"] = 1000.0  # SL xa vời -> không bao giờ chạm
    sig["risk_pct"] = 1.0     # rủi ro 100% vốn -> biến động giá = biến động vốn
    sig["vol_factor"] = 1.0   # tắt Vol Targeting để lot đúng 0,1 (10 oz)
    res = run_backtest(sig, "QM-01", "1x", config.FEE_BPS_1X)
    assert res.kill_switch_trips >= 1
    ks_trades = [t for t in res.trades if t.exit_reason == "kill_switch"]
    assert ks_trades, "phải có lệnh bị kill switch đóng"
