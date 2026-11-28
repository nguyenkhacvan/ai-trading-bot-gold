"""QM-06 lớp 2: ML Meta-Labelling — bộ lọc xác suất, KHÔNG dự báo giá.

Đặc tả TCU: tối đa 5 đặc trưng quá khứ (lợi suất 5/20/60 phiên, biến động
20 phiên, khoảng cách SMA50), Logistic Regression hoặc cây nông, chỉ vào
lệnh khi P(lãi) > 0,55. Nhãn: lợi suất 5 phiên tới > 0.

Chống rò rỉ:
- Huấn luyện expanding window: mô hình dự báo cho năm Y chỉ được học trên
  dữ liệu tới hết năm Y-1 (nhãn cần 5 phiên tương lai nên train cắt trước
  5 phiên).
- Mọi đặc trưng tại phiên t chỉ dùng giá tới đóng cửa phiên t.
- Kiểm tra rò rỉ: chạy pipeline trên dữ liệu random-walk — độ chính xác
  phải ~50% (xem tests/test_ml_leakage.py).
"""

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from . import config
from .indicators import sma


def make_features(close: pd.Series) -> pd.DataFrame:
    """5 đặc trưng tại mỗi phiên, chỉ dùng quá khứ tới phiên đó."""
    logret = np.log(close).diff()
    feats = pd.DataFrame(index=close.index)
    feats["ret_5"] = np.log(close / close.shift(5))
    feats["ret_20"] = np.log(close / close.shift(20))
    feats["ret_60"] = np.log(close / close.shift(60))
    feats["vol_20"] = logret.rolling(20).std()
    feats["dist_sma50"] = close / sma(close, 50) - 1.0
    return feats


def make_labels(close: pd.Series,
                forward_days: int = config.ML_FORWARD_DAYS) -> pd.Series:
    """Nhãn 1 nếu lợi suất forward_days phiên tới > 0, ngược lại 0."""
    fwd = np.log(close.shift(-forward_days) / close)
    return (fwd > 0).astype(float)


def _fit_model(X: pd.DataFrame, y: pd.Series):
    model = Pipeline([
        ("scaler", StandardScaler()),
        ("clf", LogisticRegression(max_iter=1000, solver="lbfgs")),
    ])
    model.fit(X, y)
    return model


def expanding_window_probs(close: pd.Series,
                           test_years: list[int] | None = None) -> pd.Series:
    """Xác suất P(lãi) cho từng phiên bằng expanding window theo năm.

    Với mỗi năm test Y: huấn luyện trên toàn bộ dữ liệu tới hết năm Y-1,
    dự báo cho các phiên trong năm Y. Các phiên trước năm test đầu tiên
    có prob = NaN (chưa có mô hình).
    """
    feats = make_features(close)
    labels = make_labels(close)
    data = pd.concat([feats, labels.rename("label")], axis=1).dropna()
    years = sorted(data.index.year.unique())
    if test_years is None:
        test_years = years[1:]  # năm đầu làm train, các năm sau làm test
    probs = pd.Series(np.nan, index=close.index, dtype=float)
    for y in test_years:
        train = data[data.index.year < y]
        test = data[data.index.year == y]
        if len(train) < 100 or len(test) == 0:
            continue
        # Bỏ 5 phiên cuối của train vì nhãn của chúng cần dữ liệu tương lai
        # (đã được xử lý vì labels dùng shift(-5): các phiên cuối train có
        # nhãn NaN và đã bị dropna; nhưng để an toàn, cắt thêm 5 phiên).
        train = train.iloc[:-config.ML_FORWARD_DAYS] if len(train) > 110 else train
        if train["label"].nunique() < 2:
            continue
        model = _fit_model(train[config.ML_FEATURES], train["label"])
        probs.loc[test.index] = model.predict_proba(
            test[config.ML_FEATURES])[:, 1]
    return probs


def random_walk_accuracy(n: int = 1500, seed: int = 42) -> float:
    """Kiểm tra rò rỉ: pipeline ML trên dữ liệu random-walk phải ~50%.

    Trả về accuracy trên tập test (nửa sau) khi train trên nửa đầu.
    """
    rng = np.random.default_rng(seed)
    steps = rng.normal(0, 0.01, n)
    close = pd.Series(1000 * np.exp(np.cumsum(steps)),
                      index=pd.bdate_range("2020-01-01", periods=n))
    feats = make_features(close)
    labels = make_labels(close)
    data = pd.concat([feats, labels.rename("label")], axis=1).dropna()
    half = len(data) // 2
    train, test = data.iloc[:half], data.iloc[half:]
    model = _fit_model(train[config.ML_FEATURES], train["label"])
    pred = model.predict(test[config.ML_FEATURES])
    return float((pred == test["label"]).mean())
