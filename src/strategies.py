"""6 phương pháp QM-01..QM-06 (v3: đủ 6, trên 3 thị trường).

QM-04 và QM-05 đã bị loại CHỈ TRÊN VÀNG ở v2 — v3 kiểm thử lại theo từng
thị trường/cặp (xem REPORT v3 §2): code QM-04 nằm ở đây (dùng chung cho
mọi thị trường, quyết định giữ/loại theo từng thị trường ghi trong
config.METHOD_MARKET_STATUS); QM-05 nằm ở src/pairs.py (từng cặp riêng).
`strategies.STRATEGIES` vẫn chỉ chứa 4 phương pháp chạy trên vàng để
không phá vỡ hành vi v2; truy cập theo thị trường qua get_strategy()
với tham số market (xem cuối file).
- Mọi tín hiệu tính trên nến ĐÃ ĐÓNG của phiên t; engine chỉ khớp ở giá MỞ
  CỬA phiên t+1 (shift(1)) — không bao giờ dùng giá đóng của phiên t để
  vào lệnh trong cùng phiên (chống look-ahead).
- Cột `enter` / `exit`: True tại phiên t nghĩa là lệnh được khớp ở phiên t+1.
- Cột `sl_dist`: khoảng cách dừng lỗ (USD/oz) dùng để tính lot theo rủi ro.
- Cột `vol_factor`: hệ số Vol Targeting (<= 1), nhân vào cỡ vị thế.
- Cột `fee_bps_1x` / `fee_bps_2x`: phí mỗi chiều theo đặc tả từng phương pháp.

Các hàm chiến lược nhận thêm tham số tuỳ chọn (mặc định = đặc tả TCU) để
phục vụ phân tích độ nhạy tham số — không dùng để tối ưu rồi báo cáo trên
cùng dữ liệu.
"""

import numpy as np
import pandas as pd

from . import config
from .indicators import (donchian_high, donchian_low, ema, rolling_vol_annualised,
                         sma, wilder_atr, wilder_rsi)


def _base(df: pd.DataFrame, ema_fast: int | None = None,
          ema_slow: int | None = None,
          target_vol: float | None = None,
          days_per_year: int = 252) -> pd.DataFrame:
    """Thêm các chỉ báo dùng chung: EMA, ATR, vol, SMA.

    days_per_year: 252 cho Vàng/Dầu, 365 cho BTC/ETH (TCU: riêng BTC dùng
    365 ngày khi năm hoá biến động; xem research-v3 §2.1).
    """
    ema_fast = config.EMA_FAST if ema_fast is None else ema_fast
    ema_slow = config.EMA_SLOW if ema_slow is None else ema_slow
    target_vol = (config.TARGET_VOL_ANNUAL if target_vol is None
                  else target_vol)
    out = df.copy()
    out["ema20"] = ema(out["Close"], ema_fast)
    out["ema100"] = ema(out["Close"], ema_slow)
    out["atr14"] = wilder_atr(out["High"], out["Low"], out["Close"],
                              config.ATR_PERIOD)
    out["vol30"] = rolling_vol_annualised(out["Close"], config.VOL_WINDOW,
                                          days_per_year)
    out["vol_factor"] = np.minimum(
        1.0, target_vol / out["vol30"].replace(0, np.nan))
    out["vol_factor"] = out["vol_factor"].fillna(1.0).clip(0, 1)
    out["sma100"] = sma(out["Close"], config.SMA_FILTER)
    out["sma50"] = sma(out["Close"], 50)
    return out


def qm01_trend_ema(df: pd.DataFrame, ema_fast: int | None = None,
                   ema_slow: int | None = None,
                   target_vol: float | None = None,
                   sl_mult: float | None = None,
                   days_per_year: int = 252) -> pd.DataFrame:
    """QM-01: Xu hướng EMA 20/100 + Vol Targeting.

    Giữ (long) khi EMA(20) > EMA(100); đứng ngoài khi ngược lại.
    SL = 2,5 x ATR(14). Phí 8 bp/chiều (2x = 16 bp).
    days_per_year: 365 cho BTC/ETH, 252 cho Vàng/Dầu.
    """
    sl_mult = config.SL_ATR_MULT_QM01 if sl_mult is None else sl_mult
    out = _base(df, ema_fast=ema_fast, ema_slow=ema_slow,
                target_vol=target_vol, days_per_year=days_per_year)
    out["enter"] = out["ema20"] > out["ema100"]
    out["exit"] = out["ema20"] <= out["ema100"]
    out["sl_dist"] = sl_mult * out["atr14"]
    out["fee_bps_1x"] = config.FEE_BPS_1X
    out["fee_bps_2x"] = config.FEE_BPS_2X
    out["risk_pct"] = config.RISK_PCT
    return out


