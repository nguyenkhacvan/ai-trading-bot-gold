"""Tải và làm sạch dữ liệu giá OHLCV hàng ngày từ yfinance (miễn phí).

Nguồn dữ liệu thực tế dùng cho từng thị trường (ghi rõ trong README):
- XAUUSD: GC=F (COMEX gold futures, USD/oz) — PROXY, không phải giá spot.
- XAGUSD: SI=F (COMEX silver futures, USD/oz) — PROXY, chỉ dùng cho QM-05.
Dữ liệu futures liên tục có thể chứa khoảng nhảy rollover và tick lỗi;
hàm clean() xử lý các lỗi hiển nhiên (giá <= 0, High < max(Open, Close),
Low > min(Open, Close), ngày trùng).
"""

from pathlib import Path

import pandas as pd
import yfinance as yf

from . import config

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def _flatten_columns(df: pd.DataFrame) -> pd.DataFrame:
    """yfinance >= 1.8 trả về cột MultiIndex (Price, Ticker) — gỡ về 1 tầng."""
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df


def download(symbol_key: str, start: str = config.DATA_START,
             end: str | None = None) -> pd.DataFrame:
    """Tải OHLCV ngày từ yfinance, trả về DataFrame đã làm sạch."""
    spec = config.MARKETS[symbol_key]
    raw = yf.download(spec["ticker"], start=start, end=end,
                      auto_adjust=False, progress=False)
    df = _flatten_columns(raw)
    df = df[["Open", "High", "Low", "Close", "Volume"]].copy()
    return clean(df)


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Làm sạch OHLCV: bỏ giá <= 0 / NaN, sửa High/Low mâu thuẫn, bỏ ngày trùng."""
    df = df.copy()
    df.index = pd.to_datetime(df.index)
    df = df[~df.index.duplicated(keep="first")].sort_index()
    df = df.dropna(subset=["Open", "High", "Low", "Close"])
    df = df[(df[["Open", "High", "Low", "Close"]] > 0).all(axis=1)]
    # Sửa tick lỗi: High phải >= max(Open, Close), Low <= min(Open, Close)
    df["High"] = df[["High", "Open", "Close"]].max(axis=1)
    df["Low"] = df[["Low", "Open", "Close"]].min(axis=1)
    return df


def cache_path(symbol_key: str) -> Path:
    return DATA_DIR / f"{symbol_key}.csv"


def download_and_cache(symbol_key: str, start: str = config.DATA_START,
                       end: str | None = None) -> pd.DataFrame:
    """Tải dữ liệu và lưu cache CSV vào data/. Lần sau đọc cache cho nhanh."""
    df = download(symbol_key, start=start, end=end)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(cache_path(symbol_key))
    return df


def load_cached(symbol_key: str) -> pd.DataFrame:
    """Đọc dữ liệu từ cache CSV (đã làm sạch lúc tải)."""
    df = pd.read_csv(cache_path(symbol_key), index_col=0, parse_dates=True)
    return clean(df)


def load_or_download(symbol_key: str) -> pd.DataFrame:
    """Ưu tiên cache, nếu chưa có thì tải từ yfinance."""
    path = cache_path(symbol_key)
    if path.exists():
        return load_cached(symbol_key)
    return download_and_cache(symbol_key)
