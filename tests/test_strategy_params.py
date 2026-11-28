"""Test tham số hoá chiến lược (phục vụ phân tích độ nhạy).

Các hàm chiến lược nhận tham số tuỳ chọn, mặc định = đặc tả TCU. Đổi tham
số phải đổi tín hiệu; không truyền tham số phải cho kết quả đúng đặc tả.
"""

import numpy as np
import pandas as pd

from src import strategies


def _uptrend_df(n=250):
    idx = pd.bdate_range("2022-01-03", periods=n)
    close = pd.Series(2000 + np.arange(n) * 2.0
                      + np.sin(np.arange(n)) * 3.0, index=idx)
    return pd.DataFrame({"Open": close, "High": close + 5, "Low": close - 5,
                         "Close": close})


def test_qm01_kwargs_change_signals():
    df = _uptrend_df()
    base = strategies.qm01_trend_ema(df)
    fast = strategies.qm01_trend_ema(df, ema_fast=15)
    slow = strategies.qm01_trend_ema(df, ema_slow=120)
    assert not base["ema20"].equals(fast["ema20"])
    assert not base["ema100"].equals(slow["ema100"])
    # Không truyền tham số = đúng đặc tả mặc định.
    default = strategies.qm01_trend_ema(df, ema_fast=20, ema_slow=100,
                                        target_vol=0.12, sl_mult=2.5)
    pd.testing.assert_frame_equal(base, default)


def test_qm02_lookback_kwarg_changes_momentum():
    df = _uptrend_df()
    base = strategies.qm02_tsmom(df)
    short = strategies.qm02_tsmom(df, lookback=90)
    assert not base["mom126"].equals(short["mom126"])
    default = strategies.qm02_tsmom(df, lookback=126)
    pd.testing.assert_frame_equal(base, default)


def test_qm03_kwargs_change_channels():
    df = _uptrend_df()
    base = strategies.qm03_donchian(df)
    narrow = strategies.qm03_donchian(df, dc_high=40)
    assert not base["dc_high55"].equals(narrow["dc_high55"])
    default = strategies.qm03_donchian(df, dc_high=55, dc_low=20, sl_mult=2.0)
    pd.testing.assert_frame_equal(base, default)


def test_qm06_threshold_filters_monotonically():
    # ML prob cố định 0,57: ngưỡng 0,55 giữ lệnh, ngưỡng 0,60 lọc hết.
    df = _uptrend_df()
    prob = pd.Series(0.57, index=df.index)
    keep = strategies.qm06_risk_parity_ml(df, prob, ml_threshold=0.55)
    drop = strategies.qm06_risk_parity_ml(df, prob, ml_threshold=0.60)
    assert keep["enter"].any()
    assert not drop["enter"].any()
    # Ngưỡng càng cao, tập lệnh vào càng nhỏ (bao hàm đơn điệu).
    mid = strategies.qm06_risk_parity_ml(df, prob, ml_threshold=0.50)
    assert set(keep[keep["enter"]].index) <= set(mid[mid["enter"]].index)
