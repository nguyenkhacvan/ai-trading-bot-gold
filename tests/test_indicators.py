"""Test chỉ báo: đối chiếu với công thức tính tay / giá trị tính sẵn."""

import numpy as np
import pandas as pd

from src.indicators import (donchian_high, donchian_low, ema, rolling_vol_annualised,
                            sma, wilder_atr, wilder_rsi)


def test_ema_matches_manual_loop():
    close = pd.Series([10.0, 11.0, 12.0, 11.0, 13.0])
    out = ema(close, 2)  # alpha = 2/3
    # Tính tay: out0=10; out1=2/3*11+1/3*10=10.6667; out2=2/3*12+1/3*10.6667
    assert out.iloc[0] == 10.0
    assert abs(out.iloc[1] - 10.6666667) < 1e-6
    assert abs(out.iloc[2] - 11.5555556) < 1e-6


def test_sma_basic():
    s = pd.Series([1.0, 2.0, 3.0, 4.0])
    out = sma(s, 2)
    assert np.isnan(out.iloc[0])
    assert out.iloc[1] == 1.5
    assert out.iloc[3] == 3.5


def test_wilder_atr_matches_manual():
    high = pd.Series([10.0, 11.0, 12.0, 13.0, 12.0, 14.0])
    low = pd.Series([9.0, 10.0, 11.0, 12.0, 11.0, 12.0])
    close = pd.Series([9.5, 10.5, 11.5, 12.5, 11.0, 13.0])
    atr = wilder_atr(high, low, close, period=2)
    # TR: [1.0, 1.5, 1.5, 1.5, 1.5, 3.0] (TR[0] = High-Low, chưa có prev close)
    # Làm trơn Wilder alpha=1/2 từ TR đầu tiên:
    # ATR[0]=1.0; ATR[1]=1.25; ATR[2]=1.375; ATR[3]=1.4375
    assert abs(atr.iloc[0] - 1.0) < 1e-9
    assert abs(atr.iloc[1] - 1.25) < 1e-9
    assert abs(atr.iloc[2] - 1.375) < 1e-9
    assert abs(atr.iloc[3] - 1.4375) < 1e-9
    # ATR[4] = (1.4375+1.5)/2 = 1.46875; ATR[5] = (1.46875+3.0)/2 = 2.234375
    assert abs(atr.iloc[4] - 1.46875) < 1e-9
    assert abs(atr.iloc[5] - 2.234375) < 1e-9


def test_wilder_rsi_known_values():
    # closes [100, 102, 101, 103], RSI(2) Wilder tính tay:
    # avg_gain: [2, 1, 1.5]; avg_loss: [0, 0.5, 0.25]
    # RSI[1] = 100 (không có lỗ); RSI[2] = 100-100/3 = 66.667; RSI[3] = 100-100/7 = 85.714
    close = pd.Series([100.0, 102.0, 101.0, 103.0])
    rsi = wilder_rsi(close, 2)
    assert rsi.iloc[1] == 100.0
    assert abs(rsi.iloc[2] - 66.6666667) < 1e-6
    assert abs(rsi.iloc[3] - 85.7142857) < 1e-6


def test_donchian_excludes_current_bar():
    close = pd.Series([1.0, 3.0, 2.0, 5.0, 4.0])
    hi = donchian_high(close, 3)
    # hi[3] = max(close[0..2]) = 3; hi[4] = max(close[1..3]) = 5
    assert hi.iloc[3] == 3.0
    assert hi.iloc[4] == 5.0
    lo = donchian_low(close, 3)
    assert lo.iloc[3] == 1.0
    assert lo.iloc[4] == 2.0


def test_rolling_vol_annualised():
    close = pd.Series(100 * np.exp(np.cumsum(np.random.default_rng(0).normal(0, 0.01, 100))))
    vol = rolling_vol_annualised(close, 30)
    assert vol.iloc[30] > 0  # iloc[29] còn NaN do pct_change()[0] = NaN
    # Vol năm hoá của lợi suất ~1%/ngày phải quanh 16%
    assert 0.05 < vol.iloc[-1] < 0.40
