"""Quản lý vốn theo khung TCU (tầng 06 — Phanh Vốn bằng Code).

Quy tắc (từ báo cáo nghiên cứu):
- Rủi ro 0,5–1% vốn/lệnh, làm tròn XUỐNG về bội 0,01 lot.
- Lot thô < 0,01 -> BỎ LỆNH (không vào lệnh quá nhỏ).
- Kill Switch: lỗ -2% trong một ngày -> dừng giao dịch.
- Tổng phơi nhiễm gộp tối đa 100% vốn.

Ví dụ kiểm chứng trong báo cáo (tài khoản 10.000 USD, rủi ro 1% = 100 USD):
- XAUUSD mua 2.650, SL 2.635 (cách 15 USD), contract 100 oz
  -> 100/(15*100) = 0,0666 -> 0,06 lot (rủi ro thực 90 USD).
- BTCUSD mua 90.000, SL 86.500 -> 100/3.500 = 0,0285 -> 0,02 lot.
- SL cách 12.000 USD -> lot thô 0,0083 < 0,01 -> bỏ lệnh.
"""

import math

from . import config


def lots_from_risk(equity: float, risk_pct: float, entry: float, stop: float,
                   contract_size: float, min_lot: float = 0.01) -> float:
    """Tính số lot theo rủi ro, làm tròn xuống 0,01 lot.

    Trả về 0.0 nếu lot thô < min_lot (bỏ lệnh theo quy tắc TCU).
    Số chữ số thập phân khi làm tròn theo min_lot (0,01 -> 2 chữ số;
    0,0001 -> 4 chữ số) để lot nhỏ (tài khoản cent) không bị round về 0.
    """
    risk_usd = equity * risk_pct
    dist = abs(entry - stop)
    if dist <= 0 or risk_usd <= 0:
        return 0.0
    raw_lots = risk_usd / (dist * contract_size)
    lots = math.floor(raw_lots / min_lot) * min_lot
    decimals = max(2, -int(math.floor(math.log10(min_lot)))) if min_lot < 1 else 0
    lots = round(lots, decimals)
    if lots < min_lot:
        return 0.0
    return lots


def risk_usd_for_lots(lots: float, entry: float, stop: float,
                      contract_size: float) -> float:
    """Rủi ro USD thực tế nếu chạm SL với số lot đã cho."""
    return lots * contract_size * abs(entry - stop)


class KillSwitch:
    """Phanh -2%/ngày: theo dõi lỗ trong ngày, khóa giao dịch khi chạm ngưỡng.

    Cách dùng: đầu mỗi phiên gọi new_day(equity); sau mỗi lần cập nhật vốn
    gọi update(equity). Khi tripped -> True, không mở lệnh mới cho tới khi
    reset() vào phiên sau.
    """

    def __init__(self, threshold: float = config.KILL_SWITCH_DAILY):
        self.threshold = threshold  # ví dụ -0.02
        self._day_start_equity: float | None = None
        self.tripped = False

    def new_day(self, equity: float) -> None:
        self._day_start_equity = equity
        self.tripped = False

    def update(self, equity: float) -> bool:
        if self._day_start_equity is None or self._day_start_equity <= 0:
            return False
        daily_ret = equity / self._day_start_equity - 1.0
        if daily_ret <= self.threshold:
            self.tripped = True
        return self.tripped

    @property
    def blocked(self) -> bool:
        return self.tripped
