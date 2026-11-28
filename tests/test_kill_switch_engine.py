"""Test kill switch trong engine backtest (không chỉ lớp KillSwitch).

Cơ chế gây chạm phanh: vị thế long giữ lâu, giá vàng tăng gấp đôi (quy mô
vị thế tính theo vốn lúc vào lệnh giờ chiếm tỉ trọng lớn trong vốn), rồi
một phiên giảm mạnh ~-2,06% vốn mà không chạm SL (SL cố định lúc vào
lệnh, không trailing). Đúng cơ chế đã gây ra lần chạm duy nhất trong
backtest v1 (21/10/2025, -2,09%).
"""

import pandas as pd
import pytest

from src.backtest import run_backtest


def _kill_switch_df(drop_close: float):
    """5 phiên: vào lệnh phiên 1 @100, giá tăng gấp đôi phiên 2, giảm mạnh
    phiên 3 (Close = drop_close), phiên 4 để đóng lệnh, phiên 5 kết thúc.
    enter=True ở phiên 0 (tín hiệu cho phiên 1) và phiên 3 (tín hiệu cho
    phiên 4 — để kiểm tra phanh có chặn lệnh mới phiên 4 không)."""
    idx = pd.bdate_range("2024-01-02", periods=6)
    return pd.DataFrame({
        "Open": [100.0, 100.0, 100.0, 200.0, 95.0, 95.0],
        "High": [100.0, 100.0, 200.0, 200.0, 95.0, 95.0],
        "Low": [100.0, 99.0, 100.0, 90.0, 90.0, 90.0],
        "Close": [100.0, 100.0, 200.0, drop_close, 95.0, 95.0],
        "enter": [True, False, False, True, False, False],
        "exit": [False, False, False, False, False, False],
        "sl_dist": [50.0] * 6,
        "vol_factor": [1.0] * 6,
        "risk_pct": [0.01] * 6,
    }, index=idx)


def test_kill_switch_trips_and_blocks_next_day_entry():
    # Phiên 3: vốn cuối phiên 2 là 10.199,80 (2 oz x 200 USD); cuối phiên 3
    # còn 9.989,80 (2 oz x 95 USD) -> -2,06% -> chạm phanh.
    sig = _kill_switch_df(drop_close=95.0)
    r = run_backtest(sig, "QM-TEST", "1x", 8.0, initial_equity=10_000.0)
    assert r.kill_switch_trips == 1
    # Chỉ 1 lệnh: vào phiên 1, đóng ở giá mở cửa phiên 4 vì kill switch.
    # Lệnh mới phiên 4 bị chặn dù phiên 3 có tín hiệu enter.
    assert r.n_trades == 1
    t = r.trades[0]
    assert str(t.entry_date.date()) == "2024-01-03"
    assert str(t.exit_date.date()) == "2024-01-08"
    assert t.exit_reason == "kill_switch"
    # P/L: gộp 2*(95-100) = -10; phí vào 0,20 + phí ra 0,19 = 0,39.
    assert t.pnl_net == pytest.approx(-10.39)


def test_no_trip_when_drop_is_just_under_threshold():
    # Phiên 3 đóng ở 100 USD (thay vì 95): vốn cuối phiên 9.999,80,
    # -1,96% -> chưa chạm phanh, vị thế giữ tới cuối cửa sổ.
    sig = _kill_switch_df(drop_close=100.0)
    r = run_backtest(sig, "QM-TEST", "1x", 8.0, initial_equity=10_000.0)
    assert r.kill_switch_trips == 0
    assert r.n_trades == 1
    assert r.trades[0].exit_reason == "window_end"
