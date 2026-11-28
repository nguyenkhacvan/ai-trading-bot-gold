"""Test ngưỡng vốn tối thiểu: công thức giải tích + kiểm chứng backtest.

Công thức (xem src/analysis.py): engine làm tròn lot HAI lần (theo rủi
ro rồi sau hệ số vol), nên muốn vào được lệnh cần đồng thời
- Ràng buộc rủi ro: E >= ceil(1/vol_factor)*min_lot*sl_dist*cs/risk_pct
- Ràng buộc phơi nhiễm: E >= min_lot*cs*entry/max_exposure_pct
Vốn tối thiểu = max của hai ràng buộc.
"""

import pandas as pd
import pytest

from src import config, data_loader, strategies
from src.analysis import (min_capital_by_year, required_equity,
                          signal_required_equities, verified_min_capital)
from src.backtest import run_backtest


def test_required_equity_tcu_example():
    # Ví dụ TCU: mua 2.650, SL cách 15 USD, rủi ro 1%, vol_factor 1.
    # Ràng buộc rủi ro: 0,01*15*100/0,01 = 1.500 USD.
    # Ràng buộc phơi nhiễm: 0,01*100*2.650/1,0 = 2.650 USD.
    # -> vốn tối thiểu 2.650 USD (phơi nhiễm là ràng buộc chặt hơn).
    assert required_equity(2650, 15, 0.01, 1.0) == 2650.0


def test_required_equity_vol_factor_raises_minimum():
    # vol_factor 0,68 -> ceil(1/0,68) = 2 bước lot.
    # Ràng buộc rủi ro: 2*0,01*15*100/0,01 = 3.000 USD.
    # Phơi nhiễm vẫn 2.650 USD -> đáp án 3.000 USD.
    assert required_equity(2650, 15, 0.01, 0.68) == 3000.0
    # Với SL xa hơn (50 USD): rủi ro 2*0,01*50*100/0,01 = 10.000 USD.
    assert required_equity(2650, 50, 0.01, 0.68) == 10000.0


def test_required_equity_high_vol_2026_case():
    # Trường hợp 2026: giá ~4.000, SL = 2,5*ATR(91,5) = 228,75, vol 0,6.
    # ceil(1/0,6) = 2 -> rủi ro: 2*0,01*228,75*100/0,01 = 45.750 USD.
    # Phơi nhiễm: 0,01*100*4.000 = 4.000 USD. -> 45.750 USD.
    assert required_equity(4000, 228.75, 0.01, 0.6) == pytest.approx(45750.0)


def test_required_equity_impossible_cases():
    assert required_equity(2650, 15, 0.01, 0.0) == float("inf")
    assert required_equity(2650, 0, 0.01, 1.0) == float("inf")
    assert required_equity(2650, -5, 0.01, 1.0) == float("inf")


def test_verified_min_capital_matches_analytic_qm01_2023():
    """Vốn tối thiểu kiểm chứng bằng backtest phải khớp công thức giải tích
    (sai số < 5% — phần chênh là làm tròn lot và bisection 100 USD)."""
    gold = data_loader.load_or_download("XAUUSD")
    sig = strategies.qm01_trend_ema(gold)
    window = sig[sig.index.year == 2023]
    analytic = signal_required_equities(window)
    finite = analytic[analytic["required_equity"].apply(lambda x: x != float("inf"))]
    analytic_min = float(finite["required_equity"].min())
    verified = verified_min_capital(window, "QM-01", config.FEE_BPS_1X)
    assert verified is not None
    assert abs(verified - analytic_min) / analytic_min < 0.05
    # Ở mức verified phải có >= 1 lệnh; ở mức thấp hơn 200 USD thì 0 lệnh.
    assert run_backtest(window, "QM-01", "1x", config.FEE_BPS_1X,
                        initial_equity=verified).n_trades >= 1
    if verified > 500:
        assert run_backtest(window, "QM-01", "1x", config.FEE_BPS_1X,
                            initial_equity=verified - 200).n_trades == 0


def test_min_capital_by_year_structure():
    gold = data_loader.load_or_download("XAUUSD")
    sig = strategies.qm03_donchian(gold)
    rows = min_capital_by_year(sig, "QM-03", config.FEE_BPS_QM03_1X, [2023, 2024])
    assert len(rows) == 2
    for row in rows:
        assert row["year"] in (2023, 2024)
        assert row["n_signals"] > 0
        assert row["verified_min_usd"] is not None
        assert row["verified_min_usd"] > 0
        # Vốn kiểm chứng không được nhỏ hơn min giải tích quá 5%.
        assert (row["verified_min_usd"]
                >= row["analytic_min_usd"] * 0.95)


def test_min_capital_rises_with_price():
    """Ngưỡng vốn điển hình (median qua các tín hiệu) tăng rõ theo năm
    khi giá vàng và ATR tăng; vốn tối thiểu đã kiểm chứng năm 2026 cao
    hơn hẳn 2025 và 2024."""
    gold = data_loader.load_or_download("XAUUSD")
    sig = strategies.qm01_trend_ema(gold)
    rows = min_capital_by_year(sig, "QM-01", config.FEE_BPS_1X,
                               [2021, 2024, 2025, 2026])
    by_year = {r["year"]: r for r in rows}
    assert (by_year[2021]["analytic_median_usd"]
            < by_year[2024]["analytic_median_usd"]
            < by_year[2026]["analytic_median_usd"])
    assert (by_year[2024]["verified_min_usd"]
            < by_year[2025]["verified_min_usd"]
            < by_year[2026]["verified_min_usd"])
