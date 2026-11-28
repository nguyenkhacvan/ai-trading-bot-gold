"""Chỉ báo kỹ thuật — toàn bộ tính bằng công thức chuẩn, không dùng thư viện
ngoài pandas/numpy để dễ kiểm chứng bằng tay.

Quy ước Wilder (dùng cho ATR và RSI): trung bình trơn với alpha = 1/n.
EMA: pandas ewm(adjust=False) — tương đương công thức EMA chuẩn.
"""

import numpy as np
import pandas as pd


def ema(series: pd.Series, period: int) -> pd.Series:
    """EMA chuẩn, alpha = 2/(period+1)."""
    return series.ewm(span=period, adjust=False).mean()


def sma(series: pd.Series, period: int) -> pd.Series:
    return series.rolling(period).mean()


def wilder_atr(high: pd.Series, low: pd.Series, close: pd.Series,
               period: int = 14) -> pd.Series:
    """ATR Wilder: True Range rồi làm trơn Wilder (alpha = 1/period)."""
    prev_close = close.shift(1)
    tr = pd.concat([
        high - low,
        (high - prev_close).abs(),
        (low - prev_close).abs(),
    ], axis=1).max(axis=1)
    return tr.ewm(alpha=1.0 / period, adjust=False).mean()


def wilder_rsi(close: pd.Series, period: int = 2) -> pd.Series:
    """RSI Wilder: trung bình lãi/lỗ làm trơn với alpha = 1/period."""
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = (-delta).clip(lower=0)
    avg_gain = gain.ewm(alpha=1.0 / period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1.0 / period, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100 - 100 / (1 + rs)
    # Trường hợp đặc biệt: không có lỗ nào -> RSI = 100; không có lãi -> 0
    rsi = rsi.where(avg_loss != 0, 100.0)
    rsi = rsi.where(avg_gain != 0, 0.0)
    return rsi


def rolling_vol_annualised(close: pd.Series, window: int = 30,
                           days_per_year: int = 252) -> pd.Series:
    """Biến động thực tế năm hoá: std lợi suất ngày x sqrt(days_per_year).

    TCU: riêng BTC dùng 365 ngày khi quy đổi biến động năm; Vàng/Dầu dùng
    252 (quy ước chuẩn của v2, ghi rõ trong research-v3 §2.1).
    """
    ret = close.pct_change()
    return ret.rolling(window).std() * np.sqrt(days_per_year)


def donchian_high(close: pd.Series, period: int) -> pd.Series:
    """Max Close của `period` nến TRƯỚC (không tính nến hiện tại)."""
    return close.shift(1).rolling(period).max()


def donchian_low(close: pd.Series, period: int) -> pd.Series:
    """Min Close của `period` nến TRƯỚC (không tính nến hiện tại)."""
    return close.shift(1).rolling(period).min()
