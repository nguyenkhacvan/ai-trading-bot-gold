"""Test rổ 3 tài sản QM-02 / QM-06 (v3): trọng số Inverse-Vol, Risk Parity
(Ledoit-Wolf), và đối chiếu với benchmark chia đều 1/3.
"""

import numpy as np
import pandas as pd

from src.portfolio import (equal_weight_benchmark, ledoit_wolf_shrinkage,
                           qm02_basket_weights, risk_parity_weights,
                           run_portfolio_backtest)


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


# ------------------------------------------------- kill switch rổ (v3.1)
def _kill_switch_scenario():
    """Kịch bản giả lập nhỏ để chứng minh lỗi vào lại sau kill switch đã
    sửa (REPORT v3 §12): rổ 1/3 mỗi mã, dầu rơi 10% trong 1 phiên.

    Lịch: phiên 02/01–31/03/2023. Quyết định cuối tháng 31/01 và 28/02
    (thực thi ở giá mở cửa phiên sau: 01/02 và 01/03). Lớp 1 chặn BTC
    tới 20/02 rồi mở lại — trọng số hiệu dụng ĐỔI ngày 21/02, đúng lúc
    đang bị chặn sau kill switch.
    """
    idx = pd.bdate_range("2023-01-02", "2023-03-31")
    flat = lambda p: pd.Series(p, index=idx, dtype=float)
    oil = pd.Series(80.0, index=idx)
    oil.loc["2023-02-10":] = 72.0  # dầu rơi 80 -> 72 (-10%) ngày 10/02
    aligned = {
        "XAUUSD": pd.DataFrame({"Open": flat(2000.0), "High": flat(2000.0),
                                "Low": flat(2000.0), "Close": flat(2000.0)}),
        "USOIL": pd.DataFrame({"Open": oil, "High": oil,
                               "Low": oil, "Close": oil}),
        "BTCUSD": pd.DataFrame({"Open": flat(30000.0), "High": flat(30000.0),
                                "Low": flat(30000.0), "Close": flat(30000.0)}),
    }
    weights = equal_weight_benchmark(idx, ["XAUUSD", "USOIL", "BTCUSD"])
    mask = pd.DataFrame(True, index=idx,
                        columns=["XAUUSD", "USOIL", "BTCUSD"])
    mask.loc[idx < "2023-02-20", "BTCUSD"] = False
    return aligned, weights, mask


def test_kill_switch_blocks_reentry_until_next_decision_day():
    """Sau kill switch, rổ KHÔNG được mở lệnh mới cho tới ngày quyết định
    tiếp theo — kể cả khi trọng số hiệu dụng đổi do lớp 1.

    Kịch bản: vào lệnh 01/02; dầu rơi 10% ngày 10/02 -> kill switch đóng
    toàn bộ ngày 13/02; lớp 1 mở lại BTC ngày 21/02 (trọng số đổi); ngày
    quyết định tiếp theo thực thi 01/03.
    (a) không lệnh mở mới nào trong 14/02–28/02 (kể cả ngày 21/02);
    (b) lệnh mở lại chỉ xuất hiện đúng ngày 01/03;
    (c) kill switch đếm đúng 1 lần, đóng đúng 2 vị thế ngày 13/02.
    Với code cũ (ks_closed), rổ đã vào lại ngay ngày 14/02.
    """
    aligned, weights, mask = _kill_switch_scenario()
    res = run_portfolio_backtest(aligned, weights, "KS-test", fee_bps=8.0,
                                 initial_equity=100_000.0,
                                 layer1_mask=mask)
    trades = res["trades"]
    # (c) kill switch đếm đúng 1 lần, đóng đúng 2 vị thế (vàng + dầu).
    assert res["kill_switch_trips"] == 1
    ks_exits = [t for t in trades if t["exit_reason"] == "kill_switch"]
    assert len(ks_exits) == 2
    assert {str(t["exit_date"].date()) for t in ks_exits} == {"2023-02-13"}
    # (a) không lệnh mở mới nào giữa ngày đóng kill switch và 01/03.
    entries = {str(t["entry_date"].date()) for t in trades}
    assert entries == {"2023-02-01", "2023-03-01"}
    assert "2023-02-21" not in entries  # trọng số đổi nhưng vẫn bị chặn
    # (b) lệnh mở lại chỉ xuất hiện đúng ngày quyết định tiếp theo.
    reopened = [t for t in trades
                if str(t["entry_date"].date()) == "2023-03-01"]
    assert len(reopened) == 3  # vàng + dầu + BTC (lớp 1 đã mở lại BTC)
    assert all(t["exit_reason"] == "window_end" for t in reopened)
