"""Mô hình hoá swap (phí qua đêm) và spread theo kịch bản — v3.

Nguồn số liệu: research-v3 §8.3 (tra cứu công khai 29/11/2026, nguồn thứ
cấp ibfxw/fxtremes/Exness). Swap/spread thay đổi hàng ngày theo broker —
KHÔNG có con số "thật chuẩn" nào; mọi kịch bản dưới đây đều là GIẢ ĐỊNH
được ghi rõ, dùng để đo độ nhạy chứ không thay thế phí 8/16 bp của TCU.

Kịch bản:
- "low": điều kiện tốt (tài khoản Raw / IC Markets).
- "mid": tài khoản Standard phổ biến.
- "high": spread giãn / ra tin / khung 04:00-06:00 VN.

Quy ước swap:
- Vàng/Dầu/Bạc/Brent: USD/lot/đêm (long/short). Dầu long DƯƠNG (+3,04)
  theo nguồn tra cứu — khác hẳn vàng.
- BTC/ETH: nguồn ghi -20%/năm (đơn vị % — CHƯA XÁC MINH % của cái gì);
  mô hình hoá GIẢ ĐỊNH là %/năm trên giá trị vị thế (notional), quy đổi
  theo ngày: notional * rate / 365. Ghi rõ giả định khi dùng.
- Swap x3: vàng/bạc/BTC/ETH vào thứ Tư (ngày 2); dầu/Brent vào thứ Sáu
  (ngày 4) — GIẢ ĐỊNH chưa xác minh (xem research-v3 §8.3.2).
"""

from . import config

# spread: USD trên 1 đơn vị giá (oz / thùng / coin), trung bình mỗi chiều.
# swap_usd: USD/lot/đêm (long, short). swap_pct_annual: %/năm trên notional.
SWAP_SCENARIOS = {
    "XAUUSD": {
        "low":  {"spread": 0.10, "swap_long_usd": -50.0, "swap_short_usd": 34.0},
        "mid":  {"spread": 0.25, "swap_long_usd": -58.0, "swap_short_usd": 50.0},
        "high": {"spread": 0.66, "swap_long_usd": -63.0, "swap_short_usd": 44.0},
    },
    "XAGUSD": {
        "low":  {"spread": 0.020, "swap_long_usd": -5.32, "swap_short_usd": 3.11},
        "mid":  {"spread": 0.030, "swap_long_usd": -5.32, "swap_short_usd": 3.11},
        "high": {"spread": 0.050, "swap_long_usd": -5.32, "swap_short_usd": 3.11},
    },
    "USOIL": {
        "low":  {"spread": 0.02, "swap_long_usd": 3.04, "swap_short_usd": -6.52},
        "mid":  {"spread": 0.03, "swap_long_usd": 0.0, "swap_short_usd": -7.0},
        "high": {"spread": 0.06, "swap_long_usd": -7.0, "swap_short_usd": -10.0},
    },
    # UKOIL: không có số tra cứu riêng — dùng số USOIL làm GIẢ ĐỊNH.
    "UKOIL": {
        "low":  {"spread": 0.02, "swap_long_usd": 3.04, "swap_short_usd": -6.52},
        "mid":  {"spread": 0.03, "swap_long_usd": 0.0, "swap_short_usd": -7.0},
        "high": {"spread": 0.06, "swap_long_usd": -7.0, "swap_short_usd": -10.0},
    },
    "BTCUSD": {
        "low":  {"spread": 5.0, "swap_long_pct": 0.0, "swap_short_pct": 0.0},
        "mid":  {"spread": 15.0, "swap_long_pct": -0.20, "swap_short_pct": 0.0},
        "high": {"spread": 37.0, "swap_long_pct": -0.40, "swap_short_pct": 0.0},
    },
    "ETHUSD": {
        "low":  {"spread": 2.96, "swap_long_pct": 0.0, "swap_short_pct": 0.0},
        "mid":  {"spread": 5.0, "swap_long_pct": -0.20, "swap_short_pct": 0.0},
        "high": {"spread": 10.0, "swap_long_pct": -0.40, "swap_short_pct": 0.0},
    },
}

# Ngày trong tuần áp dụng swap x3 (0=Thứ 2 .. 6=Chủ nhật, theo Python).
TRIPLE_SWAP_WEEKDAY = {
    "XAUUSD": 2, "XAGUSD": 2, "BTCUSD": 2, "ETHUSD": 2,
    "USOIL": 4, "UKOIL": 4,  # GIẢ ĐỊNH (năng lượng x3 thứ Sáu, chưa xác minh)
}

SCENARIOS = ["low", "mid", "high"]


def swap_per_night(market: str, scenario: str, direction: int,
                   lots: float, notional: float,
                   date) -> float:
    """Swap phải trả/cộng cho 1 đêm giữ vị thế (USD).

    Trả về số tiền CỘNG vào tiền mặt (âm = bị trừ phí). direction: +1 long,
    -1 short. lots: số lot; notional: giá trị vị thế (USD) — chỉ dùng cho
    BTC/ETH (swap theo %/năm). date: ngày giữ qua đêm (để nhân 3 đúng ngày).
    Chỉ tính long (hệ thống long-only); short có trong bảng để tham khảo.
    """
    spec = SWAP_SCENARIOS[market][scenario]
    mult = 3.0 if date.weekday() == TRIPLE_SWAP_WEEKDAY[market] else 1.0
    if "swap_long_usd" in spec:
        per_lot = spec["swap_long_usd"] if direction > 0 else spec["swap_short_usd"]
        return per_lot * lots * mult
    rate = spec["swap_long_pct"] if direction > 0 else spec["swap_short_pct"]
    return notional * rate / 365.0 * mult


def fee_bps_from_spread(market: str, scenario: str, price: float,
                        slippage_bps: float = config.SLIPPAGE_BPS) -> float:
    """Phí mỗi chiều (bp) suy ra từ spread kịch bản + trượt giá.

    fee = (spread/2)/giá * 10000 + trượt giá (bp). Dùng để chạy biến thể
    "phí theo spread thật" song song với phí 8/16 bp của TCU (không thay
    thế). Lưu ý: phí TCU 8 bp bao gồm spread + trượt + hoa hồng nên lớn
    hơn nhiều so với spread thật 0,18-0,55 USD/oz — xem research-v3 §8.3.1.
    """
    spread = SWAP_SCENARIOS[market][scenario]["spread"]
    return (spread / 2.0) / price * 10000.0 + slippage_bps
