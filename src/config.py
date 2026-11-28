"""Cấu hình chung cho hệ thống paper-trading XAUUSD theo phương pháp TCU.

Nguồn đặc tả: báo cáo nghiên cứu TCU (report.md) — QM-01..QM-06, khung
quản lý vốn và nguyên tắc backtest trung thực. Toàn bộ hệ thống chỉ chạy
paper-trading (mô phỏng), KHÔNG nối broker thật, KHÔNG dùng tiền thật.
"""

# ---------------------------------------------------------------- thị trường
# GC=F = hợp đồng tương lai vàng COMEX (proxy cho giá spot XAUUSD)
# SI=F = hợp đồng tương lai bạc COMEX (proxy cho XAGUSD, chỉ dùng cho QM-05)
# CL=F = dầu thô WTI futures (proxy USOIL); BZ=F = dầu Brent (proxy UKOIL)
# BTC-USD / ETH-USD = giá spot crypto qua Yahoo (đã là spot, không futures)
# Contract size USOIL = 100 thùng/lot theo ví dụ TCU (100/(1,80x100)=0,55
# lot); CHƯA xác minh bằng MT5 (nhầm 100 vs 1.000 sai gấp 10 lần) — xem
# REPORT v3. UKOIL = 100 là GIẢ ĐỊNH (chưa xác minh). BTC/ETH = 1 coin/lot
# theo quy ước Lab TCU (chưa xác minh trên MT5).
MARKETS = {
    "XAUUSD": {"ticker": "GC=F", "contract_size": 100.0, "min_lot": 0.01,
               "days_per_year": 252,
               "description": "Vàng — proxy GC=F (COMEX gold futures, USD/oz)"},
    "XAGUSD": {"ticker": "SI=F", "contract_size": 5000.0, "min_lot": 0.01,
               "days_per_year": 252,
               "description": "Bạc — proxy SI=F (COMEX silver futures, USD/oz)"},
    "USOIL": {"ticker": "CL=F", "contract_size": 100.0, "min_lot": 0.01,
              "days_per_year": 252,
              "description": "Dầu WTI — proxy CL=F (USD/thùng); contract_size 100 "
                             "theo ví dụ TCU, CHƯA xác minh bằng MT5"},
    "UKOIL": {"ticker": "BZ=F", "contract_size": 100.0, "min_lot": 0.01,
              "days_per_year": 252,
              "description": "Dầu Brent — proxy BZ=F (USD/thùng); contract_size 100 "
                             "là GIẢ ĐỊNH, chưa xác minh"},
    "BTCUSD": {"ticker": "BTC-USD", "contract_size": 1.0, "min_lot": 0.01,
               "days_per_year": 365,
               "description": "Bitcoin — BTC-USD spot Yahoo (USD/BTC); 1 BTC/lot "
                             "theo quy ước Lab TCU; vol năm hoá dùng 365 ngày"},
    "ETHUSD": {"ticker": "ETH-USD", "contract_size": 1.0, "min_lot": 0.01,
               "days_per_year": 365,
               "description": "Ethereum — ETH-USD spot Yahoo (USD/ETH); 1 ETH/lot "
                             "là GIẢ ĐỊNH, chưa xác minh"},
}

# Các cặp QM-05 (Y = mã đầu, X = mã thứ hai; xem research-v3 §2.5)
PAIRS = {
    "XAU-XAG": ("XAUUSD", "XAGUSD"),
    "USOIL-UKOIL": ("USOIL", "UKOIL"),
    "BTC-ETH": ("BTCUSD", "ETHUSD"),
}

# Rổ 3 tài sản cho QM-02 / QM-06 bản gốc
BASKET_MARKETS = ["XAUUSD", "USOIL", "BTCUSD"]

DATA_START = "2021-01-01"

# ------------------------------------------------------------- tài khoản demo
INITIAL_EQUITY = 10_000.0  # USD, tài khoản demo theo ví dụ của TCU
RISK_PCT = 0.01            # rủi ro mặc định 1% vốn / lệnh
RISK_PCT_LOW = 0.005       # mức 0,5% (QM-04 bắt buộc tối đa 0,5%)
MAX_EXPOSURE_PCT = 1.00    # tổng phơi nhiễm gộp tối đa 100% vốn
KILL_SWITCH_DAILY = -0.02  # phanh: lỗ -2% trong ngày -> dừng giao dịch
DRAWDOWN_HALVE = -0.10     # QM-02/QM-06: drawdown -10% -> giảm 50% quy mô
# Tổng rủi ro QM-05 khi chạy nhiều cặp cùng lúc (quyết định của dự án v3,
# research-v3 §9.4-2; trang gốc không ghi): tối đa 1% vốn cho toàn bộ QM-05.
PAIRS_TOTAL_RISK_PCT = 0.01

# ------------------------------------------------- phương pháp đang chạy
# Sau đợt kiểm thử v2 (11/2026): chỉ giữ 4 phương pháp đạt / chưa bị khai
# tử. QM-04 và QM-05 đã bị loại — xem src/eliminated/README.md để biết
# lý do và số liệu. Code của chúng vẫn còn trong src/eliminated/.
ACTIVE_METHODS = ["QM-01", "QM-02", "QM-03", "QM-06"]
ELIMINATED_METHODS = {
    "QM-04": "Lợi nhuận kỳ vọng ròng âm ở phí 15 bp (-0,03%, -1,5 USD/lệnh); "
             "chỉ 2 lệnh/6 năm.",
    "QM-05": "ADF p-value ngoài mẫu 0,101-0,647 (đều > 0,10); half-life "
             "317,5 ngày (> 60); beta nhảy 0,196 -> 0,981.",
}

