# Bot AI Trading vàng XAUUSD — 4 phương pháp định lượng (paper-trading)

[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/)
[![Tests 47/47](https://img.shields.io/badge/tests-47%2F47%20passing-brightgreen.svg)](#kiểm-thử)
[![Paper-trading only](https://img.shields.io/badge/trading-paper--trading%20only-orange.svg)](#phạm-vi)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Data: Yahoo Finance](https://img.shields.io/badge/data-GC%2FF%20via%20yfinance-lightgrey.svg)](#dữ-liệu)

Hệ thống backtest + paper-trading cho vàng (XAUUSD) theo phương pháp
**"AI Trading Workflow"** của TradeCoinUnderground (giáo trình 43 bài,
6 phương pháp định lượng QM-01..QM-06). Mọi quy tắc — tín hiệu, phí,
quản lý vốn, điều kiện khai tử — đều lấy từ khung phương pháp gốc, và
mọi con số trong tài liệu này đều là **kết quả chạy thật**, không phải
kỳ vọng.

> ⚠️ **CHỈ PAPER-TRADING.** Hệ thống mô phỏng trên dữ liệu lịch sử,
> **KHÔNG** nối broker thật, **KHÔNG** gửi lệnh thật, **KHÔNG** dùng
> tiền thật. Không có API key, tài khoản hay mật khẩu nào được hard-code.
> Đây **không phải lời khuyên đầu tư**; kết quả quá khứ không đảm bảo
> tương lai. Đọc [Giới hạn đã biết](#giới-hạn-đã-biết) trước khi dùng.

## Mục lục

- [Kết quả chính (bản v2)](#kết-quả-chính-bản-v2)
- [Bot này là gì — và không phải là gì](#bot-này-là-gì--và-không-phải-là-gì)
- [Cài đặt](#cài-đặt)
- [Chạy nhanh](#chạy-nhanh)
- [Các phương pháp](#các-phương-pháp)
- [Quản lý vốn và phanh rủi ro](#quản-lý-vốn-và-phanh-rủi-ro)
- [Nguyên tắc backtest trung thực](#nguyên-tắc-backtest-trung-thực)
- [Dữ liệu](#dữ-liệu)
- [Cấu trúc dự án](#cấu-trúc-dự-án)
- [Kiểm thử](#kiểm-thử)
- [Cấu hình](#cấu-hình)
- [Giới hạn đã biết](#giới-hạn-đã-biết)
- [Lộ trình](#lộ-trình)
- [Đóng góp](#đóng-góp)
- [Giấy phép](#giấy-phép)
- [Miễn trừ trách nhiệm](#miễn-trừ-trách-nhiệm)
- [Tham khảo](#tham-khảo)

## Kết quả chính (bản v2)

Backtest toàn kỳ **04/01/2021 → 27/11/2026** trên dữ liệu vàng thật
(GC=F), vốn **100.000 USD**, phí 1x. Chi tiết đầy đủ trong [REPORT.md](REPORT.md).

| Phương pháp | Lệnh | Return | CAGR | Sharpe | MaxDD | Win rate | Kết luận |
|---|---:|---:|---:|---:|---:|---:|---|
| **QM-06** Risk Parity + ML | 8 | **+29,06%** | — | **1,07** | −4,37% | 50,0% | Tốt nhất ở vốn đủ |
| **QM-01** EMA 20/100 + Vol | 15 | +20,86% | — | 0,83 | −4,99% | 26,7% | Ổn định nhất qua các mức vốn |
| **QM-02** TSMOM (1 tài sản) | 21 | +15,52% | — | 0,61 | −8,24% | 19,0% | **Yếu nhất khi đủ vốn** |
| **QM-03** Donchian 55/20 | 18 | +11,13% | — | 0,52 | −3,87% | 44,4% | Bền vững nhất (Monte Carlo) |
| Mua-và-giữ (benchmark) | 1 | +90,73% | +11,57% | 0,66 | −33,90% | — | — |
| ~~QM-04 RSI(2)~~ | 2 | −0,03% | — | 0,06 | −0,35% | 50,0% | **ĐÃ LOẠI** |
| ~~QM-05 Pairs Vàng/Bạc~~ | 16 | +1,56% | — | 0,20 | −2,04% | 75,0% | **ĐÃ LOẠI** |

Đọc bảng này đúng cách:

- **Không phương pháp nào vượt mua-và-giữ về lợi nhuận tuyệt đối.**
  Điểm mạnh duy nhất của chúng là drawdown nông hơn rất nhiều
  (−3,9% đến −8,2% so với −33,90%).
- **QM-02 là bài học lớn nhất của bản v2.** Ở bản v1 (vốn 10.000 USD)
  nó "tốt nhất" với Sharpe 1,05 — nhưng hoá ra ràng buộc lot tối thiểu
  đã vô tình lọc bỏ 14/21 lệnh. Khi đủ vốn, Sharpe của nó chỉ còn 0,61,
  thấp nhất nhóm. Kết quả v1 là ảo giác của giới hạn vốn.
- **Cả 4 phương pháp đều lỗ trong năm out-of-sample 2026**
  (0 lệnh thắng trong 14 lệnh, −0,83% đến −1,22%), dù in-sample
  2021–2025 đều dương. Đây là bằng chứng mạnh nhất rằng kết quả
  backtest không đảm bảo tương lai.
- **Ngưỡng vốn tối thiểu năm 2026 là ~43.000–105.000 USD.**
  Vốn 10.000 USD chỉ đủ giao dịch vàng tới 2024. Mức 100.000 USD là
  mức "đủ" thực tế cho vàng ở giá 2026.
- **Stress test đợt vàng giảm −18,76% cuối 2026:** cả 4 phương pháp
  đứng ngoài hoàn toàn, 0% drawdown (mua-và-giữ −15,0%).
- **Paper-trading 30 ngày gần nhất (28/10–27/11/2026), vốn 100.000 USD:
  0 lệnh** — không phải do thiếu vốn mà do tín hiệu xu hướng tắt
  trong đợt điều chỉnh.

## Bot này là gì — và không phải là gì

**Là:**

- Một engine backtest trung thực cho 4 phương pháp định lượng trên vàng,
  kèm walk-forward, out-of-sample, phân tích độ nhạy, Monte Carlo và
  stress test — tất cả đều chạy được bằng một lệnh.
- Một bộ mô phỏng paper-trading ghi nhật ký lệnh ra JSON.
- Một bộ kiểm thử (47 unit test) khóa chặt các tính chất quan trọng:
  không look-ahead, tính lot đúng, kill switch hoạt động.

**Không phải:**

- Không phải bot giao dịch tự động nối sàn. Không có code nào gửi lệnh,
  không có kết nối broker/MT5, không có cơ chế chạy live.
- Không phải hệ thống "AI" tự ra quyết định. "AI" ở đây là phương pháp
  gốc dùng AI agent để *xây dựng* hệ thống; bản thân các chiến lược là
  quy tắc định lượng xác định (trừ QM-06 có thêm bộ lọc ML
  Logistic Regression). Không có mô hình nào tự học hay tự giao dịch.
- Không phải lời khuyên đầu tư, không cam kết lợi nhuận.

## Cài đặt

**Yêu cầu:** Python 3.12 trở lên. Không cần tài khoản, API key hay
đăng ký dịch vụ nào — dữ liệu lấy từ Yahoo Finance (miễn phí).

```bash
git clone <url-repo-này>
cd ai-trading-bot
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Chỉ dùng thư viện miễn phí, phổ biến:

| Thư viện | Dùng cho |
|---|---|
| pandas, numpy | xử lý dữ liệu, tính toán |
| yfinance | tải dữ liệu GC=F / SI=F (miễn phí, không cần key) |
| scikit-learn | bộ lọc ML của QM-06 (Logistic Regression) |
| statsmodels | kiểm định ADF cho QM-05 (đã loại) |
| pytest | kiểm thử |

## Chạy nhanh

```bash
.venv/bin/python -m pytest tests/ -q          # 1. unit test (47 test)
.venv/bin/python -m scripts.download_data     # 2. tải GC=F -> data/ (bạc chỉ khi cần)
.venv/bin/python -m scripts.run_backtest      # 3. backtest + walk-forward (4 phương pháp)
.venv/bin/python -m scripts.run_analysis      # 4. phân tích toàn diện: quét vốn, ngưỡng vốn, WF, OOS, độ nhạy, Monte Carlo, stress test
.venv/bin/python -m scripts.run_paper         # 5. paper-trading 30 ngày (vốn 100.000 USD)
.venv/bin/python -m scripts.verify_trade      # 6. kiểm chứng tay 1 lệnh QM-01
```

Kết quả lưu vào `reports/`:

| File | Nội dung |
|---|---|
| `backtest_results.json` | 60 dòng: toàn kỳ + walk-forward + độ nhạy phí (4 phương pháp) |
| `analysis_results.json` | quét vốn, ngưỡng vốn tối thiểu, WF, OOS, độ nhạy phí/trượt giá/tham số, Monte Carlo, stress test |
| `paper_QM-*.json` | nhật ký lệnh + báo cáo ngày của paper-trading |
| `paper_summary.json` | tóm tắt paper-trading |

## Các phương pháp

Tất cả tham số đều lấy từ đặc tả gốc của TradeCoinUnderground, **không
tối ưu trên dữ liệu**. Tín hiệu tính trên nến đã đóng, lệnh khớp ở giá
mở cửa phiên sau.

| Mã | Phương pháp | Tín hiệu vào | Thoát / SL | Rủi ro/lệnh | Trạng thái |
|---|---|---|---|---|---|
| QM-01 | EMA 20/100 + Vol Targeting | EMA20 > EMA100 thì giữ | EMA20 cắt xuống, hoặc SL 2,5×ATR(14) | 1% | Đang chạy — ổn định nhất |
| QM-02 | TSMOM Inverse-Vol (bản 1 tài sản) | Cuối tháng: momentum 126 phiên > 0 thì giữ, ≤ 0 giữ tiền mặt | Momentum ≤ 0; giảm 50% quy mô khi drawdown −10% | 1% | Đang chạy — **yếu nhất ở vốn đủ** |
| QM-03 | Donchian 55/20 | Close > max Close 55 phiên trước | Close < min Close 20 phiên trước, hoặc SL 2×ATR(14) | 1% | Đang chạy — bền vững nhất (Monte Carlo) |
| QM-06 | Risk Parity + ML Meta-Labelling | Tín hiệu QM-01 **VÀ** P(lãi) của mô hình ML > 0,55 | Như QM-01; giảm 50% khi drawdown −10% | 1% | Đang chạy — tốt nhất ở vốn đủ |
| ~~QM-04~~ | RSI(2) lọc SMA100 | Close > SMA100 và RSI(2) < 10 | RSI(2) > 70, gãy SMA100, hoặc tối đa 5 phiên | 0,5% | **ĐÃ LOẠI** |
| ~~QM-05~~ | Pairs Vàng/Bạc | \|z\| > 2 (z-score spread, cửa sổ 60) | \|z\| < 0,5; cắt khi \|z\| > 4 hoặc quá 4×half-life | 0,75%/cặp | **ĐÃ LOẠI** |

### Vì sao QM-04 và QM-05 bị loại

Loại theo đúng **điều kiện khai tử** của phương pháp gốc, không phải
theo cảm tính:

- **QM-04:** lợi nhuận kỳ vọng ròng **âm** ở phí 15 bp (−0,03% toàn kỳ,
  −1,5 USD/lệnh); chỉ 2 lệnh trong 6 năm (60 phiên đủ điều kiện nhưng
  chỉ 4 phiên đủ lot tối thiểu).
- **QM-05:** vàng/bạc **không đồng tích hợp** trên dữ liệu 2021–2026 —
  ADF p-value ngoài mẫu 0,101–0,647 (đều > 0,10), half-life 317,5 ngày
  (> 60 ngày cho phép), hệ số beta nhảy 0,196 → 0,981 qua các cửa sổ.

Code của cả hai vẫn còn trong `src/eliminated/` kèm `README.md` ghi rõ
lý do, để đối chiếu sau này. `config.ACTIVE_METHODS` chỉ chứa 4 phương
pháp còn lại; `get_strategy()` từ chối QM-04/QM-05 kèm lý do (có unit
test khóa hành vi này).

### Lưu ý về bản thích ứng (phạm vi dự án này chỉ có vàng)

- **QM-02 gốc là rổ 3 tài sản** (Vàng/Dầu/BTC, tỉ trọng ∝ 1/σ). Chỉ có
  vàng nên thành momentum 1 tài sản: giữ vàng hoặc tiền mặt.
- **QM-05 gốc có 3 cặp** (Vàng/Bạc, WTI/Brent, BTC/ETH). Dự án này chỉ
  làm cặp Vàng/Bạc; hai cặp kia ngoài phạm vi.
- **QM-06 gốc là Risk Parity 3 tài sản.** Với 1 tài sản, lớp Risk Parity
  suy biến thành Vol Targeting (chia lot theo biến động); lớp ML giữ
  nguyên (Logistic Regression, 5 đặc trưng, expanding window, ngưỡng
  P(lãi) > 0,55).

## Quản lý vốn và phanh rủi ro

- **Định cỡ vị thế theo rủi ro:** mỗi lệnh rủi ro tối đa 1% vốn (QM-04
  cũ: 0,5%). Lot tính từ khoảng cách tới stop-loss, **làm tròn xuống**
  0,01 lot; lot thô < 0,01 thì **bỏ lệnh** — đây là quy tắc gây ra
  phát hiện về ngưỡng vốn ở mục trên.
- **Kill switch:** lỗ −2% trong ngày thì đóng vị thế và cấm mở lệnh mới
  1 phiên. Đã kích hoạt 1 lần trong toàn kỳ (QM-01, 21/10/2025, −2,09%)
  — hành vi đúng luật, đã có unit test.
- **Giảm một nửa quy mô** khi drawdown −10% (QM-02, QM-06).
- **Phơi nhiễm gộp tối đa 100% vốn.**

### Ngưỡng vốn tối thiểu (đã kiểm chứng, sai lệch < 1%)

Công thức giải tích đã tính đúng hiệu ứng làm tròn lot **hai lần**
(theo rủi ro rồi sau hệ số vol) — phát hiện mới của bản v2.

| Phương pháp | 2021 (min / median) | 2023 (min / median) | 2025 (min / median) | 2026 (min / median) |
|---|---:|---:|---:|---:|
| QM-01 | 5.781 / 11.900 | 4.000 / 13.147 | 17.344 / 28.454 | **42.969 / 105.356** |
| QM-02 | 10.859 / 11.781 | 3.875 / 12.467 | 17.344 / 28.454 | **42.969 / 100.280** |
| QM-03 | 4.625 / 9.734 | 4.438 / 10.416 | 14.063 / 20.008 | **35.391 / 41.122** |
| QM-06 | — (0 tín hiệu) | 4.375 / 12.160 | 17.578 / 28.788 | **42.969 / 87.741** |

Đơn vị: USD. "Min" là lệnh dễ vào nhất trong năm, "median" là tín hiệu
điển hình. **Vốn 10.000 USD chỉ đủ tới 2024; năm 2026 cần ~43.000 USD
(lệnh dễ nhất) đến ~105.000 USD (tín hiệu điển hình).**

## Nguyên tắc backtest trung thực

Theo đúng khung của phương pháp gốc — đây là phần quan trọng nhất của
dự án, vì backtest "đẹp" nhưng sai luật thì vô giá trị:

- **Không look-ahead:** tín hiệu tính trên nến đã đóng, lệnh khớp ở
  **giá mở cửa phiên sau** (shift(1)). Có unit test chứng minh tín hiệu
  trên dữ liệu cắt ngắn trùng toàn bộ với dữ liệu đầy đủ.
- **Phí thật, hai mức:** phí 1x (8 bp/chiều; QM-03: 10 bp) và bắt buộc
  phí 2x (16 bp; QM-03: 20 bp), cộng trượt giá 2 bp mỗi chiều. Phí 2x
  chỉ làm giảm return 0,2–1,3 điểm %.
- **Walk-forward theo từng năm** (2021–2026); tham số lấy từ đặc tả,
  không tối ưu trên dữ liệu.
- **Out-of-sample thật:** năm 2026 được giữ lại hoàn toàn, không dùng
  để chỉnh bất cứ thứ gì — và cả 4 phương pháp đều lỗ trong năm này.
- **Vị thế mở cuối cửa sổ** được chốt ở giá đóng cửa cuối kỳ để số
  lệnh/win rate khớp với return (đã sửa 1 lỗi engine ở bản v1 về điểm
  này).
- **Độ nhạy được đo riêng:** trượt giá 0/5/10 USD/oz, tham số hẹp quanh
  giá trị gốc, Monte Carlo 1.000 lần bootstrap trên các lệnh thật.

### Độ nhạy trượt giá (toàn kỳ @ 100.000 USD)

| Phương pháp | Trượt 0 USD/oz | Trượt 5 USD/oz | Trượt 10 USD/oz |
|---|---:|---:|---:|
| QM-01 | +21,0% | — | +15,3% |
| QM-02 | +15,7% | — | **−5,1%** (Sharpe −0,32) |
| QM-03 | +11,3% | — | +6,9% |
| QM-06 | +29,1% | — | +25,3% |

QM-02 mong manh nhất trước spread giãn; QM-06 bền nhất.

### Monte Carlo (1.000 lần bootstrap, lệnh toàn kỳ @ 100.000 USD)

| Phương pháp | Return p5 / p50 / p95 | P(return < 0) | P(MaxDD < −10%) |
|---|---:|---:|---:|
| QM-01 | −7,8% / +19,9% / +72,7% | 34,0% | 0,5% |
| QM-02 | −12,7% / +15,0% / +66,0% | 35,6% | **26,2%** |
| QM-03 | **+0,2% / +10,6% / +23,3%** | **4,6%** | 0,0% |
| QM-06 | −3,5% / +28,6% / +89,1% | 27,2% | 0,0% |

QM-03 bền vững nhất (p5 vẫn dương); QM-06 có khoảng tin cậy rộng nhất
vì chỉ 8 lệnh.

## Dữ liệu

| Thị trường | Nguồn thực tế | Ghi chú |
|---|---|---|
| XAUUSD (vàng) | **GC=F** qua yfinance (COMEX gold futures, USD/oz) | PROXY cho giá spot. Hợp đồng tương lai liên tục, có khoảng nhảy rollover. **1.486 nến, 04/01/2021 → 27/11/2026**, không thiếu giá trị |
| XAGUSD (bạc, chỉ QM-05 đã loại) | **SI=F** qua yfinance (COMEX silver futures, USD/oz) | PROXY cho giá spot. 1.485 nến cùng kỳ. Có tick lỗi (High < Close ngày 24/11/2026) đã được làm sạch |

- Contract size dùng để tính lot: vàng **100 oz/lot**, bạc 5.000 oz/lot,
  lot tối thiểu 0,01 (bước làm tròn: vàng 1 oz, bạc 50 oz).
- File cache nằm trong `data/` (`XAUUSD.csv`, `XAGUSD.csv`) để chạy lại
  không cần mạng; chạy `scripts/download_data` để tải mới.
- **Swap chưa được mô hình hoá** (phí qua đêm, swap ×3 thứ Tư, spread
  giãn 04:00–06:00 giờ VN). Backtest dùng phí cố định là xấp xỉ.

## Cấu trúc dự án

```
ai-trading-bot/
├── README.md                 # file này
├── REPORT.md                 # báo cáo kiểm thử đầy đủ (số thật, bản v2)
├── LICENSE                   # MIT
├── requirements.txt
├── conftest.py
├── data/                     # XAUUSD.csv, XAGUSD.csv (cache yfinance)
├── src/
│   ├── config.py             # tham số thị trường, phí, rủi ro; ACTIVE_METHODS
│   ├── data_loader.py        # tải + làm sạch OHLCV từ yfinance
│   ├── indicators.py         # EMA, ATR/RSI Wilder, SMA, Donchian, vol
│   ├── risk_manager.py       # tính lot theo rủi ro, KillSwitch -2%/ngày
│   ├── strategies.py         # QM-01, QM-02, QM-03, QM-06 (tham số hoá)
│   ├── ml_filter.py          # QM-06 ML meta-labelling (Logistic Regression)
│   ├── backtest.py           # engine backtest + benchmark (có trượt giá)
│   ├── analysis.py           # vốn tối thiểu, Monte Carlo, stress test
│   ├── paper_trader.py       # ghi nhật ký paper-trading ra JSON
│   └── eliminated/           # code QM-04/QM-05 đã loại + README lý do loại
├── scripts/
│   ├── download_data.py      # tải dữ liệu (mặc định chỉ vàng)
│   ├── run_backtest.py       # backtest + walk-forward (4 phương pháp)
│   ├── run_analysis.py       # phân tích toàn diện (quét vốn, WF, OOS, độ nhạy, Monte Carlo, stress test)
│   ├── run_paper.py          # paper-trading 30 ngày (vốn 100.000 USD)
│   └── verify_trade.py       # kiểm chứng tay 1 giao dịch QM-01
├── tests/                    # 47 unit test (pytest)
└── reports/
    ├── backtest_results.json
    ├── analysis_results.json
    └── paper_*.json
```

## Kiểm thử

```bash
.venv/bin/python -m pytest tests/ -q
# 47 passed
```

47 unit test bao phủ:

- **Indicator:** EMA/ATR/RSI/Donchian đối chiếu công thức tính tay.
- **Tính lot:** đúng ví dụ số học gốc (vàng 0,06 lot; lot < 0,01 bị từ
  chối); ngưỡng vốn tối thiểu khớp backtest (sai lệch < 1%).
- **Không look-ahead:** tín hiệu trên dữ liệu cắt ngắn trùng toàn bộ
  với dữ liệu đầy đủ.
- **Engine:** vào lệnh đúng giá mở cửa phiên sau; stop-loss khớp đúng
  giá SL; kill switch −2% hoạt động.
- **Loại trừ:** `get_strategy()` từ chối QM-04/QM-05 kèm lý do.
- **ML:** mô hình trên random-walk cho accuracy ~50% (không rò rỉ
  thông tin).
- **Monte Carlo / trượt giá / tham số:** các hàm phân tích chạy đúng
  trên dữ liệu giả lập.

Ngoài unit test, còn có **kiểm chứng tay độc lập 1 giao dịch QM-01**
(24/05/2021 → 16/06/2021, chạm SL): EMA20, EMA100, ATR14, tín hiệu,
lot 0,01, P/L gộp −61,87 USD, phí 3,71 USD, P/L ròng −65,58 USD — tất
cả khớp 100% với tính tay. Chạy lại bằng:

```bash
.venv/bin/python -m scripts.verify_trade
```

## Cấu hình

Mọi tham số nằm trong `src/config.py` — sửa một chỗ, toàn bộ hệ thống
dùng chung:

| Nhóm | Tham số chính | Giá trị mặc định |
|---|---|---|
| Tài khoản demo | `INITIAL_EQUITY` | 10.000 USD |
| Rủi ro | `RISK_PCT` | 1%/lệnh |
| Kill switch | `KILL_SWITCH_DAILY` | −2%/ngày |
| Giảm quy mô | `DRAWDOWN_HALVE` | −10% → giảm 50% |
| Phí | `FEE_BPS_1X` / `FEE_BPS_2X` | 8 / 16 bp (QM-03: 10 / 20 bp) |
| Trượt giá | `SLIPPAGE_BPS` | 2 bp/chiều |
| Vốn kiểm thử | `CAPITAL_LEVELS` | 10.000 / 25.000 / 60.000 / 100.000 USD |
| Paper-trading | `PAPER_EQUITY` | 100.000 USD |
| Phương pháp chạy | `ACTIVE_METHODS` | `["QM-01", "QM-02", "QM-03", "QM-06"]` |

Muốn thử mức vốn khác: sửa `PAPER_EQUITY` (paper-trading) hoặc
`CAPITAL_LEVELS` (quét vốn trong `run_analysis`), rồi chạy lại các
script ở mục [Chạy nhanh](#chạy-nhanh).

## Giới hạn đã biết

Đọc kỹ trước khi tin bất cứ con số nào trong repo này:

1. **Dữ liệu là proxy futures (GC=F), không phải giá spot XAUUSD**
   trên MT5; có khoảng nhảy khi rollover hợp đồng.
2. **Swap chưa mô hình hoá** — phí qua đêm và swap ×3 thứ Tư chưa tính.
3. **QM-02 và QM-06 là bản thích ứng 1 tài sản**, không tương đương bản
   3 tài sản (Vàng/Dầu/BTC) gốc.
4. **Mẫu lệnh quá nhỏ** (5–21 lệnh/phương pháp/6 năm) — mọi chỉ số chỉ
   mang tính tham khảo. Khoảng tin cậy Monte Carlo rất rộng.
5. **Out-of-sample 2026 âm toàn bộ.** Không phương pháp nào đủ bằng
   chứng để giao dịch tiền thật, kể cả ở dạng demo nâng cao.
6. **QM-06 chỉ có 8 lệnh** — kết quả "tốt nhất" của nó dựa trên mẫu rất
   nhỏ; bộ lọc ML chưa được chứng minh hiệu quả thật.
7. Các phương pháp trùng lệnh ở 2024–2026 (cùng 1 lệnh +10,0% năm 2025)
   — đa dạng hoá giữa QM-01/QM-02/QM-06 gần như không có.

## Lộ trình

- [ ] Thử QM-02/QM-06 bản 3 tài sản (thêm dữ liệu dầu USOIL và BTC)
  để so sánh với bản 1 tài sản hiện tại.
- [ ] Thêm dữ liệu 2026 để có mẫu out-of-sample lớn hơn.
- [ ] Mô hình hoá swap và spread theo giờ (đặc biệt 04:00–06:00 VN).
- [ ] Lấy dữ liệu spot XAUUSD từ MT5 Demo thay cho proxy GC=F.
- [ ] Dashboard theo dõi paper-trading hàng ngày.
- [ ] Kiểm thử QM-03 (bền vững nhất) với vốn nhỏ hơn nhờ lot 0,01
  trên tài khoản cent/micro — chỉ khi có dữ liệu phí thật.

## Đóng góp

Repo này là dự án nghiên cứu cá nhân, nhưng mọi góp ý đều được chào
đón:

1. Fork repo, tạo branch mới (`git checkout -b feature/ten-tinh-nang`).
2. Viết test cho thay đổi của bạn; chạy `pytest tests/ -q` phải pass
   hết trước khi gửi.
3. Không thay đổi tham số chiến lược trong `src/config.py` nếu không
   kèm lý do và kết quả backtest trước/sau.
4. Mở Pull Request với mô tả rõ: thay đổi gì, vì sao, số liệu kiểm
   chứng nào.

## Giấy phép

MIT — xem [LICENSE](LICENSE). Bạn được tự do dùng, sửa và chia sẻ,
kèm theo tuyên bố bản quyền và miễn trừ trách nhiệm trong giấy phép.

## Miễn trừ trách nhiệm

Dự án này phục vụ mục đích **học tập và nghiên cứu**. Nó không phải
lời khuyên đầu tư, không phải lời mời chào giao dịch, và không cam kết
bất kỳ lợi nhuận nào. Giao dịch vàng/CFD có rủi ro mất toàn bộ vốn.
Tác giả không chịu trách nhiệm với bất kỳ thua lỗ nào phát sinh từ việc
sử dụng code trong repo này. Mọi quyết định giao dịch là của bạn.

## Tham khảo

- Phương pháp gốc: TradeCoinUnderground — AI Trading Workflow,
  <https://tradecoinunderground.com/trade-lab/phuong-phap/ai-trading-workflow>
- Chi tiết 6 phương pháp QM:
  <https://tradecoinunderground.com/trade-lab/phuong-phap/ai-trading-workflow/phuong-phap-ai>
- Báo cáo nghiên cứu và kiểm chứng đầy đủ: [REPORT.md](REPORT.md)
- Dữ liệu: Yahoo Finance (GC=F, SI=F) qua [yfinance](https://github.com/ranaroussi/yfinance)