def qm02_tsmom(df: pd.DataFrame, lookback: int | None = None,
               days_per_year: int = 252) -> pd.DataFrame:
    """QM-02: Động lượng đa tài sản TSMOM Inverse-Vol — bản thích ứng 1 tài sản.

    Gốc TCU: cuối tháng, mom = P_t/P_{t-126} - 1; giữ mã có mom > 0, tỉ trọng
    ∝ 1/σ; cả 3 mã âm thì giữ 100% tiền mặt; tái cân bằng cuối tháng.
    Vì phạm vi mới chỉ có vàng: giữ vàng khi mom > 0, giữ tiền mặt khi mom
    <= 0. Quyết định chốt cuối tháng, áp dụng từ phiên đầu tháng sau
    (engine khớp ở phiên sau tín hiệu nên đúng shift(1)).
    SL để tính lot: dùng 2,5 x ATR(14) như QM-01 (TCU không định SL riêng
    cho QM-02; thoát chính bằng momentum). Phí 8/16 bp.
    """
    lookback = config.TSMOM_LOOKBACK if lookback is None else lookback
    out = _base(df, days_per_year=days_per_year)
    mom = out["Close"] / out["Close"].shift(lookback) - 1
    # Chỉ chốt quyết định vào phiên cuối tháng, rồi giữ nguyên trong tháng sau.
    is_month_end = out.index.to_series().dt.is_month_end
    mom_monthly = mom.where(is_month_end).ffill()
    out["mom126"] = mom_monthly
    out["enter"] = mom_monthly > 0
    out["exit"] = mom_monthly <= 0
    out["sl_dist"] = config.SL_ATR_MULT_QM01 * out["atr14"]
    out["fee_bps_1x"] = config.FEE_BPS_1X
    out["fee_bps_2x"] = config.FEE_BPS_2X
    out["risk_pct"] = config.RISK_PCT
    # QM-02: giảm 50% quy mô khi drawdown -10% (engine áp dụng)
    out["halve_on_dd"] = True
    return out


def qm03_donchian(df: pd.DataFrame, dc_high: int | None = None,
                  dc_low: int | None = None,
                  sl_mult: float | None = None,
                  days_per_year: int = 252) -> pd.DataFrame:
    """QM-03: Phá vỡ kênh Donchian 55/20 (Turtle).

    Vào khi Close > max(Close, 55 nến trước); về 0 khi Close < min(Close,
    20 nến trước). SL cứng 2 x ATR(14). Phí 10 bp/chiều (2x = 20 bp).
    """
    dc_high = config.DONCHIAN_HIGH if dc_high is None else dc_high
    dc_low = config.DONCHIAN_LOW if dc_low is None else dc_low
    sl_mult = config.SL_ATR_MULT_QM03 if sl_mult is None else sl_mult
    out = _base(df, days_per_year=days_per_year)
    dc_high_s = donchian_high(out["Close"], dc_high)
    dc_low_s = donchian_low(out["Close"], dc_low)
    out["dc_high55"] = dc_high_s
    out["dc_low20"] = dc_low_s
    out["enter"] = out["Close"] > dc_high_s
    out["exit"] = out["Close"] < dc_low_s
    out["sl_dist"] = sl_mult * out["atr14"]
    out["fee_bps_1x"] = config.FEE_BPS_QM03_1X
    out["fee_bps_2x"] = config.FEE_BPS_QM03_2X
    out["risk_pct"] = config.RISK_PCT
    return out


def qm04_rsi2(df: pd.DataFrame, days_per_year: int = 252) -> pd.DataFrame:
    """QM-04: Đảo chiều ngắn hạn RSI(2) có lọc SMA(100) — KHÔI PHỤC ở v3.

    Chỉ mua khi Close > SMA(100) VÀ RSI(2) Wilder < 10. Thoát khi RSI(2) > 70,
    hoặc đóng gãy SMA(100), hoặc tối đa 5 phiên (time stop — engine xử lý
    qua cột max_hold_days). Tối đa 0,5%/lệnh. SL cứng 2 x ATR(14).
    Trạng thái giữ/loại THEO TỪNG THỊ TRƯỜNG (v2 chỉ loại trên vàng):
    xem config.METHOD_MARKET_STATUS và REPORT v3 §2. Logic giống hệt bản
    đã loại ở src/eliminated/qm04_rsi2.py (giữ nguyên để đối chiếu).
    """
    out = _base(df, days_per_year=days_per_year)
    out["rsi2"] = wilder_rsi(out["Close"], config.RSI_PERIOD)
    out["enter"] = (out["Close"] > out["sma100"]) & (out["rsi2"] < config.RSI_BUY_MAX)
    out["exit"] = (out["rsi2"] > config.RSI_EXIT_MIN) | (out["Close"] < out["sma100"])
    out["sl_dist"] = config.SL_ATR_MULT_QM04 * out["atr14"]
    out["fee_bps_1x"] = config.FEE_BPS_1X
    out["fee_bps_2x"] = config.FEE_BPS_2X
    out["risk_pct"] = config.RISK_PCT_LOW  # QM-04 tối đa 0,5%/lệnh
    out["max_hold_days"] = config.MAX_HOLD_DAYS_QM04
    return out


