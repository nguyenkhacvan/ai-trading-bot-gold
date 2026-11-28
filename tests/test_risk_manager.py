"""Test quản lý vốn: ví dụ số học trong báo cáo TCU + kill switch."""

from src import config
from src.risk_manager import KillSwitch, lots_from_risk, risk_usd_for_lots


def test_lot_gold_example_from_tcu():
    # TCU: vốn 10.000 USD, rủi ro 1% = 100 USD; mua 2.650, SL 2.635 (cách
    # 15 USD), contract 100 oz -> 100/(15*100) = 0,0666 -> 0,06 lot.
    lots = lots_from_risk(10_000, 0.01, 2650, 2635, 100)
    assert lots == 0.06
    assert risk_usd_for_lots(lots, 2650, 2635, 100) == 90.0


def test_lot_btc_example_from_tcu():
    # Mua 90.000, SL 86.500 -> 100/3.500 = 0,0285 -> 0,02 lot.
    lots = lots_from_risk(10_000, 0.01, 90_000, 86_500, 1)
    assert lots == 0.02


def test_lot_below_min_is_rejected():
    # SL cách 12.000 USD -> lot thô 0,0083 < 0,01 -> bỏ lệnh (trả 0).
    lots = lots_from_risk(10_000, 0.01, 90_000, 78_000, 1)
    assert lots == 0.0


def test_lot_rounds_down_not_up():
    # Lot thô 0,0699 phải về 0,06 chứ không lên 0,07.
    lots = lots_from_risk(10_000, 0.01, 2650, 2635.7, 100)
    assert lots == 0.06


def test_kill_switch_trips_at_minus_two_percent():
    ks = KillSwitch()
    ks.new_day(10_000)
    assert ks.update(9_900) is False   # -1%: chưa chạm
    assert ks.update(9_800) is True    # -2%: chạm
    assert ks.blocked is True
    ks.new_day(9_800)                  # phiên mới: reset
    assert ks.blocked is False
    assert ks.update(9_700) is False   # -1,02% so với đầu phiên mới
