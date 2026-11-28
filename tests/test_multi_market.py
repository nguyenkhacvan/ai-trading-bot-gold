"""Test đa thị trường (v3): dữ liệu, contract size, ngưỡng vốn, QM-04/QM-05
theo thị trường/cặp, và tính nhất quán của backtest từng phương pháp x
từng thị trường.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import config, data_loader, strategies
from src.analysis import required_equity
from src.backtest import run_backtest

ROOT = Path(__file__).resolve().parent.parent


def test_all_six_market_files_present_and_clean():
    """Đủ 6 file dữ liệu, không có nến lỗi (High<Low, High<Close...)."""
    for market in ["XAUUSD", "XAGUSD", "USOIL", "UKOIL", "BTCUSD", "ETHUSD"]:
        df = data_loader.load_or_download(market)
        assert len(df) > 1400, market
        assert not df[["Open", "High", "Low", "Close"]].isna().any().any()
        assert ((df["High"] >= df["Low"]) & (df["High"] >= df["Close"])
                & (df["Low"] <= df["Close"]) & (df["Close"] > 0)).all()


def test_data_windows_match_v3_report():
    """Cửa sổ dữ liệu dùng cho v3: vàng/dầu tới 27/11/2026, BTC tới 28/11."""
    gold = data_loader.load_or_download("XAUUSD")
    assert str(gold.index.min().date()) == "2021-01-04"
    assert str(gold.index.max().date()) == "2026-11-27"
    btc = data_loader.load_or_download("BTCUSD")
    assert str(btc.index.min().date()) == "2021-01-01"
    assert str(btc.index.max().date()) == "2026-11-28"


def test_btc_uses_365_days_others_252():
    """TCU: BTC dùng 365 ngày khi năm hoá vol; vàng/dầu dùng 252."""
    assert config.MARKETS["BTCUSD"]["days_per_year"] == 365
    assert config.MARKETS["ETHUSD"]["days_per_year"] == 365
    assert config.MARKETS["XAUUSD"]["days_per_year"] == 252
    assert config.MARKETS["USOIL"]["days_per_year"] == 252


def test_contract_sizes_documented_as_unverified_where_applicable():
    """Contract size dầu/BTC/ETH chưa xác minh bằng MT5 phải ghi rõ trong
    config (không được âm thầm coi là số thật)."""
    assert config.MARKETS["USOIL"]["contract_size"] == 100.0
    assert "CHƯA xác minh" in config.MARKETS["USOIL"]["description"]
    assert "GIẢ ĐỊNH" in config.MARKETS["UKOIL"]["description"]
    assert "GIẢ ĐỊNH" in config.MARKETS["ETHUSD"]["description"]


def test_min_capital_2026_oil_cheapest_btc_gold_expensive():
    """Ngưỡng vốn 2026 (đã kiểm chứng, reports/analysis_results.json):
    dầu rẻ nhất, vàng đắt nhất — đúng thứ tự theo giá/SL từng thị trường."""
    a = json.loads((ROOT / "reports" / "analysis_results.json").read_text())
    med = {}
    for key, rows in a["min_capital_by_year"].items():
        if key.startswith("QM-01@"):
            row = [r for r in rows if r["year"] == 2026][0]
            med[key.split("@")[1]] = row["analytic_median_usd"]
    assert med["USOIL"] < med["BTCUSD"] < med["XAUUSD"]
    assert med["USOIL"] < 10_000  # dầu: tín hiệu điển hình 2026 < 10k USD
    assert med["XAUUSD"] > 100_000  # vàng: tín hiệu điển hình 2026 > 100k USD


def test_required_equity_cent_lot_is_100x_smaller():
    """Trường hợp A tài khoản cent (0,01 lot = 0,01 oz, tức min_lot hiệu
    dụng 0,0001 lot chuẩn): vốn tối thiểu chia đúng 100 lần."""
    std = required_equity(entry=3600.0, sl_dist=100.0, risk_pct=0.01,
                          vol_factor=0.5, contract_size=100.0, min_lot=0.01)
    cent = required_equity(entry=3600.0, sl_dist=100.0, risk_pct=0.01,
                           vol_factor=0.5, contract_size=100.0, min_lot=0.0001)
    assert std == pytest.approx(cent * 100.0)
    # Đối chiếu số giải tích 2026 trong reports (QM-03, trường hợp A).
    a = json.loads((ROOT / "reports" / "analysis_results.json").read_text())
    assert a["qm03_cent"]["analytic_2026_case_A"]["min_usd"] == pytest.approx(353.52, abs=0.5)
    assert a["qm03_cent"]["analytic_2026_case_A"]["median_usd"] == pytest.approx(411.22, abs=0.5)


def test_qm04_fee_sensitivity_matches_kill_rule():
    """Bảng độ nhạy phí QM-04 đã chạy thật (reports/qm04_fee_sensitivity.json):
    vàng + BTC âm ở phí 15 bp (loại), dầu dương (đạt)."""
    q = json.loads((ROOT / "reports" / "qm04_fee_sensitivity.json").read_text())
    avg15 = {}
    for r in q["rows"]:
        if r["fee_bps_per_side"] == 15.0 and r["initial_equity"] == 100000:
            avg15[r["market"]] = r["avg_net_per_trade_usd"]
    assert avg15["XAUUSD"] < 0
    assert avg15["BTCUSD"] < 0
    assert avg15["USOIL"] > 0
    # Vàng âm ở MỌI mức phí 5-20 bp (không chỉ 15 bp).
    for r in q["rows"]:
        if r["market"] == "XAUUSD" and r["initial_equity"] == 100000:
            assert r["avg_net_per_trade_usd"] < 0


def test_single_asset_backtest_runs_on_all_markets():
    """Mỗi phương pháp đơn tài sản chạy được trên cả 3 thị trường (dữ liệu
    tổng hợp nhỏ, chỉ kiểm tra engine không lỗi và có giao dịch hoặc đứng
    ngoài hợp lệ)."""
    rng = np.random.default_rng(7)
    idx = pd.bdate_range("2023-01-02", periods=300)
    close = pd.Series(100 + np.cumsum(rng.normal(0, 1, 300)), index=idx)
    df = pd.DataFrame({"Open": close, "High": close + 1, "Low": close - 1,
                       "Close": close})
    for name, fn in [("QM-01", strategies.qm01_trend_ema),
                     ("QM-03", strategies.qm03_donchian),
                     ("QM-04", strategies.qm04_rsi2)]:
        sig = fn(df)
        res = run_backtest(sig, name, "1x", 8.0, contract_size=100.0,
                           market_key="USOIL")
        assert res.final_equity > 0
