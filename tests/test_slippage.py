"""Test trượt giá theo USD/oz (tham số mới) và tương thích ngược với bp."""

import pandas as pd
import pytest

from src.backtest import run_backtest


def _two_day_df():
    """2 phiên: tín hiệu vào ở phiên 0, thoát ở phiên 1.
    Vào 100 USD, ra 110 USD, SL xa (không chạm), vol_factor 1."""
    idx = pd.bdate_range("2024-01-02", periods=3)
    return pd.DataFrame({
        "Open": [100.0, 100.0, 110.0],
        "High": [100.0, 101.0, 111.0],
        "Low": [99.0, 99.0, 109.0],
        "Close": [100.0, 100.0, 110.0],
        "enter": [True, False, False],
        "exit": [False, True, False],
        "sl_dist": [50.0, 50.0, 50.0],
        "vol_factor": [1.0, 1.0, 1.0],
        "risk_pct": [0.01, 0.01, 0.01],
    }, index=idx)


def test_slippage_usd_fee_math():
    # Vốn 10.000, rủi ro 1% = 100 USD, SL cách 50 -> lot thô
    # 100/(50*100) = 0,02 lot = 2 oz. Phí 8 bp + trượt 10 USD/oz mỗi chiều.
    # Vào: 2*100*0,0008 + 2*10 = 0,16 + 20 = 20,16.
    # Ra:  2*110*0,0008 + 2*10 = 0,176 + 20 = 20,176.
    # P/L gộp 2*(110-100) = 20 -> ròng 20 - 20,16 - 20,176 = -20,336.
    sig = _two_day_df()
    r = run_backtest(sig, "QM-TEST", "1x", 8.0, initial_equity=10_000.0,
                     slippage_usd=10.0)
    assert r.n_trades == 1
    t = r.trades[0]
    assert t.fees == 20.16 + 20.176
    assert t.pnl_net == -20.336
    assert t.pnl_gross == 20.0


def test_slippage_zero_equals_fee_only():
    # Trượt 0 USD/oz: chỉ còn phí 8 bp mỗi chiều.
    sig = _two_day_df()
    r = run_backtest(sig, "QM-TEST", "1x", 8.0, initial_equity=10_000.0,
                     slippage_usd=0.0)
    t = r.trades[0]
    assert t.fees == pytest.approx(0.16 + 0.176)
    assert t.pnl_net == pytest.approx(20.0 - 0.336)


def test_slippage_bps_default_unchanged():
    # Không truyền slippage_usd -> hành vi cũ: trượt 2 bp mỗi chiều.
    # Vào: 200*0,001 = 0,20. Ra: 220*0,001 = 0,22. Ròng 20 - 0,42 = 19,58.
    sig = _two_day_df()
    r = run_backtest(sig, "QM-TEST", "1x", 8.0, initial_equity=10_000.0)
    t = r.trades[0]
    assert t.fees == pytest.approx(0.42)
    assert t.pnl_net == pytest.approx(19.58)
