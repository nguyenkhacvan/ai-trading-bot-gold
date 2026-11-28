"""Test lớp chặn phương pháp đã bị loại (QM-04, QM-05).

QM-04/QM-05 không được xuất hiện trong hệ thống chạy chính: không có
trong config.ACTIVE_METHODS, không có trong strategies.STRATEGIES, và
get_strategy() phải từ chối kèm lý do loại. Code của chúng vẫn còn trong
src/eliminated/ để kiểm chứng.
"""

import numpy as np
import pandas as pd
import pytest

from src import config, strategies
from src.eliminated.pairs_qm05 import estimate_beta, prepare_pairs
from src.eliminated.qm04_rsi2 import qm04_rsi2


def test_active_methods_are_exactly_four():
    assert config.ACTIVE_METHODS == ["QM-01", "QM-02", "QM-03", "QM-06"]
    assert set(strategies.STRATEGIES) == set(config.ACTIVE_METHODS)
    assert "QM-04" not in strategies.STRATEGIES
    assert "QM-05" not in strategies.STRATEGIES


def test_get_strategy_returns_active_methods():
    assert strategies.get_strategy("QM-01") is strategies.qm01_trend_ema
    assert strategies.get_strategy("QM-02") is strategies.qm02_tsmom
    assert strategies.get_strategy("QM-03") is strategies.qm03_donchian
    assert strategies.get_strategy("QM-06") is strategies.qm06_risk_parity_ml
    assert set(strategies.active_strategies()) == set(config.ACTIVE_METHODS)


def test_get_strategy_refuses_qm04_with_reason():
    with pytest.raises(ValueError, match="QM-04.*bị loại"):
        strategies.get_strategy("QM-04")


def test_get_strategy_refuses_qm05_with_reason():
    with pytest.raises(ValueError, match="QM-05.*bị loại"):
        strategies.get_strategy("QM-05")


def test_get_strategy_refuses_unknown_method():
    with pytest.raises(ValueError, match="Không có phương pháp"):
        strategies.get_strategy("QM-99")


def test_eliminated_qm04_code_still_runs():
    """Code QM-04 còn nguyên trong src/eliminated/ và vẫn chạy được."""
    idx = pd.bdate_range("2023-01-02", periods=200)
    close = pd.Series(2000 + np.cumsum(np.random.default_rng(0).normal(0, 5, 200)),
                      index=idx)
    df = pd.DataFrame({"Open": close, "High": close + 5, "Low": close - 5,
                       "Close": close})
    sig = qm04_rsi2(df)
    assert "enter" in sig and "rsi2" in sig
    assert sig["enter"].dtype == bool


def test_eliminated_pairs_code_still_runs():
    """Code QM-05 còn nguyên trong src/eliminated/ và vẫn chạy được."""
    idx = pd.bdate_range("2023-01-02", periods=300)
    rng = np.random.default_rng(1)
    gold_close = pd.Series(2000 + np.cumsum(rng.normal(0, 5, 300)), index=idx)
    sil_close = pd.Series(25 + np.cumsum(rng.normal(0, 0.1, 300)), index=idx)
    gold = pd.DataFrame({"Open": gold_close, "High": gold_close + 5,
                         "Low": gold_close - 5, "Close": gold_close})
    sil = pd.DataFrame({"Open": sil_close, "High": sil_close + 0.2,
                        "Low": sil_close - 0.2, "Close": sil_close})
    pairs = prepare_pairs(gold, sil)
    assert "z" in pairs and np.isfinite(pairs.attrs["beta"])
    est = estimate_beta(np.log(gold_close), np.log(sil_close))
    assert 0.0 <= est["adf_p"] <= 1.0
