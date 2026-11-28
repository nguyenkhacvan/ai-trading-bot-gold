"""Test Monte Carlo xáo trộn thứ tự lệnh."""

import numpy as np

from src.analysis import monte_carlo


def test_monte_carlo_deterministic_same_seed():
    pnls = [100.0, -50.0, 200.0, -80.0, 150.0, -30.0, 90.0]
    a = monte_carlo(pnls, 10_000.0, n_iter=200, seed=42)
    b = monte_carlo(pnls, 10_000.0, n_iter=200, seed=42)
    assert a == b


def test_monte_carlo_permutation_preserves_total_return():
    # Xáo trộn thứ tự (không lặp) giữ nguyên tổng P/L -> return cuối kỳ
    # giống hệt nhau ở mọi phân vị.
    pnls = [100.0, -50.0, 200.0, -80.0, 150.0, -30.0, 90.0]
    out = monte_carlo(pnls, 10_000.0, n_iter=200, seed=7)
    actual = sum(pnls) / 10_000.0
    fr = out["permutation"]["final_return"]
    assert fr["p5"] == fr["p50"] == fr["p95"] == actual
    assert out["permutation"]["p_return_negative"] == (0.0 if actual >= 0 else 1.0)


def test_monte_carlo_bootstrap_percentiles_ordered():
    pnls = [100.0, -50.0, 200.0, -80.0, 150.0, -30.0, 90.0, -120.0, 60.0]
    out = monte_carlo(pnls, 10_000.0, n_iter=500, seed=3)
    fr = out["bootstrap"]["final_return"]
    assert fr["p5"] <= fr["p25"] <= fr["p50"] <= fr["p75"] <= fr["p95"]
    dd = out["bootstrap"]["max_drawdown"]
    assert dd["p5"] <= dd["p25"] <= dd["p50"] <= dd["p75"] <= dd["p95"]
    assert 0.0 <= out["bootstrap"]["p_return_negative"] <= 1.0
    assert 0.0 <= out["bootstrap"]["p_maxdd_below_minus10pct"] <= 1.0


def test_monte_carlo_all_winning_trades_never_negative():
    out = monte_carlo([50.0, 80.0, 120.0], 10_000.0, n_iter=100, seed=1)
    assert out["bootstrap"]["p_return_negative"] == 0.0
    assert out["permutation"]["p_return_negative"] == 0.0


def test_monte_carlo_no_trades():
    out = monte_carlo([], 10_000.0)
    assert out["n_trades"] == 0
