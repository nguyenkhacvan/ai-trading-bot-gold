"""Test mô hình swap/spread theo kịch bản (v3, src/swap.py).

Số swap/spread lấy từ research-v3 §8.3 (tra cứu công khai 29/11/2026) —
đây là GIẢ ĐỊNH kịch bản, test khóa đúng các con số đã chốt trong code
và công thức quy đổi, không khẳng định đó là phí thật của broker nào.
"""

from datetime import date

import pytest

from src.swap import SWAP_SCENARIOS, fee_bps_from_spread, swap_per_night


def test_swap_scenarios_have_all_markets_and_levels():
    for market in ["XAUUSD", "USOIL", "BTCUSD"]:
        assert set(SWAP_SCENARIOS[market]) == {"low", "mid", "high"}


def test_swap_gold_long_mid_is_minus_58_per_lot_per_night():
    # Thứ Hai (không nhân 3): long 1 lot vàng, kịch bản mid = -58 USD/đêm.
    assert swap_per_night("XAUUSD", "mid", +1, 1.0, 0.0,
                           date(2026, 11, 2)) == pytest.approx(-58.0)


def test_swap_gold_triple_on_wednesday():
    # Thứ Tư (ngày 2): swap x3 cho vàng.
    assert swap_per_night("XAUUSD", "mid", +1, 1.0, 0.0,
                           date(2026, 11, 4)) == pytest.approx(-58.0 * 3)
    # Thứ Năm: không nhân 3.
    assert swap_per_night("XAUUSD", "mid", +1, 1.0, 0.0,
                           date(2026, 11, 5)) == pytest.approx(-58.0)


def test_swap_oil_long_is_positive_in_low_scenario():
    # Dầu long DƯƠNG (+3,04 USD/lot/đêm, kịch bản low) — khác hẳn vàng.
    assert swap_per_night("USOIL", "low", +1, 1.0, 0.0,
                           date(2026, 11, 2)) == pytest.approx(3.04)
    # Dầu nhân 3 vào thứ Sáu (ngày 4), không phải thứ Tư.
    assert swap_per_night("USOIL", "low", +1, 1.0, 0.0,
                           date(2026, 11, 6)) == pytest.approx(3.04 * 3)
    assert swap_per_night("USOIL", "low", +1, 1.0, 0.0,
                           date(2026, 11, 4)) == pytest.approx(3.04)


def test_swap_scales_with_lots():
    assert swap_per_night("XAUUSD", "low", +1, 0.06, 0.0,
                           date(2026, 11, 2)) == pytest.approx(-50.0 * 0.06)


def test_swap_btc_is_percent_of_notional_assumption():
    # BTC: GIẢ ĐỊNH -20%/năm trên notional (mid), quy đổi theo ngày (/365).
    # low = 0 (không tính swap) — đúng như bảng kịch bản.
    assert swap_per_night("BTCUSD", "low", +1, 0.01, 60000.0,
                           date(2026, 11, 2)) == pytest.approx(0.0)
    assert swap_per_night("BTCUSD", "mid", +1, 0.01, 60000.0,
                           date(2026, 11, 2)) == pytest.approx(60000 * -0.20 / 365)


def test_fee_bps_from_spread_formula():
    # fee = (spread/2)/giá * 10000 + trượt giá 2 bp.
    # Vàng mid: spread 0,25, giá 3600 -> (0,125/3600)*10000 + 2 ≈ 2,35 bp.
    assert fee_bps_from_spread("XAUUSD", "mid", 3600.0) == pytest.approx(2.347, abs=0.01)
    # Phí suy ra từ spread thật NHỎ HƠN NHIỀU so với phí TCU 8 bp — đúng
    # như research-v3 §8.3.1 cảnh báo (8 bp bao gồm spread + trượt + hoa hồng).
    assert fee_bps_from_spread("XAUUSD", "mid", 3600.0) < 8.0
