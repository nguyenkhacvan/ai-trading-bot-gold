"""Test trạng thái giữ/loại theo thị trường/cặp — ngữ nghĩa v3.

v2 loại QM-04/QM-05 TRÊN VÀNG. v3 khôi phục và đối chiếu lại theo từng
thị trường / từng cặp (xem REPORT v3 §2, config.METHOD_MARKET_STATUS):
- QM-04: ĐẠT trên USOIL, BỊ LOẠI trên XAUUSD và BTCUSD (kỳ vọng ròng âm
  ở phí 15 bp).
- QM-05: ĐẠT CÓ ĐIỀU KIỆN trên cặp USOIL-UKOIL, BỊ LOẠI trên XAU-XAG
  và BTC-ETH.
- get_strategy("QM-04", market) chặn đúng theo thị trường; get_strategy
  ("QM-05") luôn chuyển hướng sang src.pairs (giao dịch cặp, không phải
  chiến lược đơn tài sản) kèm trạng thái từng cặp.
"""

import numpy as np
import pandas as pd
import pytest

from src import config, strategies
from src.eliminated.pairs_qm05 import estimate_beta, prepare_pairs
from src.eliminated.qm04_rsi2 import qm04_rsi2


def test_active_methods_single_asset_default_are_four():
    """Danh sách mặc định của runner đơn tài sản vẫn là 4 phương pháp v2."""
    assert config.ACTIVE_METHODS == ["QM-01", "QM-02", "QM-03", "QM-06"]


def test_strategies_registry_includes_restored_qm04_not_qm05():
    """v3: QM-04 đã khôi phục trong registry (đạt trên dầu); QM-05 là cặp,
    không nằm trong registry đơn tài sản."""
    assert "QM-04" in strategies.STRATEGIES
    assert strategies.STRATEGIES["QM-04"] is strategies.qm04_rsi2
    assert "QM-05" not in strategies.STRATEGIES


def test_get_strategy_returns_active_methods():
    assert strategies.get_strategy("QM-01") is strategies.qm01_trend_ema
    assert strategies.get_strategy("QM-02") is strategies.qm02_tsmom
    assert strategies.get_strategy("QM-03") is strategies.qm03_donchian
    assert strategies.get_strategy("QM-06") is strategies.qm06_risk_parity_ml


def test_get_strategy_qm04_active_on_oil_only():
    """QM-04 chỉ được phép trên thị trường ĐẠT (USOIL)."""
    assert config.METHOD_MARKET_STATUS["QM-04"] == {
        "XAUUSD": "eliminated", "USOIL": "active", "BTCUSD": "eliminated"}
    assert strategies.get_strategy("QM-04", "USOIL") is strategies.qm04_rsi2


def test_get_strategy_qm04_refuses_gold_with_reason():
    with pytest.raises(ValueError, match="QM-04.*bị loại trên XAUUSD"):
        strategies.get_strategy("QM-04", "XAUUSD")
    with pytest.raises(ValueError, match="QM-04.*bị loại trên XAUUSD"):
        strategies.get_strategy("QM-04")  # mặc định market=XAUUSD


def test_get_strategy_qm04_refuses_btc_with_reason():
    with pytest.raises(ValueError, match="QM-04.*bị loại trên BTCUSD"):
        strategies.get_strategy("QM-04", "BTCUSD")


def test_get_strategy_qm05_redirects_to_pairs_with_per_pair_status():
    """QM-05 không phải chiến lược đơn tài sản: luôn raise kèm trạng thái
    từng cặp (USOIL-UKOIL active, hai cặp còn lại eliminated)."""
    assert config.METHOD_MARKET_STATUS["QM-05"] == {
        "XAU-XAG": "eliminated", "USOIL-UKOIL": "active",
        "BTC-ETH": "eliminated"}
    with pytest.raises(ValueError, match="QM-05.*src.pairs"):
        strategies.get_strategy("QM-05")
    with pytest.raises(ValueError) as exc:
        strategies.get_strategy("QM-05")
    assert "USOIL-UKOIL" in str(exc.value) and "active" in str(exc.value)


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
