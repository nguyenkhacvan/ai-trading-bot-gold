"""Test rổ 3 tài sản QM-02 / QM-06 (v3): trọng số Inverse-Vol, Risk Parity
(Ledoit-Wolf), và đối chiếu với benchmark chia đều 1/3.
"""

import numpy as np
import pandas as pd

from src.portfolio import (equal_weight_benchmark, ledoit_wolf_shrinkage,
                           qm02_basket_weights, risk_parity_weights)


def _aligned(n=400, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2023-01-02", periods=n)
    out = {}
    for name, start, vol in [("XAUUSD", 2000, 0.01), ("USOIL", 80, 0.02),
                             ("BTCUSD", 30000, 0.04)]:
        close = pd.Series(start * np.exp(np.cumsum(rng.normal(0, vol, n))),
                          index=idx)
        out[name] = pd.DataFrame({"Open": close, "High": close * 1.01,
                                  "Low": close * 0.99, "Close": close})
    return out


def _risk_contributions(cov, w):
    port_var = float(w @ cov @ w)
    return w * (cov @ w) / port_var


def test_qm02_basket_weights_sum_to_one_or_zero():
    """Ngày quyết định: tổng trọng số = 1 nếu có mã momentum dương, = 0
    nếu cả 3 cùng âm (giữ tiền mặt)."""
    w = qm02_basket_weights(_aligned())
    decision = w.dropna(how="all")
    assert len(decision) > 0
    sums = decision.sum(axis=1)
    assert (((sums - 1.0).abs() < 1e-9) | (sums == 0)).all()
    assert (decision >= 0).all().all()  # chỉ kiểm tra ngày quyết định (các ngày khác là NaN)


def test_qm02_basket_weights_inverse_vol_order():
    """Tài sản biến động thấp (vàng) được chia tỉ trọng lớn hơn BTC khi
    cả hai cùng momentum dương."""
    aligned = _aligned()
    w = qm02_basket_weights(aligned)
    row = w.dropna(how="all").iloc[-1]
    if row["XAUUSD"] > 0 and row["BTCUSD"] > 0:
        assert row["XAUUSD"] > row["BTCUSD"]


def test_equal_weight_benchmark_is_one_third_each():
    idx = pd.bdate_range("2023-01-02", periods=50)
    bench = equal_weight_benchmark(idx, ["XAUUSD", "USOIL", "BTCUSD"])
    assert list(bench.columns) == ["XAUUSD", "USOIL", "BTCUSD"]
    decision = bench.dropna(how="all")
    assert len(decision) > 0
    assert (decision == 1 / 3).all().all()


def test_ledoit_wolf_shrinkage_is_valid_covariance():
    rng = np.random.default_rng(3)
    rets = pd.DataFrame(rng.normal(0, 0.02, size=(500, 3)),
                        columns=["XAUUSD", "USOIL", "BTCUSD"])
    cov = ledoit_wolf_shrinkage(rets)
    assert cov.shape == (3, 3)
    assert np.allclose(cov, cov.T)
    assert np.all(np.linalg.eigvalsh(cov) > 0)  # xác định dương
    # Đường chéo gần phương sai mẫu (shrinkage không làm lệch quá nhiều).
    assert np.allclose(np.diag(cov), rets.var(ddof=0).values, rtol=0.5)


def test_risk_parity_weights_equal_risk_contribution():
    """Mỗi tài sản đóng góp đúng 1/3 tổng rủi ro (sai lệch < 1 điểm %)."""
    cov = np.array([[0.04, 0.01, 0.005],
                    [0.01, 0.09, 0.02],
                    [0.005, 0.02, 0.16]])
    w = risk_parity_weights(cov)
    assert abs(w.sum() - 1.0) < 1e-8
    assert (w > 0).all()
    rc = _risk_contributions(cov, w)
    assert np.allclose(rc, 1 / 3, atol=0.01)


def test_risk_parity_on_uncorrelated_equal_vol_is_equal_weight():
    cov = np.eye(3) * 0.04
    w = risk_parity_weights(cov)
    assert np.allclose(w, 1 / 3, atol=1e-6)