# ------------------------------------------- các mức vốn dùng để kiểm thử
# Nguyễn dặn "cần thì đáp ứng để test kĩ hơn": mô phỏng dùng cả vốn lớn
# để đo ngưỡng vốn tối thiểu và hiệu quả khi đủ vốn. Vốn 10.000 USD là
# mức demo gốc của TCU; PAPER_EQUITY là vốn dùng cho paper-trading.
CAPITAL_LEVELS = [10_000, 25_000, 60_000, 100_000]
PAPER_EQUITY = 100_000.0  # USD — đủ lớn để vào được lệnh vàng ở giá 2026

# --------------------------- trạng thái giữ/loại theo thị trường/cặp (v3)
# v2 loại QM-04/QM-05 CHỈ trên vàng. v3 đối chiếu lại theo từng thị trường
# (QM-04) / từng cặp (QM-05) bằng số liệu; giá trị điền sau khi chạy kiểm
# thử v3 (xem REPORT v3 §2): "active" = đạt, giữ trong hệ thống chạy chính;
# "eliminated" = bị loại trên thị trường/cặp đó theo điều kiện khai tử TCU.
METHOD_MARKET_STATUS = {
    # Điền sau kiểm thử v3 ngày 29/11/2026 (xem REPORT v3 §2 và
    # reports/qm04_fee_sensitivity.json — chạy lại ngày 29/11/2026, phí
    # mỗi chiều + trượt giá 2 bp/chiều; số cũ trong ghi chú trước đây
    # (-49,82 / +11,81 / -6,55 USD/lệnh) KHÔNG khớp lần chạy này nên đã
    # sửa lại theo số đã kiểm chứng):
    # QM-04 vàng: loại (kỳ vọng ròng âm ở MỌI mức phí 5/10/15/20 bp:
    #   -27,79 / -43,12 / -54,28 / -65,43 USD/lệnh @100k; -1,56 USD/lệnh
    #   @10k ở phí 15 bp). QM-04 dầu: ĐẠT (+10,72 USD/lệnh @15 bp, 100k;
    #   dương ở mọi mức phí nhưng rất nhỏ: +8,00..+16,17 USD/lệnh, tổng
    #   +0,21..+0,42%/6 năm; WF các năm trái dấu). QM-04 BTC: loại
    #   (-7,34 USD/lệnh @15 bp, 100k; âm ở mọi mức phí).
    # QM-05 Vàng/Bạc: loại (ADF p ngoài mẫu 0,152-0,752; pooled 0,668;
    #   half-life 317,5 ngày). QM-05 WTI/Brent: ĐẠT CÓ ĐIỀU KIỆN (half-life
    #   9,5 ngày, beta ổn định 1,01-1,06, ADF ngoài mẫu đạt 3/4 năm nhưng
    #   2023 p=0,282 và ADF gộp 2023-2026 p=0,153 > 0,10 — xem REPORT §2).
    # QM-05 BTC/ETH: loại (half-life 69,5 ngày > 60; ADF ngoài mẫu 3/4 năm
    #   > 0,10; backtest -12,73%).
    "QM-04": {"XAUUSD": "eliminated", "USOIL": "active", "BTCUSD": "eliminated"},
    "QM-05": {"XAU-XAG": "eliminated", "USOIL-UKOIL": "active",
              "BTC-ETH": "eliminated"},
}

# ------------------------------------------------------------------- phí
# Theo TCU: phí 8 bp/chiều (1x), chạy lại 16 bp (2x) + swap. QM-03: 10-20 bp.
FEE_BPS_1X = 8.0
FEE_BPS_2X = 16.0
FEE_BPS_QM03_1X = 10.0
FEE_BPS_QM03_2X = 20.0
SLIPPAGE_BPS = 2.0  # trượt giá mỗi chiều (giả định, ghi rõ trong REPORT)

# ------------------------------------------------------------- QM-01 / QM-06
EMA_FAST = 20
EMA_SLOW = 100
TARGET_VOL_ANNUAL = 0.12   # vol mục tiêu 12%/năm (QM-01)
VOL_WINDOW = 30            # cửa sổ đo biến động thực tế (phiên)
ATR_PERIOD = 14
SL_ATR_MULT_QM01 = 2.5     # SL = 2,5 x ATR(14)

# ------------------------------------------------------------------- QM-02
TSMOM_LOOKBACK = 126       # momentum 126 phiên (~6 tháng)

# ------------------------------------------------------------------- QM-03
DONCHIAN_HIGH = 55
DONCHIAN_LOW = 20
SL_ATR_MULT_QM03 = 2.0

# ------------------------------------------------------------------- QM-04
RSI_PERIOD = 2
RSI_BUY_MAX = 10.0
RSI_EXIT_MIN = 70.0
SMA_FILTER = 100
MAX_HOLD_DAYS_QM04 = 5     # time stop: tối đa 5 phiên
SL_ATR_MULT_QM04 = 2.0

# ------------------------------------------------------------------- QM-05
PAIRS_BETA_TRAIN_FRAC = 0.60  # beta ước lượng trên 60% dữ liệu đầu
PAIRS_Z_WINDOW = 60
PAIRS_Z_ENTRY = 2.0
PAIRS_Z_EXIT = 0.5
PAIRS_Z_STOP = 4.0
PAIRS_RISK_PCT = 0.0075       # rủi ro cặp 0,5-1% -> lấy giữa 0,75%

# ------------------------------------------------------------------- QM-06
ML_FEATURES = ["ret_5", "ret_20", "ret_60", "vol_20", "dist_sma50"]
ML_PROB_THRESHOLD = 0.55
ML_FORWARD_DAYS = 5            # nhãn: lợi suất 5 phiên tới > 0 ?
