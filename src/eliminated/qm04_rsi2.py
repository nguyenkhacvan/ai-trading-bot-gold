"""QM-04: Đảo chiều ngắn hạn RSI(2) có lọc SMA(100) — ĐÃ BỊ LOẠI.

Trạng thái: ELIMINATED (xem README.md trong thư mục này để biết lý do và
số liệu). Code được giữ nguyên vẹn ở đây để sau này vẫn xem lại / kiểm
chứng được, nhưng KHÔNG còn nằm trong hệ thống chạy chính: không có trong
`config.ACTIVE_METHODS`, không có trong `strategies.STRATEGIES`, và các
runner (run_backtest, run_paper) không chạy nó. Muốn chạy lại phải import
trực tiếp module này — cố tình làm vậy để không ai vô tình dùng lại một
phương pháp đã bị khai tử.
"""

import pandas as pd

from .. import config
from ..indicators import wilder_rsi
from ..strategies import _base


def qm04_rsi2(df: pd.DataFrame) -> pd.DataFrame:
    """QM-04: Đảo chiều ngắn hạn RSI(2) có lọc SMA(100).

    Chỉ mua khi Close > SMA(100) VÀ RSI(2) Wilder < 10. Thoát khi RSI(2) > 70,
    hoặc đóng gãy SMA(100), hoặc tối đa 5 phiên (time stop — engine xử lý
    qua cột max_hold_days). Tối đa 0,5%/lệnh. SL cứng 2 x ATR(14).
    """
    out = _base(df)
    out["rsi2"] = wilder_rsi(out["Close"], config.RSI_PERIOD)
    out["enter"] = (out["Close"] > out["sma100"]) & (out["rsi2"] < config.RSI_BUY_MAX)
    out["exit"] = (out["rsi2"] > config.RSI_EXIT_MIN) | (out["Close"] < out["sma100"])
    out["sl_dist"] = config.SL_ATR_MULT_QM04 * out["atr14"]
    out["fee_bps_1x"] = config.FEE_BPS_1X
    out["fee_bps_2x"] = config.FEE_BPS_2X
    out["risk_pct"] = config.RISK_PCT_LOW  # QM-04 tối đa 0,5%/lệnh
    out["max_hold_days"] = config.MAX_HOLD_DAYS_QM04
    return out
