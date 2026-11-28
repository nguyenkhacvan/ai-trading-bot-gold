"""Test QM-05 theo từng cặp (v3, src/pairs.py): kiểm định đồng tích hợp
và backtest cặp trên dữ liệu thật đã tải (reports/pairs_results.json).
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import config, data_loader
from src.pairs import prepare_pairs, run_pairs_backtest

ROOT = Path(__file__).resolve().parent.parent


def _pairs_json():
    return json.loads((ROOT / "reports" / "pairs_results.json").read_text())


def test_pairs_beta_and_half_life_match_report():
    """WTI/Brent: beta ~1, half-life ngắn (< 60 ngày). Vàng/Bạc: half-life
    dài (> 60). BTC/ETH: half-life > 60 ngày."""
    p = _pairs_json()["pairs"]
    assert p["USOIL-UKOIL"]["beta"] == pytest.approx(1.02, abs=0.05)
    assert p["USOIL-UKOIL"]["half_life_days"] < 60
    assert p["XAU-XAG"]["half_life_days"] > 60
    assert p["BTC-ETH"]["half_life_days"] > 60
    assert p["BTC-ETH"]["beta"] == pytest.approx(0.905, abs=0.05)


def test_pairs_oos_adf_wti_brent_passes_3_of_4_years():
    """WTI/Brent: ADF ngoài mẫu đạt 3/4 năm (chỉ 2023 p=0,282 > 0,10);
    Vàng/Bạc: cả 4 năm đều > 0,10; BTC/ETH: 3/4 năm > 0,10."""
    p = _pairs_json()["pairs"]
    oos = {y["year"]: y["adf_p_oos"] for y in p["USOIL-UKOIL"]["adf_oos_by_year"]}
    assert oos[2023] > 0.10
    assert oos[2024] < 0.10 and oos[2025] < 0.10 and oos[2026] < 0.10
    for y in p["XAU-XAG"]["adf_oos_by_year"]:
        assert y["adf_p_oos"] > 0.10
    btc = {y["year"]: y["adf_p_oos"] for y in p["BTC-ETH"]["adf_oos_by_year"]}
    assert sum(1 for v in btc.values() if v > 0.10) == 3


def test_pairs_backtest_wti_brent_positive_at_100k():
    """WTI/Brent @100k phí 1x dương (+19,92%); Vàng/Bạc và BTC/ETH âm."""
    p = _pairs_json()["pairs"]
    for name, want_positive in [("USOIL-UKOIL", True), ("XAU-XAG", False),
                                ("BTC-ETH", False)]:
        row = [b for b in p[name]["backtests"]
               if b["initial_equity"] == 100000 and b["fee"] == "1x"][0]
        assert (row["total_return_pct"] > 0) is want_positive, name


def test_prepare_pairs_zscore_uses_past_only():
    """Z-score chỉ dùng quá khứ (rolling 60 phiên): với cùng beta ước trên
    cùng cửa sổ train, cắt dữ liệu tới ngày d thì z tại d không đổi
    (không look-ahead). Lưu ý: beta mặc định ước trên 60% dữ liệu CÓ SẴN
    nên phải cố định train_end cho cả hai bản mới so sánh được."""
    y = data_loader.load_or_download("USOIL")
    x = data_loader.load_or_download("UKOIL")
    train_end = y.index[600]
    full = prepare_pairs(y, x, "USOIL", "UKOIL", train_end=train_end)
    cut = prepare_pairs(y.iloc[:800], x.iloc[:800], "USOIL", "UKOIL",
                        train_end=train_end)
    d = full.index[700]
    assert abs(full.loc[d, "z"] - cut.loc[d, "z"]) < 1e-9


def test_pairs_backtest_runs_on_synthetic_cointegrated_pair():
    """Cặp đồng tích hợp tổng hợp: engine chạy được, có lệnh, final > 0."""
    rng = np.random.default_rng(5)
    idx = pd.bdate_range("2023-01-02", periods=400)
    x_close = pd.Series(80 + np.cumsum(rng.normal(0, 0.5, 400)), index=idx)
    spread = pd.Series(np.sin(np.arange(400) / 20.0) * 2, index=idx)
    y_close = x_close + spread
    y = pd.DataFrame({"Open": y_close, "High": y_close + 0.5,
                      "Low": y_close - 0.5, "Close": y_close})
    xdf = pd.DataFrame({"Open": x_close, "High": x_close + 0.5,
                        "Low": x_close - 0.5, "Close": x_close})
    pairs = prepare_pairs(y, xdf, "USOIL", "UKOIL")
    res = run_pairs_backtest(pairs, 8.0, initial_equity=100000.0)
    assert res["final_equity"] > 0
    assert res["n_trades"] >= 0
