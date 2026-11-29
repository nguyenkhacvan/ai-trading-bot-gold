# Bot AI Trading 3 thị trường — 6 phương pháp định lượng (paper-trading)

[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/)
[![Tests 77/77](https://img.shields.io/badge/tests-77%2F77%20passing-brightgreen.svg)](#kiểm-thử)
[![Paper-trading only](https://img.shields.io/badge/trading-paper--trading%20only-orange.svg)](#phạm-vi)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Data: Yahoo Finance](https://img.shields.io/badge/data-Yahoo%20Finance-lightgrey.svg)](#dữ-liệu)

Hệ thống backtest + paper-trading cho **3 thị trường (vàng XAUUSD, dầu
USOIL, BTCUSD)** theo phương pháp **"AI Trading Workflow"** của
TradeCoinUnderground (giáo trình 43 bài, 6 phương pháp định lượng
QM-01..QM-06). Mọi quy tắc — tín hiệu, phí, quản lý vốn, điều kiện khai
tử — đều lấy từ khung phương pháp gốc, và mọi con số trong tài liệu này
đều là **kết quả chạy thật**, không phải kỳ vọng.

> ⚠️ **CHỈ PAPER-TRADING.** Hệ thống mô phỏng trên dữ liệu lịch sử,
> **KHÔNG** nối broker thật, **KHÔNG** gửi lệnh thật, **KHÔNG** dùng
> tiền thật. Không có API key, tài khoản hay mật khẩu nào được hard-code.
> Đây **không phải lời khuyên đầu tư**; kết quả quá khứ không đảm bảo
> tương lai. Đọc [Giới hạn đã biết](#giới-hạn-đã-biết) trước khi dùng.

## Mục lục

- [Kết quả chính (bản v3)](#kết-quả-chính-bản-v3)
- [Bot này là gì — và không phải là gì](#bot-này-là-gì--và-không-phải-là-gì)
- [Cài đặt](#cài-đặt)
- [Chạy nhanh](#chạy-nhanh)
- [Các phương pháp](#các-phương-pháp)
- [Quản lý vốn và phanh rủi ro](#quản-lý-vốn-và-phanh-rủi-ro)
- [Nguyên tắc backtest trung thực](#nguyên-tắc-backtest-trung-thực)
- [Dữ liệu](#dữ-liệu)
- [Dashboard](#dashboard)
- [Cấu trúc dự án](#cấu-trúc-dự-án)
- [Kiểm thử](#kiểm-thử)
- [Cấu hình](#cấu-hình)
- [Giới hạn đã biết](#giới-hạn-đã-biết)
- [Lộ trình](#lộ-trình)
- [Đóng góp](#đóng-góp)
- [Giấy phép](#giấy-phép)
- [Miễn trừ trách nhiệm](#miễn-trừ-trách-nhiệm)
- [Tham khảo](#tham-khảo)

## Kết quả chính (bản v3)

Backtest toàn kỳ **04/01/2021 → 27/11/2026** (BTC tới 28/11/2026), vốn
**100.000 USD**, phí 1x. Chi tiết đầy đủ trong [REPORT.md](REPORT.md).

### Phương pháp đơn tài sản (từng phương pháp × từng thị trường)

| Phương pháp | XAUUSD (lệnh / return / Sharpe) | USOIL | BTCUSD |
|---|---|---|---|
| **QM-01** EMA 20/100 + Vol | 15 / **+20,86%** / 0,83 | 14 / +1,14% / 0,10 | 23 / +5,36% / 0,25 |
| **QM-02** TSMOM (đơn tài sản) | 21 / +15,52% / 0,61 | 19 / −3,87% / −0,60 | 20 / +12,53% / 0,44 |
| **QM-03** Donchian 55/20 | 18 / +11,13% / 0,52 | 13 / +4,58% / 0,36 | 23 / **+8,47%** / **0,63** |
| **QM-04** RSI(2) | 29 / −1,12% / −0,37 | 26 / +0,38% / 0,30 | 48 / −0,22% / −0,08 |
| **QM-06** (đơn tài sản, có ML) | 8 / **+29,06%** / **1,07** | 11 / −0,45% / −0,05 | 9 / −1,37% / −0,46 |
| Mua-và-giữ | +90,73% / 0,66 (MaxDD −33,90%) | +71,65% / 0,44 (MaxDD −55,32%) | +104,79% / 0,41 (MaxDD −76,63%) |

### Rổ 3 tài sản (vốn 100.000 USD, phí 1x)

| Biến thể rổ | Lệnh | Return | Sharpe | MaxDD | Kết luận |
|---|---:|---:|---:|---:|---|
| **QM-02-basket** (momentum 1/σ) | 73 | +8,60% | 0,18 | −21,59% | **BỊ LOẠI** (thua benchmark chia đều 1/3) |
| **EW-1/3** (benchmark) | 174 | +82,61% | 0,68 | −21,62% | — |
| **QM-06-RP-only** (chỉ Risk Parity) | 156 | +59,56% | 0,68 | −18,38% | Tốt nhất rổ về Sharpe |
| QM-06 L1-QM-01, không ML | 133 | **+41,19%** | 0,49 | −19,09% | Tốt nhất rổ về return |
| QM-06 L1-QM-01, có ML | 131 | +40,35% | 0,54 | −16,39% | **Lớp ML bị loại ở cấp rổ** (WF kém hơn) |
| QM-06 L1-QM-02, không ML | 76 | +12,16% | 0,22 | −24,11% | Lớp 1 = QM-02 kém hơn QM-01 |

> Số v3 cũ để đối chiếu: QM-02-basket 129 lệnh, +11,26%, MaxDD
> −33,95%; EW-1/3 378 lệnh, +99,46%; RP-only 209 lệnh, +74,70%. Sau
> khi sửa kill switch rổ ở v3.1 (cấm vào lại tới ngày quyết định tiếp
> theo), số lệnh giảm ~40%, MaxDD nông hơn rõ rệt, nhưng return cũng
> giảm theo.

### Kết luận theo điều kiện khai tử TCU (xem [REPORT.md §2](REPORT.md))

- **Đạt trên cả 3 thị trường: QM-03** (duy nhất).
- **QM-04:** chỉ đạt trên dầu — và rất yếu (+10,72 USD/lệnh ở phí
  15 bp, +0,28%/6 năm); loại trên vàng (−54,28 USD/lệnh) và BTC
  (−7,34 USD/lệnh).
- **QM-05:** chỉ cặp **WTI/Brent đạt có điều kiện** (+19,92%, Sharpe
  0,92; nhưng ADF gộp ngoài mẫu p = 0,153 > 0,10 — theo dõi sát);
  Vàng/Bạc và BTC/ETH bị loại.
- **QM-01: chưa rõ ràng** trên cả 3 thị trường (chỉ 2/6 năm Walk-Forward
  Sharpe 2x đạt ≥ 0,3).
- **QM-02 rổ: bị loại.** **Lớp ML của QM-06: bị loại ở cấp rổ.**
- **Không phương pháp nào vượt mua-và-giữ** về lợi nhuận tuyệt đối;
  điểm mạnh duy nhất là drawdown nông hơn rất nhiều (đơn tài sản:
  −0,4% đến −8,2%).
- **Swap đảo dấu kết quả giữ dài:** cộng swap kịch bản trung bình,
  QM-02 vàng từ +15,52% thành −5,95%; QM-01 vàng còn +10,61%.
- **Out-of-sample 2026:** vàng âm toàn bộ (0/15 lệnh thắng); dầu/BTC
  khá hơn nhưng mẫu nhỏ; rổ OOS đảo chiều mạnh sau khi sửa kill switch
  (QM-02-basket −16,68%, RP-only −0,73%, EW +10,65% — xem
  [REPORT.md §6b](REPORT.md)).
- **Paper-trading 30 ngày (28/10–27/11/2026):** vàng 0 lệnh; dầu/BTC
  lỗ nhẹ; **rổ lỗ ít hơn hẳn sau khi sửa kill switch: QM-02 rổ −6,14%
  (chỉ 1 lệnh, bị chặn vào lại), RP-only −9,26%, L1-QM-01-noML −4,37%**
  (trước khi sửa: −19,50%/−12,78%/−14,51%).
- **Ngưỡng vốn tối thiểu năm 2026 (tín hiệu điển hình):** vàng
  ~88.000–105.000 USD; dầu chỉ ~3.000–12.000 USD; BTC ~18.000–26.000 USD.
- **Dữ liệu spot MT5 chưa lấy được** (xem [REPORT.md §14](REPORT.md)) —
  v3 vẫn dùng proxy Yahoo; contract size dầu/BTC/ETH chưa xác minh.

## Bot này là gì — và không phải là gì

**Là:**

- Một engine backtest trung thực cho 6 phương pháp định lượng trên 3
  thị trường + rổ 3 tài sản, kèm walk-forward, out-of-sample, phân tích
  độ nhạy (phí, trượt giá, tham số, swap 3 kịch bản), Monte Carlo
  1.000 lần và stress test — tất cả đều chạy được bằng một lệnh.
- Một bộ mô phỏng paper-trading ghi nhật ký lệnh ra JSON + dashboard
  HTML tĩnh xem được bằng trình duyệt local.
- Một bộ kiểm thử (76 unit test) khóa chặt các tính chất quan trọng:
  không look-ahead, tính lot đúng, kill switch, trạng thái giữ/loại
  theo thị trường/cặp, Risk Parity, mô hình swap.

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
| yfinance | tải dữ liệu GC=F / CL=F / BZ=F / BTC-USD (miễn phí, không cần key) |
| scikit-learn | bộ lọc ML của QM-06 (Logistic Regression) |
| statsmodels | kiểm định ADF cho QM-05 |
| pytest | kiểm thử |

## Chạy nhanh

```bash
.venv/bin/python -m pytest tests/ -q                      # 1. unit test (77 test)
.venv/bin/python -m scripts.download_data                 # 2. tải 6 mã -> data/
.venv/bin/python -m scripts.run_backtest                  # 3. backtest đơn tài sản (vốn 10.000 USD)
.venv/bin/python -m scripts.run_analysis                  # 4. phân tích toàn diện A-L (quét vốn, WF, OOS, độ nhạy, MC, stress, swap, cent)
.venv/bin/python -m scripts.run_pairs                    # 5. QM-05 cả 3 cặp
.venv/bin/python -m scripts.run_portfolio                 # 6. rổ QM-02/QM-06 + benchmark
.venv/bin/python -m scripts.run_qm04_fee_sensitivity      # 7. QM-04 phí 5/10/15/20 bp
.venv/bin/python -m scripts.check_kill_conditions         # 8. đối chiếu khai tử
.venv/bin/python -m scripts.run_paper                     # 9. paper-trading 30 ngày
.venv/bin/python -m scripts.make_dashboard                # 10. dashboard -> dashboard/dashboard.html
.venv/bin/python -m scripts.verify_trade USOIL            # 11. kiểm chứng tay 1 lệnh dầu (KHỚP)
.venv/bin/python -m scripts.verify_trade BTCUSD           # 12. kiểm chứng tay 1 lệnh BTC (KHỚP)
```

Kết quả lưu vào `reports/` (+ `dashboard/dashboard.html`):

| File | Nội dung |
|---|---|
| `backtest_results.json` | 219 dòng: toàn kỳ + walk-forward, phí 1x/2x, vốn 10.000 USD |
| `analysis_results.json` | quét vốn, ngưỡng vốn tối thiểu, WF, OOS, độ nhạy phí/trượt giá/tham số, Monte Carlo, stress test, swap, cent |
| `pairs_results.json` | QM-05: beta/ADF/half-life + backtest cả 3 cặp |
| `portfolio_results.json` | 99 dòng: rổ QM-02, EW-1/3, 5 biến thể QM-06 RP/ML + random-walk |
| `qm04_fee_sensitivity.json` | QM-04 phí 5/10/15/20 bp × 3 thị trường × 2 mức vốn |
| `kill_conditions_v3.json` | đối chiếu khai tử từng phương pháp × thị trường/cặp/rổ |
| `paper_*.json` | nhật ký lệnh + báo cáo ngày của paper-trading |

## Các phương pháp

Tất cả tham số đều lấy từ đặc tả gốc của TradeCoinUnderground, **không
tối ưu trên dữ liệu**. Tín hiệu tính trên nến đã đóng, lệnh khớp ở giá
mở cửa phiên sau.

| Mã | Phương pháp | Tín hiệu vào | Thoát / SL | Rủi ro/lệnh | Trạng thái v3 |
|---|---|---|---|---|---|
| QM-01 | EMA 20/100 + Vol Targeting | EMA20 > EMA100 thì giữ | EMA20 cắt xuống, hoặc SL 2,5×ATR(14) | 1% | Đang chạy — **chưa rõ ràng** cả 3 thị trường |
| QM-02 | TSMOM Inverse-Vol, rổ 3 mã | Cuối tháng: momentum 126 phiên > 0, tỉ trọng ∝ 1/σ | Momentum ≤ 0; giảm 50% quy mô khi drawdown −10% | (phân bổ theo tỉ trọng) | **Rổ BỊ LOẠI**; bản đơn tài sản chỉ để đối chiếu |
| QM-03 | Donchian 55/20 | Close > max Close 55 phiên trước | Close < min Close 20 phiên trước, hoặc SL 2×ATR(14) | 1% | Đang chạy — **ĐẠT cả 3 thị trường** |
| QM-04 | RSI(2) lọc SMA100 | Close > SMA100 và RSI(2) < 10 | RSI(2) > 70, gãy SMA100, hoặc tối đa 5 phiên | 0,5% | **Chỉ đạt trên dầu (rất yếu)**; loại trên vàng/BTC |
| QM-05 | Giao dịch cặp (3 cặp) | \|z\| > 2 (z-score spread, cửa sổ 60) | \|z\| < 0,5; cắt khi \|z\| > 4 hoặc quá 4×half-life | 0,75%/cặp | **Chỉ WTI/Brent đạt có điều kiện** |
| QM-06 | Risk Parity 3 tài sản + ML | Lớp QM-01/QM-02 **VÀ** P(lãi) ML > 0,55; tỉ trọng Risk Parity | Như lớp gốc; giảm tỉ trọng khi vol tăng vọt / chạm phanh DD | (theo Risk Parity) | **Lớp RP đạt; lớp ML bị loại ở cấp rổ** |

### Vì sao QM-04 và QM-05 bị loại ở một số thị trường/cặp (v3)

Loại theo đúng **điều kiện khai tử** của phương pháp gốc, đối chiếu
riêng từng thị trường/cặp:

- **QM-04 vàng:** kỳ vọng ròng **âm ở mọi mức phí 5–20 bp**
  (−27,79 đến −65,43 USD/lệnh @100k); **QM-04 BTC:** âm ở mọi mức phí
  (−3,38 đến −9,33 USD/lệnh). **QM-04 dầu:** dương ở mọi mức phí
  (+8,00 đến +16,17 USD/lệnh) nhưng tổng chỉ +0,21–0,42%/6 năm.
- **QM-05 Vàng/Bạc:** không đồng tích hợp — ADF p-value ngoài mẫu
  0,152–0,752 (gộp 0,668), half-life 317,5 ngày (> 60 ngày cho phép).
- **QM-05 BTC/ETH:** half-life 69,5 ngày (> 60), ADF ngoài mẫu 3/4 năm
  > 0,10, backtest −12,73% @100k.
- **QM-05 WTI/Brent:** half-life 9,5 ngày, beta ổn định 1,01–1,06, ADF
  ngoài mẫu đạt 3/4 năm — nhưng ADF gộp p = 0,153 > 0,10 nên chỉ
  **đạt có điều kiện**, kiểm tra lại mỗi năm.
- **QM-02 rổ:** WF Sharpe 2x trung bình −0,00 < EW 0,35; toàn kỳ 2x
  Sharpe 0,02 < EW 0,66; + swap-mid còn −14,42%.
- **Lớp ML của QM-06 (cấp rổ):** có ML +40,35% (Sharpe 0,54, WF TB
  0,07) gần ngang không ML +41,19% (Sharpe 0,49, WF TB 0,16) về toàn
  kỳ, nhưng WF vẫn kém hơn; lớp 1 = QM-02: có ML −6,34% so với không
  ML +12,16%.

`config.METHOD_MARKET_STATUS` ghi trạng thái giữ/loại theo từng thị
trường/cặp; `strategies.get_strategy()` chặn QM-04 theo thị trường và
chuyển hướng QM-05 sang `src/pairs` (có unit test khóa hành vi này).
Code QM-04/QM-05 bản v2 vẫn còn trong `src/eliminated/` để đối chiếu.

## Quản lý vốn và phanh rủi ro

- **Định cỡ vị thế theo rủi ro:** mỗi lệnh rủi ro tối đa 1% vốn (QM-04:
  0,5%; QM-05: 0,75%/cặp, tổng ≤ 1% vốn). Lot tính từ khoảng cách tới
  stop-loss, **làm tròn xuống** 0,01 lot; lot thô < 0,01 thì **bỏ lệnh**.
- **Kill switch:** lỗ −2% trong ngày thì đóng vị thế và cấm mở lệnh mới
  tới **ngày quyết định (tái cân bằng) tiếp theo** — riêng engine rổ,
  cờ `ks_blocked` chặn toàn bộ khối giao dịch trong khi chờ (kể cả khi
  trọng số hiệu dụng đổi do lớp 1/ML). **Đã sửa ở v3.1:** trước đây
  engine rổ chỉ cấm 1 phiên rồi vào lại ngay, làm rổ lỗ −19,50% trong
  paper-trading 30 ngày; sau khi sửa còn −6,14% (QM-02 rổ), xem
  REPORT.md §12 và test mới trong `tests/test_portfolio.py`.
- **Giảm một nửa quy mô** khi drawdown −10% (QM-02, QM-06).
- **Phơi nhiễm gộp tối đa 100% vốn.**

### Ngưỡng vốn tối thiểu 2026 (tín hiệu điển hình / lệnh dễ nhất)

| Phương pháp | XAUUSD | USOIL | BTCUSD |
|---|---|---|---|
| QM-01 | 105.356 / 42.969 | 5.541 / 1.500 | 21.532 / 10.391 |
| QM-02 | 100.280 / 42.969 | 5.978 / 3.625 | 22.362 / 10.391 |
| QM-03 | 41.122 / 35.391 | 2.912 / 1.062 | 17.746 / 9.375 |
| QM-04 | 188.270 / 84.766 | 12.409 / 7.031 | 24.306 / 23.281 |
| QM-06 | 87.741 / 42.969 | 6.047 / 1.625 | 26.307 / 15.078 |

Đơn vị: USD. **Vốn 10.000 USD chỉ đủ cho dầu** (mọi phương pháp) và
một phần BTC; vàng năm 2026 cần ~43.000 USD (lệnh dễ nhất) đến
~105.000 USD (tín hiệu điển hình).

## Nguyên tắc backtest trung thực

Theo đúng khung của phương pháp gốc — đây là phần quan trọng nhất của
dự án, vì backtest "đẹp" nhưng sai luật thì vô giá trị:

- **Không look-ahead:** tín hiệu tính trên nến đã đóng, lệnh khớp ở
  **giá mở cửa phiên sau** (shift(1)). Có unit test chứng minh tín hiệu
  trên dữ liệu cắt ngắn trùng toàn bộ với dữ liệu đầy đủ (kể cả
  z-score của QM-05 khi cố định beta).
- **Phí thật, hai mức:** phí 1x (8 bp/chiều; QM-03: 10 bp) và bắt buộc
  phí 2x (16 bp; QM-03: 20 bp), cộng trượt giá 2 bp mỗi chiều. Ngoài ra
  v3 cộng thêm **swap theo 3 kịch bản** low/mid/high (xem REPORT.md §10)
  — swap đảo dấu QM-02 vàng (+15,52% → −5,95% ở kịch bản trung bình).
- **Walk-forward theo từng năm** (2021–2026) cho từng phương pháp ×
  từng thị trường và cho rổ; tham số lấy từ đặc tả, không tối ưu.
- **Out-of-sample thật:** năm 2026 được giữ lại hoàn toàn — vàng âm
  toàn bộ; dầu/BTC có điểm sáng nhưng mẫu nhỏ.
- **Vị thế mở cuối cửa sổ** được chốt ở giá đóng cửa cuối kỳ.
- **Độ nhạy được đo riêng:** QM-04 phí 5/10/15/20 bp; trượt giá
  0/2/14/28 bp (+ 0/5/10 USD/oz cho vàng); tham số hẹp quanh giá trị
  gốc; Monte Carlo 1.000 lần bootstrap trên các lệnh thật.

### Monte Carlo (1.000 lần bootstrap, lệnh toàn kỳ @100.000 USD)

| Phương pháp | Vàng: P(lỗ) | Dầu: P(lỗ) | BTC: P(lỗ) |
|---|---:|---:|---:|
| QM-01 | 34,0% | 37,3% | 32,1% |
| QM-02 | 35,6% | **99,7%** | 35,8% |
| QM-03 | **4,6%** | 18,2% | **4,2%** |
| QM-04 | 83,7% | 20,1% | 64,0% |
| QM-06 | 27,2% | 66,0% | **98,9%** |

QM-03 bền vững nhất (p5 vẫn dương trên vàng và BTC); QM-02 dầu và
QM-06 BTC gần như chắc chắn lỗ theo bootstrap.

## Dữ liệu

| Thị trường | Nguồn thực tế | Ghi chú |
|---|---|---|
| XAUUSD (vàng) | **GC=F** qua yfinance (COMEX gold futures, USD/oz) | PROXY cho giá spot. 1.486 nến, 04/01/2021 → 27/11/2026 |
| XAGUSD (bạc) | **SI=F** qua yfinance | PROXY. 1.485 nến cùng kỳ |
| USOIL (dầu WTI) | **CL=F** qua yfinance (USD/thùng) | PROXY. 1.485 nến cùng kỳ |
| UKOIL (dầu Brent) | **BZ=F** qua yfinance (USD/thùng) | PROXY. 1.486 nến cùng kỳ |
| BTCUSD | **BTC-USD** qua yfinance | **Đã là giá spot.** 2.158 nến, 01/01/2021 → 28/11/2026 |
| ETHUSD | **ETH-USD** qua yfinance | **Đã là giá spot.** 2.158 nến cùng kỳ |

- Contract size dùng để tính lot: vàng **100 oz/lot**, bạc 5.000 oz/lot,
  dầu **100 thùng/lot (CHƯA xác minh bằng MT5 — nhầm 100 vs 1.000 sai
  gấp 10 lần)**, Brent 100 (GIẢ ĐỊNH), BTC/ETH 1 coin/lot (quy ước Lab
  TCU, chưa xác minh). Lot tối thiểu 0,01.
- File cache nằm trong `data/` để chạy lại không cần mạng; chạy
  `scripts/download_data` để tải mới (tải lại ngày 29/11/2026: không có
  nến mới).
- **Dữ liệu spot MT5 chưa lấy được** (xem REPORT.md §14): `data/mt5_spot/`
  chưa tồn tại. Đã thử XAUUSD=X (404 delisted), FRED LBMA (bị chặn),
  Stooq (yêu cầu xác minh trình duyệt) — đều thất bại.
- **Swap/spread là kịch bản giả định** (research-v3 §8.3), không phải phí
  thật của broker; spread theo giờ (04:00–06:00 VN) chưa đo được.

## Dashboard

Trang HTML tĩnh theo dõi paper-trading: `dashboard/dashboard.html`
(một file duy nhất, CSS inline, không cần server, không cần đăng nhập).

```bash
.venv/bin/python -m scripts.run_paper && .venv/bin/python -m scripts.make_dashboard
```

Mở bằng trình duyệt (`file://.../dashboard/dashboard.html`). Nội dung:
tổng quan 17 mục phương pháp × thị trường, tín hiệu hiện tại, nhật ký
lệnh 30 ngày, cảnh báo (drawdown, OOS 2026 âm). Xem
[dashboard/README.md](dashboard/README.md).

## Cấu trúc dự án

```
ai-trading-bot/
├── README.md                 # file này (bản v3)
├── REPORT.md                 # báo cáo kiểm thử đầy đủ (số thật, bản v3)
├── LICENSE                   # MIT
├── requirements.txt
├── conftest.py
├── docs/research-v3.md       # nghiên cứu v3 (đặc tả đầy đủ 6 phương pháp)
├── data/                     # 6 file CSV (cache yfinance)
├── data/mt5_spot/            # CHƯA CÓ — spot MT5 chưa lấy được
├── src/
│   ├── config.py             # tham số + METHOD_MARKET_STATUS (giữ/loại theo thị trường/cặp)
│   ├── data_loader.py        # tải + làm sạch OHLCV từ yfinance
│   ├── indicators.py         # EMA, ATR/RSI Wilder, SMA, Donchian, vol
│   ├── risk_manager.py       # tính lot theo rủi ro, KillSwitch -2%/ngày
│   ├── strategies.py         # QM-01..QM-04, QM-06 + get_strategy() chặn theo thị trường
│   ├── pairs.py              # QM-05 cả 3 cặp
│   ├── portfolio.py          # rổ QM-02, Risk Parity Ledoit-Wolf, benchmark EW
│   ├── swap.py               # swap/spread 3 kịch bản
│   ├── ml_filter.py          # QM-06 ML meta-labelling (Logistic Regression)
│   ├── backtest.py           # engine backtest + benchmark (có trượt giá, có swap)
│   ├── analysis.py           # vốn tối thiểu, Monte Carlo, stress test
│   ├── paper_trader.py       # ghi nhật ký paper-trading ra JSON
│   └── eliminated/           # code QM-04/QM-05 bản v2 (giữ để đối chiếu)
├── scripts/
│   ├── download_data.py      # tải 6 mã
│   ├── run_backtest.py       # backtest đơn tài sản
│   ├── run_analysis.py       # phân tích toàn diện A-L
│   ├── run_pairs.py          # QM-05 cả 3 cặp
│   ├── run_portfolio.py      # rổ QM-02/QM-06 + benchmark
│   ├── run_qm04_fee_sensitivity.py  # QM-04 phí 5/10/15/20 bp
│   ├── check_kill_conditions.py     # đối chiếu khai tử
│   ├── run_paper.py          # paper-trading 30 ngày
│   ├── make_dashboard.py     # dashboard tĩnh
│   └── verify_trade.py       # kiểm chứng tay 1 lệnh (hỗ trợ USOIL/BTCUSD)
├── dashboard/                # dashboard.html + README.md
├── tests/                    # 76 unit test (pytest)
└── reports/
    ├── backtest_results.json
    ├── analysis_results.json
    ├── pairs_results.json
    ├── portfolio_results.json
    ├── qm04_fee_sensitivity.json
    ├── kill_conditions_v3.json
    └── paper_*.json
```

## Kiểm thử

```bash
.venv/bin/python -m pytest tests/ -q
# 77 passed
```

77 unit test bao phủ:

- **Indicator:** EMA/ATR/RSI/Donchian đối chiếu công thức tính tay.
- **Tính lot:** đúng ví dụ số học gốc (vàng 0,06 lot; lot < 0,01 bị từ
  chối); ngưỡng vốn tối thiểu khớp backtest (sai lệch < 1%); vốn cent
  chia đúng 100 lần.
- **Không look-ahead:** tín hiệu trên dữ liệu cắt ngắn trùng toàn bộ
  với dữ liệu đầy đủ (cả z-score QM-05 khi cố định beta).
- **Engine:** vào lệnh đúng giá mở cửa phiên sau; stop-loss khớp đúng
  giá SL; kill switch −2% hoạt động.
- **Giữ/loại theo thị trường/cặp:** `get_strategy()` cho QM-04 đúng trên
  dầu, từ chối trên vàng/BTC; QM-05 chuyển hướng sang `src.pairs`.
- **Rổ:** trọng số QM-02 tổng = 1 hoặc 0; Risk Parity đóng góp rủi ro
  đúng 1/3 mỗi tài sản; Ledoit-Wolf hợp lệ; **kill switch rổ chặn vào
  lại tới ngày quyết định tiếp theo** (test mới v3.1, FAIL với code cũ).
- **Swap:** swap vàng −58 USD/lot/đêm (mid, ×3 thứ Tư); swap dầu long
  dương; swap BTC theo % notional (giả định).
- **ML:** mô hình trên random-walk cho accuracy ~50% (không rò rỉ
  thông tin).
- **Monte Carlo / trượt giá / tham số / cặp:** các hàm phân tích chạy
  đúng trên dữ liệu thật và giả lập.

Ngoài unit test, còn có **kiểm chứng tay độc lập 3 giao dịch QM-01**:
vàng (24/05/2021, v1), **dầu (06/01/2021, +239,16 USD)** và **BTC
(03/01/2021, −79,13 USD)** — EMA20, EMA100, ATR14, tín hiệu, lot,
P/L gộp, phí, P/L ròng đều khớp 100% với tính tay. Chạy lại bằng:

```bash
.venv/bin/python -m scripts.verify_trade USOIL
.venv/bin/python -m scripts.verify_trade BTCUSD
```

## Cấu hình

Mọi tham số nằm trong `src/config.py` — sửa một chỗ, toàn bộ hệ thống
dùng chung:

| Nhóm | Tham số chính | Giá trị mặc định |
|---|---|---|
| Tài khoản demo | `INITIAL_EQUITY` | 10.000 USD |
| Rủi ro | `RISK_PCT` | 1%/lệnh (QM-04: 0,5%; QM-05: 0,75%/cặp, tổng ≤ 1%) |
| Kill switch | `KILL_SWITCH_DAILY` | −2%/ngày |
| Giảm quy mô | `DRAWDOWN_HALVE` | −10% → giảm 50% |
| Phí | `FEE_BPS_1X` / `FEE_BPS_2X` | 8 / 16 bp (QM-03: 10 / 20 bp) |
| Trượt giá | `SLIPPAGE_BPS` | 2 bp/chiều |
| Vốn kiểm thử | `CAPITAL_LEVELS` | 10.000 / 25.000 / 60.000 / 100.000 USD |
| Paper-trading | `PAPER_EQUITY` | 100.000 USD |
| Phương pháp chạy | `ACTIVE_METHODS` | `["QM-01", "QM-02", "QM-03", "QM-06"]` (mặc định đơn tài sản) |
| Giữ/loại theo thị trường | `METHOD_MARKET_STATUS` | QM-04: dầu đạt, vàng/BTC loại; QM-05: WTI/Brent đạt có điều kiện |

## Giới hạn đã biết

Đọc kỹ trước khi tin bất cứ con số nào trong repo này:

1. **Dữ liệu là proxy futures (GC=F/CL=F/BZ=F), không phải giá spot
   XAUUSD/USOIL trên MT5**; có khoảng nhảy khi rollover hợp đồng.
   Dữ liệu spot MT5 **chưa lấy được** (REPORT.md §14).
2. **Contract size dầu/BTC/ETH chưa xác minh bằng MT5** (USOIL 100 vs
   1.000 thùng/lot; UKOIL và ETH là giả định).
3. **Swap/spread là kịch bản giả định**, không phải phí thật; spread
   theo giờ chưa đo được.
4. **Mẫu lệnh vẫn nhỏ** (8–48 lệnh/phương pháp/thị trường/6 năm) — mọi
   chỉ số chỉ mang tính tham khảo. Khoảng tin cậy Monte Carlo rất rộng.
5. **Out-of-sample 2026 vàng âm toàn bộ; rổ OOS 2026 đảo chiều mạnh
   sau khi sửa kill switch** (QM-02-basket −16,68%, RP-only −0,73%,
   EW +10,65%). Không phương pháp nào đủ bằng chứng để giao dịch
   tiền thật, kể cả ở dạng demo nâng cao.
6. **Engine rổ vào lại sau kill switch — ĐÃ SỬA ở v3.1** (xem mục
   "Quản lý vốn và phanh rủi ro"). Paper 30 ngày rổ giảm từ
   −19,50%/−12,78%/−14,51% xuống −6,14%/−9,26%/−4,37%.
7. **QM-06 rổ tốt nhất vẫn có MaxDD −18,38%** và paper −9,26%/30 ngày.
8. **QM-03 với vốn nhỏ (tài khoản cent) chưa kết luận được** — tiền đề
   0,01 lot = 0,01 oz chưa xác minh; chỉ có tính toán có điều kiện
   (vốn tối thiểu ~354 USD nếu trường hợp A đúng).
9. Các phương pháp tương quan cao trên vàng (QM-01/QM-06: 0,96) —
   đa dạng hoá giữa các phương pháp gần như không có.

## Lộ trình

- [x] Thử QM-02/QM-06 bản 3 tài sản (rổ + Risk Parity) để so sánh với
  bản 1 tài sản — **xong ở v3: QM-02 rổ bị loại, lớp ML bị loại, RP-only
  tốt nhất rổ.**
- [x] Thêm dữ liệu 2026 mới nhất — **xong (tới 27–28/11/2026); tải lại
  29/11 không có nến mới.**
- [x] Mô hình hoá swap và spread theo giờ — **xong một phần: swap 3
  kịch bản; spread theo giờ chưa đo được (cần dữ liệu tick MT5).**
- [ ] Lấy dữ liệu spot XAUUSD từ MT5 Demo thay cho proxy GC=F —
  **chưa làm được (REPORT.md §14); cần agent có trình duyệt live hoặc
  Nguyễn tự xuất CSV.**
- [x] Dashboard theo dõi paper-trading hàng ngày — **xong ở v3.**
- [ ] Kiểm thử QM-03 với vốn nhỏ hơn nhờ lot 0,01 trên tài khoản
  cent/micro — **chưa kết luận được (cần đọc XAUUSDc trên MT5 demo).**
- [x] Sửa engine rổ: kill switch cấm vào lại tới kỳ tái cân bằng tiếp
  theo — **xong ở v3.1** (cờ `ks_blocked`; paper rổ −19,50% → −6,14%).
- [ ] Đối chiếu lại cặp WTI/Brent mỗi năm (ADF gộp hiện p = 0,153).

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
bất kỳ lợi nhuận nào. Giao dịch vàng/dầu/CFD/crypto có rủi ro mất toàn
bộ vốn. Tác giả không chịu trách nhiệm với bất kỳ thua lỗ nào phát sinh
từ việc sử dụng code trong repo này. Mọi quyết định giao dịch là của bạn.

## Tham khảo

- Phương pháp gốc: TradeCoinUnderground — AI Trading Workflow,
  <https://tradecoinunderground.com/trade-lab/phuong-phap/ai-trading-workflow>
- Chi tiết 6 phương pháp QM:
  <https://tradecoinunderground.com/trade-lab/phuong-phap/ai-trading-workflow/phuong-phap-ai>
- Nghiên cứu v3: [docs/research-v3.md](docs/research-v3.md)
- Báo cáo nghiên cứu và kiểm chứng đầy đủ: [REPORT.md](REPORT.md)
- Dữ liệu: Yahoo Finance (GC=F, SI=F, CL=F, BZ=F, BTC-USD, ETH-USD)
  qua [yfinance](https://github.com/ranaroussi/yfinance)