def qm06_risk_parity_ml(df: pd.DataFrame, ml_prob: pd.Series | None = None,
                        ml_threshold: float | None = None,
                        days_per_year: int = 252) -> pd.DataFrame:
    """QM-06: Risk Parity + ML Meta-Labelling — bản thích ứng 1 tài sản.

    Gốc TCU (3 tài sản): lớp 1 tín hiệu QM-01/QM-02; lớp 2 ML (<=5 đặc trưng)
    dự báo P(lãi) > 0,55; lớp 3 Risk Parity (mỗi tài sản 1/3 tổng rủi ro).
    Vì chỉ có vàng: lớp 1 = tín hiệu QM-01; lớp 2 = ML filter (cột ml_prob
    do module ml_filter tính, expanding window, không rò rỉ); lớp 3 =
    Vol Targeting (risk parity 1 tài sản suy biến thành chia lot theo vol).
    Khi không có ml_prob (chạy ablation không-ML), chỉ dùng lớp 1 + 3.
    """
    ml_threshold = (config.ML_PROB_THRESHOLD if ml_threshold is None
                    else ml_threshold)
    out = qm01_trend_ema(df, days_per_year=days_per_year)
    if ml_prob is not None:
        out["ml_prob"] = ml_prob.reindex(out.index)
        out["enter"] = out["enter"] & (out["ml_prob"] > ml_threshold)
    else:
        out["ml_prob"] = np.nan
    out["halve_on_dd"] = True
    return out


#: Chiến lược đơn tài sản (QM-05 là giao dịch cặp, nằm ở src/pairs.py).
#: QM-04 có mặt ở đây vì v3 khôi phục và kiểm thử lại theo từng thị trường;
#: việc giữ/loại trên từng thị trường do config.METHOD_MARKET_STATUS quyết
#: định và được get_strategy() chặn (không phải do vắng mặt trong dict).
STRATEGIES = {
    "QM-01": qm01_trend_ema,
    "QM-02": qm02_tsmom,
    "QM-03": qm03_donchian,
    "QM-04": qm04_rsi2,
    "QM-06": qm06_risk_parity_ml,
}


def get_strategy(method: str, market: str = "XAUUSD"):
    """Lấy hàm chiến lược của một phương pháp trên một thị trường.

    QM-04: chỉ trả về hàm khi thị trường đó ĐẠT (theo
    config.METHOD_MARKET_STATUS); nếu thị trường đó đã bị loại thì raise
    ValueError kèm lý do — lớp chặn để runner không vô tình chạy lại một
    phương pháp đã khai tử trên thị trường đó.
    QM-05: luôn raise (là giao dịch cặp, dùng src.pairs, trạng thái theo
    từng cặp trong config.METHOD_MARKET_STATUS).
    """
    if method == "QM-05":
        raise ValueError(
            "QM-05 là giao dịch cặp, dùng src.pairs (trạng thái theo từng "
            f"cặp: {config.METHOD_MARKET_STATUS.get('QM-05', {})}). "
            "Xem src/eliminated/README.md và REPORT v3 §2.")
    if method == "QM-04":
        status = config.METHOD_MARKET_STATUS.get("QM-04", {}).get(market)
        if status == "eliminated":
            raise ValueError(
                f"QM-04 đã bị loại trên {market}: "
                f"{config.ELIMINATED_METHODS['QM-04']} "
                f"(xem src/eliminated/README.md)")
        if status != "active":
            raise ValueError(
                f"QM-04 trên {market} chưa có kết luận giữ/loại "
                f"(trạng thái: {status}); chạy kiểm thử v3 trước.")
    if method not in STRATEGIES:
        raise ValueError(f"Không có phương pháp {method!r}. "
                         f"Phương pháp đơn tài sản: {sorted(STRATEGIES)}")
    return STRATEGIES[method]


def active_strategies() -> dict:
    """Dict {mã: hàm chiến lược} của các phương pháp đang chạy."""
    return dict(STRATEGIES)
