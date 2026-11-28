"""Test QM-05 pairs (beta/ADF/half-life) và QM-06 ML (kiểm tra rò rỉ).

Lưu ý: QM-05 đã bị loại khỏi hệ thống chạy chính (xem
src/eliminated/README.md). Các test ở đây import trực tiếp module đã
loại để giữ lại bằng chứng toán học cho quyết định loại — chúng KHÔNG
có nghĩa là QM-05 còn được dùng.
"""

import numpy as np
import pandas as pd

from src.eliminated.pairs_qm05 import estimate_beta
from src.ml_filter import make_features, make_labels, random_walk_accuracy


def test_beta_adf_on_cointegrated_series():
    """Cặp đồng tích hợp tổng hợp: beta ước lượng ~1,5, ADF p < 0,05."""
    rng = np.random.default_rng(7)
    n = 800
    log_x = np.cumsum(rng.normal(0, 0.01, n)) + 3.0
    noise = rng.normal(0, 0.005, n)
    # Y đồng tích hợp với X: logY = 1,5*logX + nhiễu dừng
    log_y = 1.5 * log_x + noise
    est = estimate_beta(pd.Series(log_y), pd.Series(log_x))
    assert abs(est["beta"] - 1.5) < 0.15
    assert est["adf_p"] < 0.05
    assert 0 < est["half_life"] < 60


def test_beta_adf_on_independent_walks():
    """Hai random walk độc lập: ADF p thường > 0,05 (không đồng tích hợp)."""
    rng = np.random.default_rng(11)
    n = 800
    log_x = np.cumsum(rng.normal(0, 0.01, n)) + 3.0
    log_y = np.cumsum(rng.normal(0, 0.01, n)) + 3.0
    est = estimate_beta(pd.Series(log_y), pd.Series(log_x))
    # Không khẳng định cứng (xác suất), chỉ kiểm tra hàm chạy và trả số hợp lệ
    assert 0.0 <= est["adf_p"] <= 1.0
    assert np.isfinite(est["beta"])


def test_ml_features_use_only_past():
    """Đặc trưng tại phiên t không đổi khi thêm dữ liệu tương lai."""
    close = pd.Series(100 + np.cumsum(np.random.default_rng(0).normal(0, 0.5, 300)),
                      index=pd.bdate_range("2022-01-03", periods=300))
    f_full = make_features(close)
    f_cut = make_features(close.iloc[:200])
    pd.testing.assert_series_equal(
        f_full["ret_20"].iloc[:200].reset_index(drop=True),
        f_cut["ret_20"].reset_index(drop=True), check_names=False)


def test_ml_random_walk_accuracy_near_half():
    """Pipeline ML trên random-walk phải ~50% (không học được gì -> không rò rỉ)."""
    acc = random_walk_accuracy(n=1500, seed=42)
    assert 0.35 < acc < 0.65, f"accuracy {acc:.3f} lệch xa 50% -> nghi rò rỉ"
