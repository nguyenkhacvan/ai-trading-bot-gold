# Nghiên cứu bản v3 — Mở rộng lên 3 thị trường (XAUUSD, USOIL, BTCUSD), đủ 6 phương pháp gốc

- **Ngày viết:** 29/11/2026 (kiểm tra lại trang gốc cùng ngày).
- **Phạm vi:** Chỉ nghiên cứu và viết tài liệu. Không sửa code, không chạy backtest mới.
- **Mục tiêu v3:** Khôi phục đúng đặc tả gốc của TradeCoinUnderground (TCU) cho cả 3 thị trường XAUUSD, USOIL, BTCUSD với đủ 6 phương pháp QM-01..QM-06 — bao gồm cả QM-04 và QM-05 vốn đã bị loại **chỉ trên vàng** ở bản v2.
- **Đối tượng đọc:** Agent xây dựng ở giai đoạn 2 — tài liệu này phải đủ chi tiết để code theo mà không cần đọc lại trang gốc. Chỗ nào chưa rõ đều ghi rõ **"chưa xác minh"** thay vì đoán.

## Nguồn dùng cho tài liệu này

| # | Nguồn | Ngày | Ghi chú |
|---|---|---|---|
| S1 | Trang tổng quan TCU — https://tradecoinunderground.com/trade-lab/phuong-phap/ai-trading-workflow | Kiểm tra lại 29/11/2026 | Bản crawl 28/11/2026 23:09 UTC, 788 dòng; đọc toàn văn lần này |
| S2 | Trang 6 phương pháp TCU — https://tradecoinunderground.com/trade-lab/phuong-phap/ai-trading-workflow/phuong-phap-ai | Kiểm tra lại 29/11/2026 | Bản crawl 28/11/2026 23:09 UTC, 475 dòng; đọc toàn văn lần này |
| S3 | Báo cáo nghiên cứu gốc `~/workspace/research_notes/ai-trading-workflow-tradecoinunderground-20261128-2203/report.md` | 29/11/2026 | Đã đọc toàn văn; các ghi chú nguồn chi tiết trong `notes/source-01-overview.md`, `notes/source-02-methods.md` |
| S4 | `~/workspace/ai-trading-bot/REPORT.md` (bản v2) | 29/11/2026 | Kết quả chạy thật trên vàng GC=F 04/01/2021 → 27/11/2026 |
| S5 | `~/workspace/ai-trading-bot/README.md` (bản v2) | 29/11/2026 | Tóm tắt v2, lộ trình |
| S6 | `~/workspace/ai-trading-bot/src/config.py` | 29/11/2026 | Toàn bộ tham số mặc định v2 |
| S7 | `~/workspace/ai-trading-bot/src/eliminated/README.md` + `src/strategies.py`, `src/indicators.py` | 29/11/2026 | Lý do loại QM-04/QM-05 trên vàng + cách v2 thích ứng QM-02/QM-06 sang 1 tài sản |
| S8 | Tra cứu web ngày 29/11/2026 về các đợt giảm của dầu WTI và BTC | 29/11/2026 | Chỉ dùng để ghi chú stress test; **chưa xác minh bằng dữ liệu tải về** — giai đoạn 2 phải đo lại từ dữ liệu yfinance (xem §6.4) |

> **Quy ước trích dẫn trong tài liệu này:** mỗi khẳng định về đặc tả TCU ghi nguồn [S1]/[S2] kèm mục trên trang; số liệu v2 ghi [S4]/[S6]/[S7]; số liệu tra cứu ngoài ghi [S8] và luôn kèm cảnh báo chưa xác minh.

---

## 0. Kiểm tra lại trang gốc ngày 29/11/2026 — có gì thay đổi không?

**Kết luận: KHÔNG có thay đổi nào phát hiện được so với báo cáo nghiên cứu cũ (S3, ngày 29/11/2026).**

- Cả hai trang đều tải được toàn văn qua `browser.open`, không yêu cầu đăng nhập, không gặp paywall (đúng như S3 đã ghi).
- Trang tổng quan (S1) vẫn 788 dòng, crawl 28/11/2026 23:09 UTC; trang 6 phương pháp (S2) vẫn 475 dòng, cùng thời điểm crawl. Tiêu đề, số lượng ("43 bài · 8 chương · 3 thị trường · 44 Prompt · 22 công cụ"), kiến trúc 7 tầng, toàn bộ đặc tả QM-01..QM-06, máy tính Expected Move (mặc định ±66,06 USD với giá 2.650, IV 18%, 7 ngày), 4 nguyên lý vi cấu trúc, ví dụ tính lot 3 thị trường — **tất cả đều trùng khớp với S3**.
- Không thấy tuyên bố lợi nhuận, kết quả backtest, giá khóa học hay nội dung mới nào trên hai trang (đúng như S3: trang không có các nội dung này).
- **Hạn chế của lần kiểm tra này (giống S3):** chỉ đọc được tab 1 (Đặc tả) của mỗi phương pháp qua bản text; tab 2 (Mã Python kiểm chứng) và tab 3 (Prompt giao AI) của QM-02..QM-06 **chưa đọc hết từng dòng** — S3 chỉ xác minh trực tiếp tab mã Python của QM-01. Các trang con liên kết ("Thực hành Setup A→Z", "Kho 44 Prompt", "Trung tâm Định lượng", "Bản đồ 22 công cụ", toàn bộ 43 bài học trừ Bài 1) **chưa đọc**, nằm ngoài phạm vi hai trang được giao.

---

## 1. Bối cảnh: bản v2 đã làm gì, và v3 cần khôi phục cái gì

### 1.1 Bản v2 (trạng thái hiện tại, nguồn [S4][S5][S6])

- **Phạm vi v2:** chỉ vàng XAUUSD (proxy GC=F qua yfinance), 1.486 nến ngày 04/01/2021 → 27/11/2026.
- **Phương pháp đang chạy:** 4 phương pháp QM-01, QM-02, QM-03, QM-06 (`config.ACTIVE_METHODS`). 47/47 unit test pass.
- **Phương pháp đã loại (chỉ trên vàng, theo đúng điều kiện khai tử TCU):**
  - **QM-04:** lợi nhuận kỳ vọng ròng âm ở phí 15 bp (−0,03% toàn kỳ, −1,5 USD/lệnh); chỉ 2 lệnh/6 năm. Code ở `src/eliminated/qm04_rsi2.py` [S7].
  - **QM-05 (cặp Vàng/Bạc):** ADF p-value ngoài mẫu 0,101 (2023), 0,647 (2024), 0,558 (2025), 0,416 (2026) — đều > 0,10; half-life 317,5 ngày (> 60 ngày cho phép); beta nhảy 0,196 → 0,981. Code ở `src/eliminated/pairs_qm05.py` [S7].
- **Kết quả v2 đáng nhớ nhất (toàn kỳ, vốn 100.000 USD, phí 1x):** QM-06 +29,06% (Sharpe 1,07, MaxDD −4,37%); QM-01 +20,86% (Sharpe 0,83); QM-02 +15,52% (Sharpe 0,61 — yếu nhất khi đủ vốn, dù ở v1 vốn 10.000 USD nó "tốt nhất" với Sharpe 1,05 nhờ lot tối thiểu lọc bỏ 14/21 lệnh); QM-03 +11,13% (Sharpe 0,52, bền vững nhất theo Monte Carlo, P(lỗ) 4,6%). Mua-và-giữ +90,73% nhưng MaxDD −33,90%. Cả 4 phương pháp đều lỗ out-of-sample 2026 (0/14 lệnh thắng). Ngưỡng vốn tối thiểu 2026 cho vàng: ~43.000 USD (lệnh dễ nhất) đến ~105.000 USD (tín hiệu điển hình) [S4 §3–§6].
- **Stress test vàng cuối 2026 đã biết:** đỉnh Close 4.216,3 USD ngày 09/10/2026 → đáy Low 3.425,2 USD ngày 25/11/2026, **−18,76%, 34 nến**; cả 4 phương pháp đứng ngoài hoàn toàn (0 lệnh, 0% drawdown); mua-và-giữ −15,0% cùng cửa sổ [S4 §9].

### 1.2 Mục tiêu v3 — những gì phải khôi phục so với v2

| # | Nội dung gốc TCU | Trạng thái ở v2 | Việc cần làm ở v3 |
|---|---|---|---|
| 1 | QM-01..QM-06 chạy trên **cả 3 thị trường** XAUUSD, USOIL, BTCUSD | Chỉ vàng | Thêm dữ liệu dầu + BTC, chạy từng phương pháp trên từng thị trường |
| 2 | QM-02 là **rổ 3 tài sản** (tỉ trọng ∝ 1/σ) | Bản 1 tài sản: giữ vàng hoặc tiền mặt | Khôi phục rổ 3 tài sản + benchmark chia đều 1/3 |
| 3 | QM-05 có **3 cặp**: Vàng/Bạc, WTI/Brent, BTC/ETH | Chỉ cặp Vàng/Bạc (đã loại) | Kiểm thử lại cả 3 cặp, mỗi cặp đối chiếu điều kiện khai tử riêng; cặp Vàng/Bạc phải kiểm tra lại trên dữ liệu mới trước khi kết luận |
| 4 | QM-06 là **Risk Parity 3 tài sản** (mỗi tài sản 1/3 tổng rủi ro) | Suy biến thành Vol Targeting 1 tài sản | Khôi phục Risk Parity 3 tài sản (ma trận hiệp phương sai Ledoit-Wolf) |
| 5 | QM-04 áp dụng cho **cả 3 thị trường** | Chỉ kiểm trên vàng rồi loại | Kiểm thử lại QM-04 riêng trên dầu và BTC (độ nhạy phí 5/10/15/20 bp từng thị trường) — việc loại trên vàng **không** tự động loại trên dầu/BTC |
| 6 | Benchmark gốc: QM-01 mua-giữ cả 3 mã; QM-02 chia đều 1/3; QM-06 Equal Weight | Benchmark thay bằng mua-giữ vàng | Khôi phục benchmark gốc theo từng phương pháp |

### 1.3 Khung chung áp dụng cho mọi phương pháp (nguồn [S2], phần mở đầu + [S1])

- Mỗi phương pháp là một **"khung học tập chuẩn hóa (không phải kèo khuyến nghị mua/bán)"**; **không có tuyên bố lợi nhuận nào** trên trang gốc [S3 §4].
- Mọi phương pháp đều có: shift(1) (tín hiệu tính trên nến đã đóng, khớp ở giá mở cửa nến tiếp theo), phí 1× và bắt buộc 2×, benchmark, điều kiện khai tử chốt **trước** khi test.
- **Chỉ chạy Demo MT5, không tiền thật.** Người giữ 3 quyền: chốt ngưỡng chịu lỗ, duyệt từng lệnh/thay đổi, dừng hệ thống [S1].
- Phiếu đề xuất JSON 10 trường (thoi_diem_utc, ma, khung, hanh_dong, entry, sl, tp, ly_do_ngan, du_lieu_den, phien_ban_prompt) — **không có lot trong phiếu**; lot do code tính [S1].

---

## 2. Đặc tả đầy đủ từng phương pháp QM-01..QM-06 ở dạng gốc

> Nguồn chính: [S2] (trang 6 phương pháp), đối chiếu [S3 §2.4]. Tham số mặc định v2 trong [S6] được ghi kèm để thấy chỗ nào v2 đã giữ đúng gốc, chỗ nào đã thích ứng. **Mọi tham số dưới đây lấy từ đặc tả TCU, không tối ưu trên dữ liệu** — giai đoạn 2 giữ nguyên khi chạy lần đầu, chỉ đo độ nhạy quanh giá trị gốc như v2 đã làm.

### 2.1 QM-01 — Xu hướng EMA 20/100 + Volatility Targeting (Người mới)

| Mục | Đặc tả gốc [S2] |
|---|---|
| Nguồn lợi thế | Hành vi đám đông |
| Thị trường | XAUUSD · USOIL · BTCUSD |
| Khung chuẩn | H4 hoặc D1 (chốt nến UTC) |
| Tín hiệu đo được | EMA(20) và EMA(100) trên giá đóng cửa nến đã hoàn thành. Tín hiệu thô = 1 khi EMA(20) > EMA(100), ngược lại = 0 (đứng ngoài giữ tiền mặt). Tỉ trọng thực tế nhân thêm hệ số co giãn `min(1,0 ; σ_mục_tiêu / σ_30_phiên)` với `σ_mục_tiêu = 12%/năm` |
| Vào (Entry) | Chỉ hành động ở giá mở cửa nến tiếp theo (`weights.shift(1)`) sau khi nến đóng cửa xác nhận tín hiệu mới |
| Thoát (Exit) | Đóng vị thế ở nến mở cửa kế tiếp khi EMA(20) cắt xuống dưới EMA(100), **hoặc** khi chạm dừng lỗ cấu trúc 2,5 × ATR(14) |
| Cắt lỗ & cỡ lệnh | Ngân sách rủi ro tối đa **0,5%–1,0% vốn mỗi lệnh**. Với XAUUSD (100 oz), BTCUSD (1 BTC), USOIL (đọc contract_size trực tiếp từ MT5), luôn làm tròn **xuống** về bội 0,01 lot; lot thô < 0,01 thì bỏ lệnh |
| Phí (1× & 2×) | Mặc định **8 bp mỗi chiều** (spread + trượt giá), bắt buộc chạy lại ở **16 bp** (gấp đôi) + phí qua đêm swap thực tế |
| Benchmark | Mua và giữ đều 3 mã (XAUUSD, USOIL, BTCUSD) trong cùng giai đoạn, **hoặc** giữ nguyên tài sản đơn lẻ không dùng bộ lọc xu hướng |
| Điều kiện khai tử | Loại bỏ ngay nếu **Sharpe ngoài mẫu (Walk-Forward) ở mức 2× chi phí < 0,3** hoặc **MaxDD sâu hơn benchmark quá 5 điểm %** |
| Khi nào tốt | Thị trường có chu kỳ vĩ mô rõ ràng: Vàng tăng theo kỳ vọng hạ lãi suất Fed, Dầu chạy xu hướng theo quyết định cắt giảm sản lượng OPEC+, BTC bước vào chu kỳ dòng tiền mạnh |
| Khi nào CHẾT | Thị trường đi ngang biên độ hẹp kéo dài (sideway): đường trung bình cắt lên cắt xuống liên tiếp → mua đỉnh bán đáy nhỏ nhiều lần liên tiếp (whipsaw) |
| Lưu ý từng thị trường | XAUUSD: tránh chốt tín hiệu đúng 04:00–06:00 sáng giờ VN (chuyển ngày máy chủ, spread giãn) + swap ×3 tối thứ Tư. USOIL: trước khi chạy hàm tính lot phải truy vấn `symbol_info('USOIL').trade_contract_size` (tránh nhầm 100 vs 1.000 thùng/lot); cẩn trọng tin EIA tối thứ Tư (21:30–22:30 VN). BTCUSD: chạy 24/7 nên chốt cố định mốc nến ngày (00:00 UTC) và **dùng số ngày năm 365 khi quy đổi biến động năm riêng cho BTC** |

**Tham số v2 tương ứng [S6]:** `EMA_FAST=20`, `EMA_SLOW=100`, `TARGET_VOL_ANNUAL=0,12`, `VOL_WINDOW=30`, `ATR_PERIOD=14`, `SL_ATR_MULT_QM01=2,5`, `RISK_PCT=1%`, phí 8/16 bp. V2 giữ đúng gốc cho vàng; công thức vol năm hoá trong v2 là `std(lợi suất ngày, 30 phiên) × √252` [S7] — **lưu ý:** TCU chỉ nêu rõ dùng 365 ngày cho BTC; số 252 cho Vàng/Dầu là lựa chọn triển khai của v2 (quy ước chuẩn), giai đoạn 2 giữ nguyên và ghi rõ trong báo cáo.

**Đối chiếu khai tử trên vàng (v2) [S4 §10]:** WF Sharpe 2× @100k: 2021 −1,61; 2022 +0,22; 2023 −0,30; 2024 +1,61; 2025 +2,23; 2026 −0,57 — chỉ 2/6 năm đạt ≥ 0,3; MaxDD toàn kỳ −4,99% so với benchmark −33,9% (nông hơn nhiều). Kết luận v2: **chưa rõ ràng** — không đủ bằng chứng khai tử hay giữ chắc. Ở v3, điều kiện này phải đối chiếu **riêng từng thị trường** (xem §6.3).

### 2.2 QM-02 — Động lượng đa tài sản TSMOM Inverse-Vol, rổ 3 mã (Người mới)

| Mục | Đặc tả gốc [S2] |
|---|---|
| Nguồn lợi thế | Hành vi đám đông |
| Thị trường | XAUUSD · USOIL · BTCUSD |
| Khung chuẩn | D1 (tái cân bằng cuối tháng) |
| Tín hiệu đo được | Mỗi cuối tháng, kiểm tra riêng từng tài sản: `mom_i = P_t / P_{t-126} − 1` (lợi suất 6 tháng giao dịch; trang cũng nhắc "lợi suất 6 tháng (hoặc 12 tháng)" — công thức cho sẵn dùng 126 phiên). `σ_i` = độ lệch chuẩn lợi suất ngày 30 phiên gần nhất. Tỉ trọng thô `w_i ∝ 1[mom_i > 0] / σ_i`, chuẩn hoá tổng bằng 1 (hoặc 0 nếu không có mã nào dương). Tài sản nào mom > 0 thì giữ; biến động càng thấp (thường là Vàng) thì tỉ trọng càng lớn |
| Vào (Entry) | Tính toán tại ngày giao dịch cuối tháng và áp dụng từ phiên mở cửa đầu tháng tiếp theo (`weights.shift(1)`) |
| Thoát (Exit) | Hạ tỉ trọng về 0 vào kỳ tái cân bằng cuối tháng khi `mom_i ≤ 0`, **hoặc** kích hoạt giảm 50% quy mô khi danh mục chạm phanh Drawdown −10% |
| Cắt lỗ & cỡ lệnh | Không có SL riêng theo từng lệnh (thoát chính bằng momentum); phân bổ vốn theo tỉ trọng nghịch đảo biến động giúp BTC không bao giờ áp đảo rủi ro tài khoản; đổi sang lot MT5 luôn làm tròn xuống 0,01 lot. **Lưu ý:** v2 đã tự thêm SL tính lot = 2,5 × ATR(14) như QM-01 vì engine cần `sl_dist` để tính lot — đây là **lựa chọn triển khai của v2, không có trong đặc tả TCU**; giai đoạn 2 phải ghi rõ và giữ nhất quán khi so sánh v2–v3 |
| Phí (1× & 2×) | Tần suất tái cân bằng thấp (~4–6× vòng quay/năm) nên rất bền với chi phí; kiểm ở cả 8 bp và 16 bp + phí qua đêm swap thực tế cho vị thế giữ dài ngày |
| Benchmark | Danh mục chia đều **1/3 XAUUSD + 1/3 USOIL + 1/3 BTCUSD**, tái cân bằng cuối tháng |
| Điều kiện khai tử | Hủy bỏ nếu kết quả Walk-Forward có **Sharpe thấp hơn danh mục chia đều 1/3 sau khi đã trừ chi phí 2× và phí swap**, hoặc **vượt chuẩn trên > 15/20 chuỗi dữ liệu ngẫu nhiên** (dấu hiệu code lỗi) |
| Khi nào tốt | Thị trường phân hoá rõ giữa các lớp tài sản: ví dụ năm Dầu giảm sâu nhưng Vàng tăng mạnh — hệ thống tự bỏ Dầu, dồn tỉ trọng sang Vàng và BTC; hoặc đứng ngoài giữ tiền mặt khi thị trường sụp đổ toàn diện |
| Khi nào CHẾT | Các cú đảo chiều chữ V quá gắt ngay sau kỳ chốt cuối tháng (momentum crash), khiến hệ thống phản ứng chậm hơn vài tuần |
| Lưu ý từng thị trường | Phí qua đêm (swap) là chi phí thật quan trọng nhất với chiến lược nắm giữ theo tháng trên CFD Vàng và Dầu — bắt buộc cộng ước tính swap vào kiểm định. BTC biến động thường cao gấp 3–4 lần XAUUSD, công thức 1/σ tự giữ tỉ trọng tiền vào BTC nhỏ hơn hẳn Vàng nhưng mức đóng góp rủi ro lại cân bằng. Tách rõ ngày chốt cuối tháng: XAUUSD & USOIL đóng cửa tối thứ Sáu còn BTC vẫn chạy cuối tuần, nên **quy ước chốt vào ngày giao dịch cuối cùng của thị trường truyền thống (T2–T6)** |

**Tham số v2 tương ứng [S6]:** `TSMOM_LOOKBACK=126`; `halve_on_dd=True` (giảm 50% khi drawdown −10%). V2 chốt quyết định vào phiên cuối tháng dương lịch rồi giữ nguyên trong tháng sau (`is_month_end` + ffill) [S7] — ở v3 cần quy ước lại ngày chốt theo luật "ngày giao dịch cuối cùng của thị trường truyền thống" (xem §6.1) vì dữ liệu BTC có nến cuối tuần còn Vàng/Dầu không.

**Đối chiếu khai tử trên vàng (v2) [S4 §10]:** WF Sharpe 2× @100k: 2021 −0,76; 2022 −1,30; 2023 −0,38; 2024 +1,61; 2025 +2,23; 2026 −0,62; toàn kỳ Sharpe 0,58–0,61 @100k, thấp hơn benchmark mua-giữ 0,66. Kết luận v2: **yếu — cân nhắc khai tử** (nhưng lưu ý: benchmark so sánh ở v2 là mua-giữ vàng, **không phải** benchmark gốc chia đều 1/3 — vì vậy kết luận này **không chuyển thẳng sang bản 3 tài sản**; v3 phải đối chiếu lại với benchmark gốc).

### 2.3 QM-03 — Phá vỡ kênh Donchian 55/20, Turtle Breakout + SL ATR (Người mới)

| Mục | Đặc tả gốc [S2] |
|---|---|
| Nguồn lợi thế | Hành vi đám đông |
| Thị trường | XAUUSD · USOIL · BTCUSD |
| Khung chuẩn | H4 hoặc D1 |
| Tín hiệu đo được | Đỉnh kênh trên `H_55 = max(Close, 55 nến trước).shift(1)`. Đáy kênh thoát `L_20 = min(Close, 20 nến trước).shift(1)`. Tín hiệu = 1 khi `Close > H_55`; chuyển về 0 khi `Close < L_20` |
| Vào (Entry) | Vào ở nến mở cửa kế tiếp sau khi cây nến H4/D1 đóng cửa hoàn toàn vượt `H_55` (không nhảy vào giữa cây nến chưa đóng để tránh râu quét giả) |
| Thoát (Exit) | Thoát toàn bộ khi nến đóng cửa dưới `L_20` **hoặc** chạm cắt lỗ cứng 2 × ATR(14) tính tại thời điểm vào lệnh |
| Cắt lỗ & cỡ lệnh | Rủi ro cứng **0,5%–1,0% vốn** chia cho khoảng cách `2 × ATR(14) × contract_size`, làm tròn xuống bước 0,01 lot |
| Phí (1× & 2×) | Tính spread + trượt giá **cao hơn bình thường (10–20 bp)** vì lệnh phá vỡ thường khớp lúc biến động và thanh khoản biến đổi nhanh. **Lưu ý:** QM-03 là phương pháp duy nhất có phí gốc 10/20 bp thay vì 8/16 bp |
| Benchmark | Mua và giữ tài sản tương ứng; so sánh đặc biệt về MaxDD trong các năm thị trường giảm mạnh |
| Điều kiện khai tử | Dừng hệ thống nếu **tỷ lệ lệnh thua liên tiếp vượt quá 12 lệnh trên tập kiểm định ngoài mẫu** hoặc **kỳ vọng ròng mỗi lệnh (sau phí 2×) âm** |
| Khi nào tốt | Các giai đoạn Vàng, Dầu hoặc BTC tích lũy nén chặt nhiều tuần rồi bùng nổ thoát biên nhờ cú sốc vĩ mô hoặc dòng tiền lớn — ăn trọn các con sóng rất dài |
| Khi nào CHẾT | Thị trường liên tục quét râu giả vượt đỉnh cũ rồi quay đầu (false breakout), tạo nhiều lệnh lỗ nhỏ liên tiếp, đòi hỏi kỷ luật chịu đựng cực cao |
| Lưu ý từng thị trường | XAUUSD & BTCUSD rất hay quét thanh khoản vượt đỉnh cũ vài pip rồi rút râu — chờ nến H4/D1 **đóng cửa** trên biên giúp lọc bớt phần lớn bẫy phá vỡ giả. USOIL hay tạo khoảng trống giá (gap) đầu tuần khi có tin địa chính trị cuối tuần: **không nên dùng SL quá sát dưới 1,5 × ATR**. Đặt lệnh ở thời điểm phá vỡ hay bị trượt giá: trong backtest cần cộng thêm ít nhất 1–2 lần spread trung bình |

**Tham số v2 tương ứng [S6]:** `DONCHIAN_HIGH=55`, `DONCHIAN_LOW=20`, `SL_ATR_MULT_QM03=2,0`, phí 10/20 bp, `RISK_PCT=1%`. V2 giữ đúng gốc.

**Đối chiếu khai tử trên vàng (v2) [S4 §10]:** chuỗi thua tối đa 2; P/L ròng trung bình +17,79 USD/lệnh (phí 2×); WF dương 4/6 năm. Kết luận v2: **Đạt** — không bị khai tử; bền vững nhất nhóm theo Monte Carlo. Ở v3 đối chiếu lại riêng cho dầu và BTC.

### 2.4 QM-04 — Đảo chiều ngắn hạn RSI(2) có lọc SMA(100) & trần chi phí (Trung cấp)

| Mục | Đặc tả gốc [S2] |
|---|---|
| Nguồn lợi thế | Hành vi đám đông |
| Thị trường | XAUUSD · USOIL · BTCUSD |
| Khung chuẩn | D1 (**hoặc H4 chỉ khi phí rất thấp**) |
| Tín hiệu đo được | Chỉ xét mua khi giá đóng cửa nằm **TRÊN SMA(100)** (xu hướng lớn còn tăng) **VÀ RSI(2) theo công thức Wilder rơi xuống dưới 10**. Đóng khi RSI(2) hồi lên trên 70 hoặc giá đóng dưới SMA(100) |
| Vào (Entry) | Mở vị thế ở giá mở cửa phiên tiếp theo sau cây nến kích hoạt (`weights.shift(1)`) |
| Thoát (Exit) | Thoát ở phiên kế tiếp khi **RSI(2) > 70**, hoặc cắt ngay khi giá đóng gãy SMA(100), **hoặc tối đa sau 5 phiên (time stop)** |
| Cắt lỗ & cỡ lệnh | Ngân sách tối đa **0,5% vốn/lệnh** (thấp hơn xu hướng vì đảo chiều dễ dính rủi ro đuôi khi thị trường sụp đổ); dừng lỗ cứng 2 × ATR(14) |
| Phí (1× & 2×) | **Đặc biệt nhạy với chi phí:** nếu vòng quay vượt 60×/năm mà chi phí mỗi vòng là 10 bp thì riêng chi phí đã bào mòn 6%/năm. Luôn chạy bảng độ nhạy ở **5, 10, 15, 20 bp** |
| Benchmark | Mua và giữ tài sản tương ứng, so sánh độ nhạy lợi nhuận ròng theo từng mức spread |
| Điều kiện khai tử | Loại bỏ ngay nếu **lợi nhuận kỳ vọng ròng chuyển sang âm ở mức chi phí 15 bp** hoặc **sụt giảm sâu khi thị trường xảy ra cú sập mạnh** |
| Khi nào tốt | Thị trường tăng bền vững với các nhịp rũ bỏ ngắn 2–3 ngày rồi hồi nhanh (thường thấy ở XAUUSD trong xu hướng tăng vĩ mô) |
| Khi nào CHẾT | Cú sụp đổ thật sự (crash): RSI(2) < 10 vẫn có thể giảm sâu thêm nhiều ngày liên tiếp, và tần suất vào lệnh cao khiến phí spread ăn mòn tài khoản |
| Lưu ý từng thị trường | Cùng một bộ luật RSI(2), tăng chi phí từ 2 bp lên 20 bp có thể đẩy Sharpe từ dương xuống âm nặng. **Tuyệt đối không chạy RSI(2) trần (không có bộ lọc xu hướng) trên USOIL hoặc BTCUSD** vì hai mã này có những cú rơi thẳng đứng theo tin tức. Luôn đặt thêm Time Stop (tối đa 5 ngày không hồi thì thoát) để tránh kẹt vốn trong lệnh bắt đáy sai |

**Tham số v2 tương ứng [S6]:** `RSI_PERIOD=2`, `RSI_BUY_MAX=10`, `RSI_EXIT_MIN=70`, `SMA_FILTER=100`, `MAX_HOLD_DAYS_QM04=5`, `SL_ATR_MULT_QM04=2,0`, `RISK_PCT_LOW=0,5%`. Code đã loại ở `src/eliminated/qm04_rsi2.py` [S7].

**Đối chiếu khai tử trên vàng (v2) [S7]:** phí 5 bp: +0,05% (2 lệnh); 10 bp: +0,01%; **15 bp: −0,03% (−1,5 USD/lệnh)**; 20 bp: −0,07%. Đạt đúng điều kiện khai tử trên vàng. **Quan trọng cho v3:** kết luận này chỉ có giá trị cho vàng. Dầu và BTC có biến động, tần suất tín hiệu và chi phí khác hẳn — phải chạy lại bảng độ nhạy 5/10/15/20 bp **riêng từng thị trường** rồi mới kết luận. Đặc biệt lưu ý cảnh báo của TCU: không chạy RSI(2) trần trên dầu/BTC — bộ lọc SMA(100) là bắt buộc.

### 2.5 QM-05 — Giao dịch cặp & đồng tích hợp: Vàng/Bạc · WTI/Brent · BTC/ETH (Nâng cao)

| Mục | Đặc tả gốc [S2] |
|---|---|
| Nguồn lợi thế | Cân bằng thống kê (statistical equilibrium), **không phải** hành vi đám đông |
| Thị trường (3 cặp) | **XAUUSD/XAGUSD · USOIL/UKOIL · BTCUSD/ETHUSD** |
| Khung chuẩn | H4 hoặc D1 |
| Tín hiệu đo được | Ước lượng tỷ lệ phòng hộ β trên **60% dữ liệu đầu** bằng hồi quy OLS (hoặc Rolling/Kalman): Spread `S_t = Y_t − β·X_t`. Kiểm định đồng tích hợp Engle-Granger/ADF (**p < 0,05**). Nửa chu kỳ hồi quy `Half-Life = −ln(2)/b`. Tính Z-score trên cửa sổ 60 phiên: `z_t = (S_t − mean_60) / std_60` |
| Vào (Entry) | Khi `z_t > +2,0`: **Bán Y + Mua β đơn vị X**. Khi `z_t < −2,0`: **Mua Y + Bán β đơn vị X** (áp dụng ở nến tiếp theo bằng shift(1)) |
| Thoát (Exit) | Chốt lời khi `\|z_t\| < 0,5`. Cắt lỗ cấu trúc bắt buộc khi `\|z_t\| > 4,0` **HOẶC** lệnh đã mở quá **4 lần Half-Life** mà spread không co lại |
| Cắt lỗ & cỡ lệnh | Cân bằng giá trị đô-la hai chân (**dollar-neutral**) và giới hạn tổng rủi ro cặp tối đa **0,5%–1% vốn**; kiểm tra cẩn thận quy ước contract_size của cả 2 mã trên MT5 (ví dụ XAUUSD 100 oz vs XAGUSD 5.000 oz!) |
| Phí (1× & 2×) | Phải trả spread + hoa hồng + swap trên **CẢ HAI CHÂN** cùng lúc (chi phí gấp đôi lệnh đơn). Trang không ghi con số bp cụ thể cho QM-05 — giai đoạn 2 dùng 8/16 bp mỗi chân làm mặc định và ghi rõ giả định này (xem §7) |
| Benchmark | **Tiền mặt lãi suất phi rủi ro** (vì chiến lược hướng tới trung lập thị trường, mục tiêu tương quan gần 0 với xu hướng chung) |
| Điều kiện khai tử | Dừng ngay cặp giao dịch nếu **p-value kiểm định ADF ngoài mẫu > 0,10**, **Half-Life dài quá 60 ngày** (chôn vốn), hoặc **spread phá vỡ cấu trúc** do yếu tố cơ bản mới |
| Khi nào tốt | Các cặp có nền tảng kinh tế gắn kết thật sự (dầu thô WTI vs Brent, kim loại quý Vàng vs Bạc) trong điều kiện thị trường không bị sốc địa chính trị làm đứt gãy chuỗi cung ứng |
| Khi nào CHẾT | Quan hệ lịch sử bị gãy hẳn (structural break) khiến khoảng chênh lệch giãn mãi không quay lại — ví dụ khi chỉ 1 trong 2 tài sản chịu cú sốc cung/cầu riêng biệt |
| Lưu ý từng cặp | **Tương quan cao (0,9) KHÔNG đồng nghĩa đồng tích hợp!** Hai chuỗi có thể tăng cùng chiều nhưng khoảng cách vẫn trôi xa mãi mãi — bắt buộc chạy kiểm định ADF/Engle-Granger. Chú ý chênh lệch quy ước hợp đồng trên MT5: XAUUSD thường 100 oz/lot còn XAGUSD thường 5.000 oz/lot — phải quy đổi về cùng giá trị USD trước khi chia lot hai chân. Cắt lỗ tại \|z\| > 4 hoặc quá 4 × Half-Life là áo giáp bắt buộc để tránh một cú gãy quan hệ xóa sạch thành quả cả năm |

**Tham số v2 tương ứng [S6]:** `PAIRS_BETA_TRAIN_FRAC=0,60`, `PAIRS_Z_WINDOW=60`, `PAIRS_Z_ENTRY=2,0`, `PAIRS_Z_EXIT=0,5`, `PAIRS_Z_STOP=4,0`, `PAIRS_RISK_PCT=0,0075` (giữa khoảng 0,5–1%). Code đã loại ở `src/eliminated/pairs_qm05.py` [S7].

**Đối chiếu khai tử cặp Vàng/Bạc trên dữ liệu 2021–2026 (v2) [S7]:**

| Cửa sổ kiểm chứng | ADF p-value | Beta | Half-life |
|---|---|---|---|
| Toàn kỳ (beta ước trên 60% đầu) | — | 0,640 | 317,5 ngày |
| Ngoài mẫu 2023 | 0,101 | 0,196 | — |
| Ngoài mẫu 2024 | 0,647 | 0,981 | — |
| Ngoài mẫu 2025 | 0,558 | 0,845 | — |
| Ngoài mẫu 2026 | 0,416 | 0,913 | — |

ADF p ngoài mẫu đều > 0,10, half-life gấp 5 lần ngưỡng → **vàng/bạc không đồng tích hợp trên dữ liệu 2021–2026**. Kết quả giao dịch toàn kỳ (+1,56%, 16 lệnh) không có nền tảng thống kê. **Cho v3:** cặp Vàng/Bạc cần kiểm tra lại trên dữ liệu tải mới (có thể dùng cửa sổ train/test khác, nhưng điều kiện khai tử giữ nguyên); hai cặp còn lại (WTI/Brent, BTC/ETH) **chưa từng được kiểm thử** — không có bất kỳ số liệu nào về chúng trong v2.

**Quy ước chân Y/X (cần chốt ở giai đoạn 2, xem §7):** trang gốc không ghi rõ trong mỗi cặp thì mã nào là Y (chân chính) và mã nào là X (chân phòng hộ). V2 dùng Y = XAUUSD, X = XAGUSD (spread = vàng − β·bạc). Giai đoạn 2 giữ quy ước: Y là mã đầu tiên trong tên cặp (XAUUSD, USOIL, BTCUSD), X là mã thứ hai (XAGUSD, UKOIL, ETHUSD), và ghi rõ trong báo cáo.

### 2.6 QM-06 — Danh mục 3 tài sản Risk Parity + ML Meta-Labelling (Nâng cao)

| Mục | Đặc tả gốc [S2] |
|---|---|
| Nguồn lợi thế | Phần bù rủi ro (risk premium) |
| Thị trường | XAUUSD · USOIL · BTCUSD |
| Khung chuẩn | D1 (tái cân bằng hàng quý / hàng tháng) |
| Tín hiệu đo được | **Lớp 1 (Hướng đi):** tín hiệu cơ sở từ QM-01 hoặc QM-02. **Lớp 2 (Meta-Labelling):** Logistic Regression hoặc cây nông chỉ dùng **≤ 5 đặc trưng quá khứ** (lợi suất 5/20/60 phiên, biến động 20 phiên, khoảng cách SMA50) để dự báo xác suất lệnh có lợi thế **P(lãi) > 0,55**. **Lớp 3 (Phân bổ):** giải lặp Risk Parity trên ma trận hiệp phương sai co cụm Ledoit-Wolf — mỗi tài sản đóng góp đúng 1/3 tổng rủi ro |
| Vào (Entry) | Chỉ mở vị thế khi lớp hướng đi kích hoạt **VÀ** mô hình Meta-Labelling cho xác suất vượt ngưỡng, với tỉ trọng vốn theo Risk Parity (áp dụng shift(1)) |
| Thoát (Exit) | Theo điều kiện thoát của lớp chiến lược gốc, đồng thời tự giảm tỉ trọng khi biến động thực tế tăng vọt hoặc chạm phanh Drawdown danh mục |
| Cắt lỗ & cỡ lệnh | Tái ước lượng ma trận hiệp phương sai chậm (hàng tháng hoặc hàng quý, trên **tối thiểu 2–3 năm dữ liệu**) để không chạy theo nhiễu và giảm vòng quay chi phí. Lot làm tròn xuống 0,01 như các phương pháp khác |
| Phí (1× & 2×) | Kiểm ở mức **8 bp và 16 bp**; so sánh trực tiếp bản có ML lọc vs bản gốc không ML (**ablation test**) để chắc chắn ML thực sự tạo giá trị sau phí |
| Benchmark | Danh mục **Equal Weight (1/3 mỗi mã)** và **bản chiến lược gốc chưa gắn bộ lọc ML** |
| Điều kiện khai tử | Loại bỏ lớp ML ngay nếu trên dữ liệu ngẫu nhiên (random-walk) mô hình đạt độ chính xác cao bất thường so với tỷ lệ nền (chứng tỏ bị rò rỉ dữ liệu), **hoặc** Walk-Forward ngoài mẫu kém hơn bản gốc không ML |
| Khi nào tốt | Khi kết hợp nhiều tài sản có mức biến động chênh lệch lớn (Vàng 16%/năm, Dầu 35%/năm, BTC 60%/năm) và muốn giảm mạnh biến động đường vốn thay vì đánh cược vào 1 mã duy nhất |
| Khi nào CHẾT | Dùng quá nhiều đặc trưng (ví dụ 50 chỉ báo) trên mẫu ngắn, hoặc chia tập train/test ngẫu nhiên (shuffled k-fold) làm mô hình học thuộc dữ liệu quá khứ và sụp đổ ngay khi chạy thật |
| Lưu ý từng thị trường | Trong khủng hoảng thanh khoản cực đoan, tương quan giữa Vàng, Dầu và BTC có thể đồng loạt nhảy vọt lên **0,8–0,9** — vì vậy Risk Parity vẫn **BẮT BUỘC** đi kèm Kill Switch danh mục (**−2%/ngày, −10% giảm nửa size, −20% dừng**). Bài kiểm chứng sống còn của ML: chạy toàn bộ pipeline trên dữ liệu bước ngẫu nhiên trước — nếu độ chính xác bằng tỷ lệ nền (~50%) mới được phép chạy trên dữ liệu thật. Trong thực tế, dùng ML để dự báo **BIẾN ĐỘNG ngày mai** (phục vụ chia lot) thường ổn định và hiệu quả hơn nhiều so với cố đoán hướng giá tăng/giảm |

**Tham số v2 tương ứng [S6]:** `ML_FEATURES=["ret_5", "ret_20", "ret_60", "vol_20", "dist_sma50"]`, `ML_PROB_THRESHOLD=0,55`, `ML_FORWARD_DAYS=5` (nhãn: lợi suất 5 phiên tới > 0). V2 dùng lớp 1 = tín hiệu QM-01 (không dùng QM-02 làm lớp 1) và lớp 3 suy biến thành Vol Targeting [S7]. **Lưu ý:** định nghĩa nhãn "lợi suất 5 phiên tới > 0" là lựa chọn triển khai của v2; trang gốc chỉ nói "dự báo xác suất lệnh có lợi thế P(lãi)" mà không ghi rõ nhãn — giai đoạn 2 giữ định nghĩa của v2 để so sánh được, và ghi rõ (xem §7).

**Đối chiếu khai tử trên vàng (v2) [S4 §10]:** WF @10k (v1): ML không kém hơn bản không ML (2023: +0,06% so với −1,69%; 2024 bằng nhau). Accuracy trên random-walk ~50% (test pass, không rò rỉ). Toàn kỳ @100k: +29,06%, Sharpe 1,07. Kết luận v2: **Đạt** — nhưng mẫu nhỏ (8 lệnh) và OOS 2026 âm như mọi phương pháp. Ở v3, ablation test phải chạy lại trên danh mục 3 tài sản (ML lọc trên tín hiệu nào — QM-01, QM-02 hay cả hai — là quyết định cần chốt, xem §7).

### 2.7 Quản lý vốn & phanh rủi ro chung (dùng cho mọi phương pháp, nguồn [S1][S2])

| Quy tắc | Giá trị gốc |
|---|---|
| Rủi ro mỗi lệnh | 0,5%–1% vốn (QM-04 tối đa 0,5%; QM-05 tổng rủi ro cặp 0,5%–1%) |
| Công thức lot | `lot = (vốn × risk_pct) / (khoảng cách SL × contract_size)`, làm tròn **xuống** về bội 0,01 lot; lot thô < 0,01 → **bỏ lệnh** |
| Kill Switch (phanh ngày) | Lỗ **−2%/ngày** → đóng vị thế, cấm mở lệnh mới (v2: cấm 1 phiên; QM-06: thêm −10% giảm nửa size, −20% dừng toàn bộ danh mục) |
| Giảm quy mô | Drawdown **−10%** → giảm 50% quy mô (QM-02, QM-06) |
| Tổng phơi nhiễm gộp | Tối đa **100% vốn** |
| Ví dụ tính lot chuẩn Lab (tài khoản Demo 10.000 USD, rủi ro 1% = 100 USD) [S1] | XAUUSD mua 2.650, SL 2.635 (cách 15 USD): 100/(15×100) = 0,0666 → **0,06 lot** (rủi ro dự kiến 90 USD). USOIL mua 70, SL 68,20 (cách 1,80 USD), contract_size 100: 100/180 = 0,555 → **0,55 lot** (nếu contract_size là 1.000 thì chỉ 0,05 lot). BTCUSD mua 90.000, SL 86.500 (cách 3.500 USD), 1 lot = 1 BTC: 100/3.500 = 0,0285 → **0,02 lot** (rủi ro 70 USD); nếu SL cách 12.000 USD thì lot thô 0,0083 < 0,01 → **bỏ lệnh** |
| Ghi ngưỡng dừng | Ngưỡng dừng ghi trong `reports/dieu-kien-dung.md` (Bài 18); AI bị cấm tự nới luật |

### 2.8 Bảng tóm tắt 6 phương pháp (để tra nhanh khi code)

| Mã | Thị trường gốc | Khung | Tín hiệu vào | Thoát / SL | Rủi ro/lệnh | Phí 1×/2× | Điều kiện khai tử |
|---|---|---|---|---|---|---|---|
| QM-01 | XAU·USOIL·BTC | H4/D1 | EMA20 > EMA100, vol targeting σ 12% | EMA cắt xuống; SL 2,5×ATR14 | 0,5–1% | 8/16 bp | WF Sharpe 2× < 0,3 hoặc MaxDD sâu hơn benchmark > 5 điểm % |
| QM-02 | XAU·USOIL·BTC (rổ 3) | D1, cuối tháng | mom 126 phiên > 0, tỉ trọng ∝ 1/σ | mom ≤ 0; giảm 50% khi DD −10% | (phân bổ theo tỉ trọng) | 8/16 bp | WF Sharpe < danh mục chia đều 1/3 (sau phí 2× + swap) hoặc vượt chuẩn > 15/20 chuỗi ngẫu nhiên |
| QM-03 | XAU·USOIL·BTC | H4/D1 | Close > max Close 55 phiên trước | Close < min Close 20 phiên; SL 2×ATR14 | 0,5–1% | 10/20 bp | > 12 lệnh thua liên tiếp ngoài mẫu hoặc kỳ vọng ròng/lệnh âm sau phí 2× |
| QM-04 | XAU·USOIL·BTC | D1 (H4 nếu phí rất thấp) | Close > SMA100 và RSI(2) < 10 | RSI(2) > 70; gãy SMA100; tối đa 5 phiên | Tối đa 0,5% | Độ nhạy 5/10/15/20 bp | Kỳ vọng ròng âm ở phí 15 bp hoặc sụt sâu khi thị trường sập |
| QM-05 | 3 cặp: XAU/XAG, USOIL/UKOIL, BTC/ETH | H4/D1 | \|z\| > 2 (z-score spread, cửa sổ 60) | \|z\| < 0,5; cắt khi \|z\| > 4 hoặc quá 4×half-life | 0,5–1%/cặp | Cả hai chân (xem §2.5) | ADF p ngoài mẫu > 0,10; half-life > 60 ngày; spread phá vỡ cấu trúc |
| QM-06 | XAU·USOIL·BTC | D1, tái cân bằng tháng/quý | Lớp QM-01/QM-02 VÀ P(lãi) ML > 0,55; tỉ trọng Risk Parity | Như lớp gốc; giảm tỉ trọng khi vol tăng vọt / chạm phanh DD | (theo Risk Parity) | 8/16 bp | ML chính xác cao bất thường trên random-walk, hoặc WF ngoài mẫu kém hơn bản không ML |

---

## 3. Toàn bộ chỉ số / chỉ báo có thể sử dụng trong 6 phương pháp

> Nguồn: [S2] (đặc tả từng phương pháp + Phần 2 Expected Move + Phần 3 vi cấu trúc) và [S1] (kiến trúc 7 tầng, từ điển 22 thuật ngữ). Công thức nào trang gốc không ghi chi tiết thì ghi rõ "chưa xác minh". Công thức triển khai trong v2 [S7] được ghi kèm để giai đoạn 2 đối chiếu.

### 3.1 Bảng tổng quan: chỉ báo nào dùng ở phương pháp nào

| Chỉ báo / khái niệm | QM-01 | QM-02 | QM-03 | QM-04 | QM-05 | QM-06 | Ghi chú |
|---|---|---|---|---|---|---|---|
| EMA | ✓ | – | – | – | – | ✓ (qua lớp 1) | EMA(20)/EMA(100) |
| ATR (Wilder) | ✓ SL 2,5× | (v2 mượn làm SL tính lot) | ✓ SL 2× | ✓ SL 2× | – | ✓ (qua lớp 1) | ATR(14) |
| RSI (Wilder) | – | – | – | ✓ RSI(2) | – | – | Ngưỡng < 10 vào, > 70 ra |
| SMA | – | – | – | ✓ SMA(100) lọc | – | ✓ (đặc trưng ML: khoảng cách SMA50) | SMA(50) chỉ là đặc trưng ML |
| Donchian | – | – | ✓ 55/20 | – | – | – | max/min Close nến trước |
| Momentum / TSMOM | – | ✓ 126 phiên | – | – | – | ✓ (qua lớp 1 nếu dùng QM-02) | mom = P_t/P_{t-126} − 1 |
| Biến động thực tế (realized vol) | ✓ σ_30, mục tiêu 12%/năm | ✓ σ_30 cho tỉ trọng 1/σ | – | – | – | ✓ (đặc trưng ML vol_20; Risk Parity dùng hiệp phương sai) | Xem §3.2 |
| Z-score (spread) | – | – | – | – | ✓ cửa sổ 60 | – | z = (S − mean_60)/std_60 |
| Half-life | – | – | – | – | ✓ | – | −ln(2)/b; ngưỡng khai tử 60 ngày |
| Beta hồi quy (OLS / Rolling / Kalman) | – | – | – | – | ✓ | – | Ước trên 60% dữ liệu đầu |
| ML Meta-Labelling | – | – | – | – | – | ✓ | LogReg hoặc cây nông, ≤ 5 đặc trưng, P > 0,55 |
| Risk Parity + Ledoit-Wolf | – | – | – | – | – | ✓ | Mỗi tài sản 1/3 tổng rủi ro |
| Kiểm định ADF / Engle-Granger | – | – | – | – | ✓ | – | p < 0,05 trong mẫu; khai tử khi p ngoài mẫu > 0,10 |
| Test dữ liệu ngẫu nhiên (random-walk) | ✓ (khung chung) | ✓ (khai tử > 15/20) | ✓ (khung chung) | – | – | ✓ (khai tử ML) | Xem §3.2 |
| Expected Move (IV: GVZ/OVX) | ✓ (quy tắc SL) | – | – | – | – | – | Giá × IV × √(d/365) |
| Sharpe / PSR / MaxDD | ✓ (khai tử) | ✓ (khai tử) | ✓ (so sánh) | ✓ (độ nhạy) | – | ✓ (khai tử) | Xem §3.2 |
| FRED / FOMC / CPI / EIA (vĩ mô) | Bối cảnh | Bối cảnh | Bối cảnh | Bối cảnh | – | – | Tầng 01, không phải tín hiệu vào/ra |
| Inverse-Vol Weighting | – | ✓ | – | – | – | (Risk Parity thay thế) | w ∝ 1/σ |
| Volatility Targeting | ✓ | – | – | – | – | ✓ (bản 1 tài sản v2) | min(1; σ_mục tiêu/σ_thực) |
| Implementation Shortfall | Khung chung | Khung chung | Khung chung | Khung chung | Khung chung | Khung chung | Backtest − Demo |
| Tác động giá căn bậc hai | Khung chung | Khung chung | ✓ (cộng 1–2 spread) | – | – | – | Impact ∝ √(Q/V) |

### 3.2 Từng chỉ báo: công thức, tham số, ý nghĩa

**EMA — Exponential Moving Average (QM-01, QM-06 qua lớp 1).**
Công thức: `EMA_t = α·P_t + (1−α)·EMA_{t−1}`, với `α = 2/(n+1)`; n = 20 (nhanh) và 100 (chậm), tính trên giá đóng cửa nến đã hoàn thành. V2 dùng `pandas ewm(span=n, adjust=False)` [S7]. Ý nghĩa: EMA(20) > EMA(100) nghĩa là xu hướng trung hạn đang tăng; tín hiệu chỉ là nhị phân giữ/đứng ngoài, không có vị thế short theo đặc tả gốc.

**ATR — Average True Range, công thức Wilder (QM-01, QM-03, QM-04; QM-02 mượn ở v2).**
`TR = max(H−L, |H−C_prev|, |L−C_prev|)`; ATR là trung bình trơn Wilder của TR với `α = 1/n`, n = 14. V2: `tr.ewm(alpha=1/14, adjust=False).mean()` [S7]. Ý nghĩa: đo biến động thực tế gồm cả gap; dùng làm thước đo khoảng cách SL (2,5× cho QM-01, 2× cho QM-03/QM-04). TCU cảnh báo riêng cho USOIL: không dùng SL quá sát dưới 1,5 × ATR vì hay gap đầu tuần [S2].

**RSI — Relative Strength Index, công thức Wilder (QM-04).**
`RS = avg_gain / avg_loss` (trung bình lãi/lỗ làm trơn Wilder, α = 1/n, n = 2); `RSI = 100 − 100/(1+RS)`. Trường hợp biên: không có phiên lỗ nào → RSI = 100; không có phiên lãi nào → RSI = 0 (v2 xử lý như vậy [S7]). Tham số: chu kỳ 2 (cực ngắn, cực nhạy); vào khi RSI(2) < 10, ra khi RSI(2) > 70. Ý nghĩa: bắt nhịp hồi kỹ thuật sau cú giảm hoảng loạn 2–3 ngày trong xu hướng tăng lớn; **không** dùng trần (không lọc SMA100) trên dầu/BTC vì hai mã này có cú rơi thẳng đứng theo tin [S2].

**SMA — Simple Moving Average (QM-04 lọc SMA(100); QM-06 đặc trưng ML "khoảng cách SMA50").**
`SMA(n) = trung bình giá đóng n phiên gần nhất`. SMA(100) là bộ lọc xu hướng lớn của QM-04 (chỉ mua khi Close > SMA100). "Khoảng cách SMA50" trong ML QM-06 là độ lệch của giá so với SMA(50) — **định nghĩa chính xác (chênh lệch tuyệt đối, tương đối hay chuẩn hoá) không ghi trên trang gốc: chưa xác minh**; v2 triển khai ra sao cần đọc `src/ml_filter.py` khi tới giai đoạn 2 (tài liệu này không khẳng định thay).

**Donchian — Kênh Donchian (QM-03).**
`H_55 = max(Close, 55 nến trước).shift(1)`; `L_20 = min(Close, 20 nến trước).shift(1)`. V2: `close.shift(1).rolling(55).max()` [S7]. Ý nghĩa: phá vỡ đỉnh 55 phiên = sóng mới sau giai đoạn nén; thoát khi đóng dưới đáy 20 phiên. Bắt buộc chờ nến đóng cửa (không vào giữa nến) để lọc râu quét giả.

**Momentum / TSMOM — Time-Series Momentum (QM-02; QM-06 qua lớp 1 nếu dùng QM-02).**
`mom_i = P_t / P_{t-126} − 1` (lợi suất ~6 tháng giao dịch). Trang gốc cũng nhắc "lợi suất 6 tháng (hoặc 12 tháng)" nhưng công thức cho sẵn chỉ dùng 126 phiên [S2]; **biến thể 12 tháng (252 phiên) không có đặc tả riêng: chưa xác minh có phải là lựa chọn chính thức hay chỉ là gợi ý** — giai đoạn 2 mặc định dùng 126 như v2, có thể đo độ nhạy 252 nhưng không đổi mặc định nếu chưa có căn cứ. Ý nghĩa: chỉ giữ tài sản có momentum dương; cả 3 âm thì giữ 100% tiền mặt.

**Biến động thực tế — Realized Volatility (QM-01, QM-02, QM-06).**
`σ_30 = độ lệch chuẩn lợi suất ngày trong 30 phiên gần nhất`, năm hoá bằng cách nhân `√252` (v2 [S7]) — riêng BTC, TCU nêu rõ **dùng 365 ngày khi quy đổi biến động năm** [S2]. Dùng trong: (a) QM-01: hệ số co giãn `min(1; 12%/σ_30)`; (b) QM-02: tỉ trọng `w_i ∝ 1/σ_i`; (c) QM-06: đặc trưng ML `vol_20` (biến động 20 phiên) và ma trận hiệp phương sai cho Risk Parity. Biến động năm tham chiếu trên trang [S2]: Vàng ~16%/năm, Dầu ~35%/năm, BTC ~60%/năm. Ví dụ Inverse-Vol của TCU: nếu σ năm là 15%/30%/60% thì tỉ trọng xấp xỉ 57% Vàng, 29% Dầu, 14% BTC (thay vì chia đều 33%) [S1].

**Z-score của spread (QM-05).**
`z_t = (S_t − mean_60) / std_60`, với `S_t = Y_t − β·X_t`, cửa sổ 60 phiên. Ngưỡng: vào |z| > 2; chốt |z| < 0,5; cắt lỗ |z| > 4. Ý nghĩa: đo spread đang giãn rộng bất thường bao nhiêu độ lệch chuẩn so với trung bình 60 phiên gần nhất.

**Half-life (QM-05).**
`Half-Life = −ln(2)/b`, trong đó b là hệ số hồi quy AR(1) của spread (hệ số mean-reversion; b âm). Ý nghĩa: số phiên kỳ vọng để spread co lại một nửa khoảng cách về trung bình. Ngưỡng khai tử: > 60 ngày ("chôn vốn"). Trên vàng/bạc v2 đo được 317,5 ngày [S7]. **Cách ước lượng b chi tiết (hồi quy spread_t trên spread_{t−1} có chặn hay không, dùng log giá hay giá tuyệt đối) không ghi chi tiết trên trang gốc: chưa xác minh** — v2 dùng cách làm trong `src/eliminated/pairs_qm05.py`, giai đoạn 2 đọc lại code đó thay vì đoán.

**Beta hồi quy — Hedge Ratio (QM-05).**
β ước lượng bằng hồi quy OLS của Y theo X trên **60% dữ liệu đầu**; trang gốc nêu thêm hai phương pháp thay thế là Rolling và Kalman nhưng **không cho tham số (cửa sổ rolling bao nhiêu, tham số Kalman ra sao): chưa xác minh** [S2]. Ý nghĩa: số đơn vị X cần mua/bán để phòng hộ 1 đơn vị Y, giữ cặp dollar-neutral. Lưu ý của TCU: tương quan cao (0,9) không đồng nghĩa đồng tích hợp — bắt buộc kiểm định ADF/Engle-Granger.

**ML Meta-Labelling (QM-06).**
Mô hình: Logistic Regression hoặc cây nông (shallow tree); tối đa **5 đặc trưng quá khứ**: lợi suất 5/20/60 phiên, biến động 20 phiên, khoảng cách SMA50. Ngưỡng: chỉ mở lệnh khi `P(lãi) > 0,55`. Kiểm định: Purged & Embargoed (không rò rỉ tương lai; **không dùng shuffled k-fold**), chạy pipeline trên dữ liệu random-walk trước (accuracy phải ≈ tỷ lệ nền ~50% mới được chạy dữ liệu thật), ablation test so với bản không ML. Vai trò theo TCU: ML chỉ là **bộ lọc**, không phải bộ dự đoán giá; "dùng ML để dự báo BIẾN ĐỘNG ngày mai (phục vụ chia lot) thường ổn định và hiệu quả hơn nhiều so với cố đoán hướng giá" [S2]. **Định nghĩa nhãn "lãi" không ghi rõ trên trang gốc: chưa xác minh** — v2 dùng nhãn "lợi suất 5 phiên tới > 0" [S6]; giai đoạn 2 giữ nguyên để so sánh được với v2.

**Risk Parity + Ledoit-Wolf (QM-06).**
Giải lặp Risk Parity trên ma trận hiệp phương sai **co cụm Ledoit-Wolf** (shrinkage) sao cho mỗi tài sản đóng góp đúng 1/3 tổng rủi ro danh mục. Tái ước lượng chậm (hàng tháng/quý, tối thiểu 2–3 năm dữ liệu). **Thuật toán lặp cụ thể (công thức cập nhật, điều kiện dừng) không ghi trên trang gốc: chưa xác minh** — giai đoạn 2 dùng thuật toán Risk Parity chuẩn (ví dụ lặp theo Spinu / Griveau-Billion) và ghi rõ lựa chọn, kèm test kiểm chứng tổng đóng góp rủi ro ≈ 1/3 mỗi tài sản.

**Kiểm định ADF / Engle-Granger (QM-05).**
Kiểm định tính dừng của spread (đồng tích hợp): trong mẫu yêu cầu p < 0,05; khai tử khi p-value ADF ngoài mẫu > 0,10. V2 dùng `statsmodels` [S5]. Ý nghĩa: spread phải hồi quy về trung bình thì giao dịch cặp mới có nền tảng thống kê.

**Test dữ liệu ngẫu nhiên — Random-Data Test (khung chung + QM-02/QM-06).**
Chạy toàn bộ pipeline trên chuỗi dữ liệu ngẫu nhiên (random-walk / xáo thứ tự phiên): (a) QM-02: khai tử nếu vượt benchmark trên > 15/20 chuỗi ngẫu nhiên (dấu hiệu code lỗi); (b) QM-06: loại lớp ML nếu accuracy trên random-walk cao bất thường so với tỷ lệ nền; (c) khung chung: test xáo thứ tự phiên và test cắt dữ liệu (chạy tới ngày d thì dòng cuối phải trùng dòng d của bản chạy toàn bộ) [S1]. V2 đã có test ML trên random-walk cho accuracy ~50% [S4].

**Expected Move — Biên độ kỳ vọng từ biến động ngầm định (Phần 2, [S2]).**
Công thức: `Expected Move (1σ, d ngày) = Giá × IV × √(d/365)`, với IV là GVZ (vàng), OVX (dầu) hoặc biến động BTC tự nhập/HV30. Ví dụ TCU: XAUUSD 2.650 USD, GVZ 18%, 7 ngày → ±66,1 USD (vùng 2.583,94–2.716,06; ±2σ: 2.517,89–2.782,11). Quy tắc: **SL hẹp hơn 0,25× biên độ này "rất dễ bị nhiễu quét"**; khi GVZ vọt trên 22–25% thì nới SL hoặc giảm lot. Nguồn IV: GVZ tra miễn phí trên FRED mã GVZCLS hoặc Cboe; OVX cho dầu. Ý nghĩa: kiểm tra SL có hợp lý so với biên độ thị trường định giá trước tuần tin CPI/FOMC/EIA hay không; không phải tín hiệu vào/ra.

**Sharpe Ratio / PSR — Probabilistic Sharpe Ratio (khung chung).**
Sharpe = lợi suất vượt trội trung bình / độ lệch chuẩn lợi suất. TCU cảnh báo: **"Sharpe > 2 trên nến ngày phải nghi có bug!"**; PSR đo xác suất Sharpe đó là thật chứ không phải ăn may, PSR > 0,95 sau khi trừ số lần thử mới đáng tin [S1]. **Công thức PSR cụ thể không ghi trên trang gốc: chưa xác minh** — giai đoạn 2 dùng công thức chuẩn (Bailey & López de Prado) và ghi rõ nguồn công thức.

**MaxDD — Maximum Drawdown (khung chung).**
Mức sụt giảm tối đa từ đỉnh tài khoản xuống đáy gần nhất. Ví dụ TCU: tài khoản từ 10.000 lên đỉnh 12.000 rồi tụt về 9.600 → MaxDD −20% [S1]. Dùng trong điều kiện khai tử QM-01 (sâu hơn benchmark quá 5 điểm %) và phanh danh mục QM-06 (−10% giảm nửa size, −20% dừng).

**Kelly rút gọn — Fractional Kelly Criterion (chỉ trong từ điển, [S1]).**
Kelly cho mức đặt cược "trần tối đa" để vốn tăng nhanh nhất về lý thuyết; chuyên nghiệp chỉ dùng tối đa nửa Kelly hoặc 1/4 Kelly; dùng gấp đôi Kelly kéo tăng trưởng dài hạn về 0. **Kelly KHÔNG xuất hiện trong đặc tả QM-01..QM-06** — chỉ là công cụ trong "Trung tâm Định lượng" / từ điển; giai đoạn 2 không đưa Kelly vào định cỡ vị thế của v3 trừ khi có quyết định riêng ghi rõ.

**Risk of Ruin (chỉ trong từ điển, [S1]).**
Xác suất mất sạch vốn trước khi lợi thế kịp phát huy. Ví dụ TCU: mỗi lệnh thắng 55%, thắng/thua cố định; đặt cược 20% vốn/lệnh (5 "mạng") → xác suất cháy ≈ (0,45/0,55)^5 ≈ 37%; đặt 1% vốn (100 "mạng") → ≈ 2 phần tỷ. Dùng để lý giải vì sao rủi ro 0,5–1%/lệnh; không phải chỉ báo giao dịch.

**Inverse-Volatility Weighting (QM-02; QM-06 dùng Risk Parity thay thế).**
Tỉ trọng `w_i ∝ 1/σ_i`, chuẩn hoá tổng bằng 1. Ý nghĩa: tài sản biến động thấp được chia tiền nhiều hơn nhưng đóng góp rủi ro cân bằng. Ví dụ TCU: BTC biến động cao gấp 3,5 lần XAUUSD nên công thức tự giảm tỉ trọng BTC [S1].

**Volatility Targeting (QM-01; QM-06 bản 1 tài sản v2).**
Hệ số `min(1; σ_mục tiêu/σ_thực)` nhân vào tỉ trọng/vị thế; σ_mục tiêu QM-01 = 12%/năm (trang cũng nhắc ví dụ mục tiêu 10%/năm trong từ điển [S1] — **giá trị 12% là của QM-01, 10% chỉ là ví dụ minh hoạ trong từ điển, không phải tham số thứ hai**). Ý nghĩa: giữ rủi ro mỗi ngày đều đặn thay vì bị giật mạnh lúc có tin.

**Implementation Shortfall (khung chung, [S2] Phần 3).**
`Shortfall = Lợi suất Backtest − Lợi suất Demo` (cùng ngày, cùng quy tắc). Ví dụ số TCU: backtest tháng 10 XAUUSD +3,2%, demo cùng tháng +1,1% → Shortfall = 2,1% (đây là ví dụ minh hoạ, không phải kết quả thật [S3]). Quy tắc: chưa được nâng quy mô nếu chưa chạy tối thiểu 1–3 tháng Demo và giải thích rõ 5 ngày chênh lớn nhất.

**Tác động giá căn bậc hai — Square-Root Market Impact (Phần 3, [S2]).**
`Impact ≈ Y × σ_ngày × √(Q/V)` ⇒ tổng tiền trượt giá tăng theo `Q^1,5` (lệnh lớn gấp 2 thì chi phí tác động tăng 2,8 lần). Ý nghĩa: tài khoản nhỏ ra vào nhẹ nhàng hơn quỹ lớn; tránh lệnh Market lớn lúc chuyển ngày máy chủ (04:00–06:00 VN) và cuối tuần thanh khoản mỏng của BTC.

**IV Skew — Độ lệch biến động ngầm định (Phần 3, [S2]).**
Put phòng vệ thường đắt hơn Call cùng khoảng cách → thị trường có "đuôi dày" (cú rơi bất ngờ mạnh và nhanh hơn phân phối chuẩn). Dùng để nhận diện rủi ro sập bất ngờ; không có công thức/ngưỡng số trên trang — chỉ là nguyên lý định tính.

**Chi phí khớp lệnh tổng (Phần 3, [S2]).**
`Chi phí tổng = (1/2) × Spread + Hoa hồng + Tác động giá + Độ trễ khớp lệnh`. Ví dụ TCU: XAUUSD Bid 2.649,80 / Ask 2.650,20 (spread 0,40 USD); mua Market 0,10 lot tốn ngay 0,20 USD/oz = 2 USD (nửa spread); trượt thêm 0,30 USD khi ra tin NFP thì tổng chi phí đầu vào tăng lên 5 USD. Quy tắc: ghi lại giá Mid lúc phát tín hiệu và giá khớp thật trên MT5 Demo để đo độ trượt trung bình (bps) rồi nạp ngược vào backtest.

**Nguồn vĩ mô — FRED / Lịch kinh tế (Tầng 01, [S1][S2]).**
- FRED: DGS10 (lợi suất trái phiếu Mỹ 10 năm), FEDFUNDS, WALCL (bảng cân đối Fed), GVZCLS (chỉ số biến động vàng GVZ). TCU dùng FRED MCP; FRED miễn phí cho học tập/cá nhân [S3].
- Lịch: FOMC (quyết định lãi suất + họp báo Chủ tịch Fed), CPI Mỹ (20:30 giờ VN mùa đông / 19:30 mùa hè), NFP (tối thứ Sáu đầu tiên mỗi tháng), EIA tồn kho dầu (tối thứ Tư 21:30–22:30 VN), OPEC+, PMI Mỹ/Trung Quốc, dòng tiền ETF Bitcoin giao ngay (sau khi thị trường Mỹ đóng cửa).
- Vai trò: nghiên cứu bối cảnh và bộ lọc tin (tránh giao dịch quanh tin đỏ), **không** phải tín hiệu vào/ra của bất kỳ QM nào; trang gốc không có phân tích sentiment hay on-chain có hệ thống [S3 §2.2].
- **Kiểm định t-stat:** chỉ xuất hiện trong dòng link "Trung tâm Định lượng, 4 Máy tính Stress-Test & 42 Công thức… kiểm định t-stat" trên trang tổng quan [S1] — nội dung chưa đọc, **chưa xác minh** công thức hay ngưỡng nào; không đưa vào đặc tả v3.

## 4. Khác biệt giữa bản gốc 3 thị trường và bản thích ứng 1 tài sản (vàng)

> Nguồn: [S2] (đặc tả gốc) đối chiếu [S4][S5][S7] (triển khai v2). Đây là phần quan trọng nhất để hiểu vì sao kết quả v2 **không** tương đương bản gốc — đặc biệt là kết luận về QM-02.

### 4.1 QM-02: từ rổ 3 tài sản thành momentum 1 tài sản — mất mát lớn nhất

| Khía cạnh | Bản gốc TCU [S2] | Bản thích ứng v2 [S7] | Cái gì đã mất, ảnh hưởng thế nào |
|---|---|---|---|
| Vũ trụ tài sản | 3 mã: XAUUSD, USOIL, BTCUSD | Chỉ vàng | Mất hoàn toàn khả năng xoay vòng giữa các lớp tài sản — đúng lúc 1 mã yếu thì 2 mã còn lại có thể mạnh (ví dụ TCU: "năm Dầu giảm sâu nhưng Vàng tăng mạnh") |
| Tỉ trọng | `w_i ∝ 1[mom_i > 0] / σ_i`, chuẩn hoá tổng = 1 | Không có tỉ trọng — chỉ nhị phân giữ vàng / tiền mặt | Mất cơ chế Inverse-Vol: không còn chuyện "Vàng biến động thấp được chia nhiều hơn BTC"; không còn khái niệm cân bằng đóng góp rủi ro |
| Trạng thái đứng ngoài | Chỉ khi **cả 3** mã cùng âm mới giữ 100% tiền mặt | Vàng âm là đứng ngoài 100% | Bản 1 tài sản đứng ngoài thường xuyên hơn nhiều: xác suất 1 mã âm >> xác suất cả 3 mã cùng âm. Hệ thống bỏ lỡ mọi giai đoạn vàng yếu nhưng dầu/BTC mạnh |
| Benchmark | Danh mục chia đều 1/3 tái cân bằng cuối tháng | So với mua-giữ vàng (REPORT v2) | Điều kiện khai tử gốc ("Sharpe thấp hơn danh mục chia đều 1/3") **không thể đối chiếu** ở v2 — kết luận "QM-02 yếu, cân nhắc khai tử" của v2 [S4 §10] so với benchmark sai, nên **không chuyển thẳng sang v3** |
| Bằng chứng đo được | — | Vốn 10.000 USD: 7 lệnh, Sharpe 1,05; vốn 100.000 USD: 21 lệnh, Sharpe 0,61, MaxDD −8,24%, MC P(MaxDD < −10%) = 26,2%, lỗ ở trượt giá 10 USD/oz (−5,1%) [S4] | Kết quả v1 "tốt nhất" hoá ra là ảo giác của lot tối thiểu lọc bỏ 14/21 lệnh. Nhưng ngay cả kết quả v2 "yếu nhất" cũng là kết quả của **bản 1 tài sản**, không phải của phương pháp gốc — v3 phải đo lại từ đầu trên rổ 3 tài sản rồi mới kết luận |

### 4.2 QM-06: từ Risk Parity 3 tài sản thành QM-01 + lọc ML + Vol Targeting

| Khía cạnh | Bản gốc TCU [S2] | Bản thích ứng v2 [S7] | Cái gì đã mất, ảnh hưởng thế nào |
|---|---|---|---|
| Lớp 3 (phân bổ) | Risk Parity: mỗi tài sản đóng góp đúng 1/3 tổng rủi ro, giải lặp trên ma trận hiệp phương sai Ledoit-Wolf | Vol Targeting 1 tài sản (`vol_factor = min(1; 12%/σ_30)`) | Mất toàn bộ lớp hiệp phương sai: không đo được tương quan Vàng–Dầu–BTC, không kiểm chứng được hành vi khi tương quan vọt lên 0,8–0,9 trong khủng hoảng (đúng điểm TCU cảnh báo bắt buộc kèm Kill Switch) |
| Lớp 1 (hướng đi) | Tín hiệu từ QM-01 **hoặc** QM-02 | Chỉ QM-01 | Chưa kiểm chứng phương án lớp 1 = QM-02 (rổ momentum) — v3 cần chốt chọn QM-01, QM-02 hay cả hai (xem §7) |
| Lớp 2 (ML) | Giữ nguyên (≤ 5 đặc trưng, P > 0,55) | Giữ nguyên (Logistic Regression, expanding window) | Đây là phần duy nhất của QM-06 được giữ nguyên vẹn — nhưng ML lọc trên tín hiệu 1 tài sản thì số lệnh ít (8 lệnh toàn kỳ), không đủ mẫu để kết luận ML có ích |
| Benchmark | Equal Weight 1/3 + bản gốc không ML | Bản không ML trên vàng | Benchmark Equal Weight không tồn tại ở bản 1 tài sản; ablation test v2 (có ML 6 lệnh +19,99% vs không ML 11 lệnh +17,35% @10k) chỉ đo được trên vàng |
| Phanh danh mục | Kill Switch −2%/ngày, −10% giảm nửa size, −20% dừng | `halve_on_dd=True` (engine v2) | Phanh −20% dừng toàn bộ danh mục chưa có ý nghĩa ở bản 1 tài sản vì không có danh mục; v3 khôi phục ở cấp danh mục 3 tài sản |

### 4.3 QM-05: từ 3 cặp thành 1 cặp — 2/3 phương pháp chưa từng được kiểm thử

| Khía cạnh | Bản gốc TCU [S2] | Bản v2 [S7] | Cái gì đã mất |
|---|---|---|---|
| Cặp giao dịch | Vàng/Bạc, WTI/Brent, BTC/ETH | Chỉ Vàng/Bạc | Hai cặp WTI/Brent và BTC/ETH **chưa có bất kỳ số liệu nào**: không biết ADF p-value, half-life, beta, hay P/L. Cặp WTI/Brent về lý thuyết là cặp gắn kết nhất (cùng là dầu thô, chênh lệch chủ yếu do vận chuyển/lưu kho) nhưng chưa được kiểm chứng |
| Kết luận loại | Theo từng cặp (ADF p ngoài mẫu > 0,10 hoặc half-life > 60 ngày) | Cặp Vàng/Bạc bị loại (ADF p 0,101–0,647; half-life 317,5 ngày) | Việc loại cặp Vàng/Bạc **không** loại QM-05: ở v3 mỗi cặp đối chiếu điều kiện khai tử riêng; một cặp chết không giết hai cặp còn lại |
| Rủi ro cặp | 0,5–1% vốn/cặp | 0,75%/cặp (giữa khoảng) | Ở v3 cần quy tắc tổng rủi ro khi chạy nhiều cặp cùng lúc (cộng dồn hay giới hạn tổng?) — trang gốc không ghi: **chưa xác minh**, xem §7 |

### 4.4 QM-01, QM-03, QM-04: ít mất mát hơn, nhưng benchmark và dữ liệu vẫn lệch

- **QM-01:** tín hiệu và SL giữ nguyên trên vàng. Mất mát: benchmark gốc là "mua và giữ đều 3 mã" — v2 so với mua-giữ vàng; điều kiện khai tử "MaxDD sâu hơn benchmark quá 5 điểm %" vì thế cũng lệch (benchmark 3 mã có MaxDD khác hẳn mua-giữ vàng −33,9%). Ngoài ra σ_mục tiêu 12%/năm: với vàng (σ ~16%) thì hệ số co giãn thường ~0,75; với dầu (σ ~35%) và BTC (σ ~60%) cùng mục tiêu 12% thì hệ số sẽ thường xuyên ~0,34 và ~0,20 — vị thế nhỏ hơn nhiều. Trang gốc ghi σ_mục tiêu = 12%/năm trong đặc tả QM-01 mà **không phân biệt theo thị trường: chưa xác minh** liệu TCU có ý dùng 12% chung cho cả 3 mã hay mỗi mã một mục tiêu riêng — v3 giữ 12% chung theo đúng chữ trên trang, đo độ nhạy, và ghi rõ quyết định này.
- **QM-03:** tín hiệu, SL, phí 10/20 bp giữ nguyên trên vàng. Mất mát: chưa kiểm chứng trên dầu (gap đầu tuần, SL không dưới 1,5×ATR) và BTC (quét thanh khoản, râu giả). Đây là phương pháp bền vững nhất trên vàng (MC P(lỗ) 4,6% [S4]) nên v3 kỳ vọng nó là ứng viên chạy được trên cả 3 thị trường — nhưng đó chỉ là kỳ vọng, chưa có số liệu.
- **QM-04:** tín hiệu, lọc SMA100, time stop 5 phiên giữ nguyên trên vàng. Mất mát: chưa kiểm chứng trên dầu/BTC — đúng hai thị trường TCU cảnh báo "tuyệt đối không chạy RSI(2) trần" và "cú rơi thẳng đứng theo tin". Kết luận loại trên vàng (âm ở phí 15 bp) **không áp dụng** cho dầu/BTC.

### 4.5 Những khác biệt về dữ liệu và vận hành (khung chung)

| Khía cạnh | Bản gốc TCU [S1] | Bản v2 | Ảnh hưởng / việc cần làm ở v3 |
|---|---|---|---|
| Lịch giao dịch | Vàng/Dầu T2–T6; BTC 24/7; ghép D1 theo ngày làm việc chung, lợi suất cuối tuần BTC dồn vào thứ Hai, bỏ nến Chủ Nhật ngắn | Chỉ vàng, lịch T2–T6 | V3 phải implement quy tắc ghép lịch: ngày chốt cuối tháng QM-02 = ngày giao dịch cuối cùng của thị trường truyền thống; đo lệch giờ máy chủ so với UTC và ghi vào config kèm ngày đo (Bài 14) |
| Nguồn dữ liệu | CSV nến MT5 Demo (XAUUSD, USOIL, BTCUSD) | yfinance GC=F (proxy futures) | Xem §8.4 — v3 chuyển sang dữ liệu spot MT5 Demo (đã được ủy quyền) và đối chiếu với proxy |
| Swap | Cộng swap thật đo từ tài khoản demo | Chưa mô hình hoá | Xem §8.3 — ảnh hưởng lớn nhất tới QM-02/QM-06 (giữ vị thế theo tháng) |
| Phí | 8/16 bp (QM-03: 10/20 bp) + swap + trượt giá | 8/16 bp + trượt giá 2 bp, chưa có swap | Phí bp là xấp xỉ; phí thật thay đổi theo giờ và broker (xem §8.3) |
| Tương quan khủng hoảng | Tương quan Vàng–Dầu–BTC có thể vọt 0,8–0,9 | Không đo được (1 tài sản) | V3 đo ma trận tương quan lăn (rolling) và stress test khi tương quan tăng vọt |
| Đa dạng hoá giữa phương pháp | QM-01/QM-02/QM-06 là 3 lớp khác nhau trên rổ 3 tài sản | Trên vàng, QM-01/QM-02/QM-06 trùng lệnh ở 2024–2026 (cùng 1 lệnh +10,0% năm 2025) — đa dạng hoá gần như không có [S4 §5] | V3 đo tương quan lợi suất giữa các phương pháp trên từng thị trường và ở cấp danh mục |

---

## 5. Bảng khả năng áp dụng: phương pháp nào cho thị trường nào, và vì sao

> Căn cứ: đặc tả gốc [S2] (thị trường ghi trong từng phương pháp) + kết quả v2 [S4][S7]. "Áp dụng được" ở đây nghĩa là **đặc tả gốc cho phép và cần kiểm thử ở v3** — không có nghĩa là đã chứng minh sinh lời.

| Phương pháp | XAUUSD (Vàng) | USOIL (Dầu WTI) | BTCUSD | Cặp liên quan (QM-05) | Vì sao / lưu ý |
|---|---|---|---|---|---|
| QM-01 | ✓ Áp dụng | ✓ Áp dụng | ✓ Áp dụng | — | Đặc tả gốc ghi cả 3 thị trường, khung H4/D1. Lưu ý: BTC dùng 365 ngày khi năm hoá vol; dầu chú ý EIA + rollover; vàng tránh 04:00–06:00 VN. Kết quả vàng v2: +20,86%, Sharpe 0,83 @100k; khai tử chưa rõ ràng (chỉ 2/6 năm WF đạt) |
| QM-02 | ✓ Áp dụng (rổ) | ✓ Áp dụng (rổ) | ✓ Áp dụng (rổ) | — | Phương pháp rổ — **không có ý nghĩa khi xét từng thị trường riêng lẻ**. Áp dụng = chạy trên cả 3 mã cùng lúc, benchmark chia đều 1/3. Lưu ý: chốt cuối tháng theo ngày giao dịch truyền thống; swap là chi phí lớn nhất (giữ theo tháng) |
| QM-03 | ✓ Áp dụng | ✓ Áp dụng | ✓ Áp dụng | — | Đặc tả gốc ghi cả 3 thị trường. Dầu: SL không dưới 1,5×ATR vì hay gap đầu tuần; BTC/Vàng: chờ nến đóng để lọc râu quét giả; phí cao hơn (10/20 bp) + cộng 1–2 spread trượt giá. Kết quả vàng v2 tốt nhất về độ bền (MC P(lỗ) 4,6%) |
| QM-04 | ✗ Đã loại **trên vàng** | ✓ Cần kiểm thử lại | ✓ Cần kiểm thử lại | — | Đặc tả gốc ghi cả 3 thị trường, khung D1 (H4 chỉ khi phí rất thấp). Việc loại trên vàng (âm ở phí 15 bp, chỉ 2 lệnh/6 năm) **không** suy ra loại trên dầu/BTC. Cảnh báo TCU: tuyệt đối không chạy RSI(2) trần trên dầu/BTC; bộ lọc SMA100 bắt buộc; chạy bảng độ nhạy 5/10/15/20 bp riêng từng thị trường |
| QM-05 | ✓ (cặp Vàng/Bạc) | ✓ (cặp WTI/Brent) | ✓ (cặp BTC/ETH) | XAU/XAG · USOIL/UKOIL · BTC/ETH | Mỗi cặp là một đơn vị kiểm thử độc lập với điều kiện khai tử riêng. Vàng/Bạc: đã loại trên dữ liệu 2021–2026 (ADF p > 0,10, half-life 317,5 ngày) — v3 kiểm tra lại trên dữ liệu mới. WTI/Brent: chưa từng kiểm thử, về lý thuyết gắn kết nhất. BTC/ETH: chưa từng kiểm thử; hai tài sản crypto cùng chịu dòng tiền ETF/rủi ro chung nhưng quan hệ có thể gãy khi một bên có sốc riêng (nâng cấp mạng, ETF riêng) |
| QM-06 | ✓ Áp dụng (rổ) | ✓ Áp dụng (rổ) | ✓ Áp dụng (rổ) | — | Phương pháp danh mục — **không có ý nghĩa khi xét từng thị trường riêng lẻ**. Áp dụng = Risk Parity 3 tài sản + ML lọc. Yêu cầu tối thiểu 2–3 năm dữ liệu để ước lượng hiệp phương sai; ablation test bắt buộc; Kill Switch danh mục −2%/−10%/−20% |

**Kết luận bảng:** cả 6 phương pháp đều áp dụng được cho cả 3 thị trường ở cấp đặc tả (QM-02/QM-06 ở cấp rổ, QM-05 ở cấp cặp). Không có phương pháp nào bị đặc tả gốc cấm trên thị trường nào. Điểm khác biệt duy nhất: QM-04 trên vàng đã bị khai tử bằng số liệu; QM-05 cặp Vàng/Bạc đã bị khai tử bằng số liệu; còn lại đều là "chưa kiểm thử", không phải "không áp dụng được".

---

## 6. Danh sách kiểm chứng cần làm ở giai đoạn xây dựng

### 6.1 Dữ liệu cần tải

| Thị trường / cặp | Ticker yfinance (proxy, dùng trước khi có dữ liệu MT5 spot) | Ghi chú |
|---|---|---|
| XAUUSD (vàng) | `GC=F` (COMEX gold futures, đã có: 1.486 nến, 04/01/2021 → 27/11/2026 [S4]) | Proxy; xem §8.4 để thay bằng spot MT5 |
| XAGUSD (bạc, chân QM-05) | `SI=F` (đã có: 1.485 nến cùng kỳ [S5]) | Proxy; có tick lỗi High < Close ngày 24/11/2026 đã được làm sạch ở v2 |
| USOIL (dầu WTI) | `CL=F` (WTI crude futures) | Proxy; **chưa tải** — giai đoạn 2 tải mới, kiểm tra nến thiếu và khoảng nhảy rollover |
| UKOIL (dầu Brent, chân QM-05) | `BZ=F` (Brent futures) | Proxy; **chưa tải**; lưu ý UKOIL trên MT5 là CFD Brent, tên symbol có thể khác theo broker (UKOIL / BRENT / XBRUSD — **chưa xác minh**, kiểm tra trên MT5 demo) |
| BTCUSD | `BTC-USD` (spot crypto Yahoo) | **Đã là giá spot** (không phải futures) — khác với GC=F/CL=F; lưu ý: MT5 BTCUSD là CFD, giá có thể lệch nhẹ so với spot Yahoo; đối chiếu khi có dữ liệu MT5 |
| ETHUSD (chân QM-05) | `ETH-USD` (spot crypto Yahoo) | Như BTC-USD |

- **Cửa sổ dữ liệu:** 01/01/2021 → nay (khớp v2 để so sánh được); khi tải mới, ghi rõ ngày tải và nến cuối cùng có được.
- **Kiểm tra chất lượng dữ liệu (mỗi ticker):** nến thiếu, High < Low, High < Close, Low > Close, giá ≤ 0, khoảng nhảy rollover (đặc biệt CL=F/BZ=F/GC=F), nến Chủ Nhật ngắn của BTC (bỏ theo quy tắc TCU).
- **Ghép lịch 3 thị trường:** ngày làm việc chung (T2–T6); lợi suất cuối tuần BTC dồn vào phiên thứ Hai; đo lệch giờ máy chủ MT5 so với UTC và ghi vào config kèm ngày đo (quy tắc TCU Bài 14 [S1]).
- **Dữ liệu vĩ mô (chỉ phục vụ bối cảnh/bộ lọc tin, không phải tín hiệu):** FRED DGS10, FEDFUNDS, WALCL, GVZCLS; lịch FOMC/CPI/NFP/EIA — lấy qua FRED (miễn phí cho học tập/cá nhân) hoặc ghi tay từ lịch công bố; **không** đưa dữ liệu TradingView MCP vào script/log/phiếu (ToU mục 27 [S1]).

### 6.2 Contract size, lot tối thiểu (phải đọc từ MT5, không đoán)

| Symbol | Contract size (đặc tả TCU / v2) | Lot tối thiểu | Trạng thái xác minh |
|---|---|---|---|
| XAUUSD | 100 oz/lot | 0,01 | Đã xác minh qua ví dụ TCU + v2 [S6] |
| XAGUSD | 5.000 oz/lot | 0,01 | Đã xác minh qua v2 [S6] |
| USOIL | **100 hoặc 1.000 thùng/lot — bắt buộc đọc `symbol_info('USOIL').trade_contract_size` từ MT5** | 0,01 | **Chưa xác minh** — nhầm 100 vs 1.000 làm cỡ lệnh sai gấp 10 lần [S1] |
| UKOIL | **Chưa xác minh** (thường 100 hoặc 1.000 thùng/lot tuỳ broker) | 0,01 (giả định, cần kiểm tra) | **Chưa xác minh** |
| BTCUSD | 1 BTC/lot (quy ước Lab TCU) | 0,01 | Quy ước Lab [S1]; cần kiểm tra lại trên MT5 demo vì broker có thể khác |
| ETHUSD | **Chưa xác minh** (thường 1 ETH/lot, cần kiểm tra) | 0,01 (giả định, cần kiểm tra) | **Chưa xác minh** |

- **Quy tắc fail-closed (TCU):** nếu script không đọc được chắc chắn tài khoản có phải Demo hay không, hoặc không đọc được contract_size của USOIL → dừng ngay và báo lỗi [S1].
- **Vốn tối thiểu:** sau khi có dữ liệu 3 thị trường, đo lại ngưỡng vốn tối thiểu (min/median/max) **riêng từng phương pháp × từng thị trường** bằng công thức giải tích v2 (`src/analysis.py:required_equity`, đã tính đúng hiệu ứng làm tròn lot hai lần, sai lệch < 1% [S4 §4]) và kiểm chứng bằng backtest. Lưu ý: ngưỡng vốn cho BTC (giá ~60.000–125.000 USD, SL cách hàng nghìn USD) có thể cao hơn vàng rất nhiều; ngưỡng cho dầu (giá ~55–125 USD) có thể thấp hơn — **chưa có số liệu, không đoán trước**.

### 6.3 Điều kiện khai tử cần đối chiếu theo từng thị trường / cặp

| Phương pháp | Điều kiện khai tử (TCU) | Đối chiếu ở v3 như thế nào |
|---|---|---|
| QM-01 | WF Sharpe 2× < 0,3, hoặc MaxDD sâu hơn benchmark > 5 điểm % | Riêng từng thị trường (XAU, USOIL, BTC) + ở cấp rổ nếu chạy danh mục; benchmark: mua-giữ đều 3 mã (cấp rổ) hoặc mua-giữ tài sản tương ứng (cấp thị trường) |
| QM-02 | WF Sharpe < danh mục chia đều 1/3 (sau phí 2× + swap), hoặc vượt chuẩn > 15/20 chuỗi ngẫu nhiên | Chỉ có ý nghĩa ở cấp rổ 3 tài sản; **không** đối chiếu trên từng thị trường riêng lẻ |
| QM-03 | > 12 lệnh thua liên tiếp ngoài mẫu, hoặc kỳ vọng ròng/lệnh âm sau phí 2× | Riêng từng thị trường; chuỗi thua đếm trên tập ngoài mẫu (xem §6.5) |
| QM-04 | Kỳ vọng ròng âm ở phí 15 bp, hoặc sụt sâu khi thị trường sập | Riêng từng thị trường (dầu, BTC) với bảng độ nhạy 5/10/15/20 bp; "sụt sâu khi sập" đối chiếu bằng stress test §6.4 |
| QM-05 | ADF p ngoài mẫu > 0,10, hoặc half-life > 60 ngày, hoặc spread phá vỡ cấu trúc | Riêng từng cặp (Vàng/Bạc, WTI/Brent, BTC/ETH); beta ước trên 60% đầu, kiểm định trên phần còn lại theo từng năm như v2 đã làm cho Vàng/Bạc |
| QM-06 | ML accuracy cao bất thường trên random-walk, hoặc WF ngoài mẫu kém hơn bản không ML | Ở cấp rổ 3 tài sản (ablation test); kiểm tra rò rỉ random-walk trước khi chạy dữ liệu thật; so sánh bản có ML vs không ML trên cùng cửa sổ OOS |

- **Nguyên tắc chung:** điều kiện khai tử viết **trước** khi xem kết quả; mỗi phương pháp × thị trường/cặp có một dòng kết luận riêng (Đạt / Chưa rõ ràng / Bị loại) như REPORT v2 §10 đã làm cho vàng.

### 6.4 Các đợt giảm mạnh cần làm stress test

> Các cửa sổ dưới đây lấy từ tra cứu web ngày 29/11/2026 [S8] — **chưa xác minh bằng dữ liệu tải về**. Giai đoạn 2 phải đo lại chính xác đỉnh/đáy từ dữ liệu yfinance/MT5 đã tải rồi mới chốt cửa sổ stress test; số liệu dưới đây chỉ dùng để chọn trước cửa sổ cần đo.

**Vàng (đã đo chính xác từ dữ liệu GC=F, [S4 §9]):** đỉnh Close 4.216,3 USD ngày 09/10/2026 → đáy Low 3.425,2 USD ngày 25/11/2026, **−18,76%, 34 nến**. Cả 4 phương pháp v2 đứng ngoài hoàn toàn. Cửa sổ này giữ nguyên làm stress test chuẩn cho vàng ở v3.

**Dầu WTI (theo tra cứu [S8], cần đo lại):**

| Đợt giảm | Đỉnh → Đáy | Mức giảm | Ghi chú |
|---|---|---|---|
| 26/10/2021 → 01/12/2021 | 84,65 → 65,57 USD | −22,5% (~1 tháng) | Biến chủng Omicron, lo ngại nhu cầu |
| 08/03/2022 → 16/03/2022 | 123,70 → 95,04 USD | −23,2% (~1 tuần) | Biến động mạnh sau đỉnh chiến sự Ukraine |
| 08/06/2022 → 26/09/2022 | 122,11 → 76,71 USD | −37,2% (~4 tháng) | Đợt giảm sâu nhất 2022; suy thoái lo ngại |
| 07/10/2022 → 17/03/2023 | 92,64 → 66,74 USD | −28,0% (~5 tháng) | Kéo dài sang 2023, vụ SVB/căng thẳng ngân hàng |
| 27/09/2023 → 12/12/2023 | 93,68 → 68,61 USD | −26,8% (~2 tháng) | — |
| 05/04/2024 → 10/09/2024 | 86,91 → 65,75 USD | −24,3% (~5 tháng) | — |
| 15/01/2025 → 05/05/2025 | 80,04 → 57,13 USD | −28,6% (~4 tháng) | — |
| 18/06/2025 → 16/12/2025 | 75,14 → 55,27 USD | −26,4% (~6 tháng) | — |
| 18/05/2026 → 06/07/2026 | 108,66 → 68,55 USD | −36,9% (~2 tháng) | Theo tra cứu — **cần đo lại, biến động 2026 rất lớn** |

Mức giảm sâu nhất trong từng năm (CL=F, theo tra cứu [S8]): 2021 −22,54%; 2022 −42,59%; 2023 −26,76%; 2024 −24,35%; 2025 −30,95%; 2026 (tới 27/11) −39,31%. **Đề xuất cửa sổ stress test chính cho dầu: 08/06/2022 → 26/09/2022 (−37,2%)** vì là đợt giảm sâu nhất trong giai đoạn 2021–2025 đã đo được; thêm cửa sổ 2026 sau khi đo lại dữ liệu.

**BTC (theo tra cứu [S8], cần đo lại):**

| Đợt giảm | Đỉnh → Đáy | Mức giảm | Ghi chú |
|---|---|---|---|
| 13/04/2021 → 20/07/2021 | 63.575 → 29.790 USD | −53,1% (98 ngày) | Lệnh cấm đào coin Trung Quốc, Elon Musk quay xe |
| 08/11/2021 → 21/11/2022 | 67.567 → 15.787 USD | −76,6% (~12 tháng) | Bear market 2022: Luna/FTX, thắt chặt tiền tệ |
| 13/03/2024 → 06/09/2024 | 73.072 → 53.963 USD | −26,2% (177 ngày) | Điều chỉnh sau đỉnh ETF |
| 06/10/2025 → 30/06/2026 | 124.659 → 58.629 USD | −53,0% (~9 tháng) | Đợt giảm 2025–2026; riêng ngày 05/02/2026 giảm −14,0% trong 1 phiên |
| 21/01/2025 → 08/04/2025 | 106.144 → ~76.000 USD | −28,1% | Điều chỉnh đầu 2025, hồi lại sau 117 ngày |

Mức giảm sâu nhất trong từng năm (BTC, theo tra cứu [S8]): 2021 −53,14%; 2022 −66,93%; 2023 −20,00%; 2024 −26,15%; 2025 −32,02%; 2026 −53,0%. **Đề xuất cửa sổ stress test chính cho BTC: 08/11/2021 → 21/11/2022 (−76,6%)** vì là bear market dài nhất, đủ để kiểm tra mọi phương pháp (đặc biệt QM-04 bắt đáy và QM-02 momentum crash); thêm cửa sổ 06/10/2025 → 30/06/2026 (−53,0%) sau khi đo lại dữ liệu.

**Cách làm stress test (theo mẫu v2 [S4 §9]):** đo return/MaxDD/kill switch của từng phương pháp trong cửa sổ; kiểm chứng độc lập rằng không có lệnh nào chồng lên cửa sổ nếu kết quả là 0 lệnh; so với mua-giữ cùng cửa sổ. Riêng QM-05: stress test = kiểm tra spread có phá vỡ cấu trúc trong cửa sổ hay không (ADF p-value trong cửa sổ, z-score vượt ±4).

### 6.5 Thiết kế kiểm chứng (Walk-Forward / Out-of-Sample) cho v3

- **Giữ nguyên khung v2:** tham số lấy từ đặc tả TCU, không tối ưu trên dữ liệu; Walk-Forward theo từng năm; đo độ nhạy tham số hẹp quanh giá trị gốc (không chọn tham số tốt nhất rồi báo cáo trên cùng dữ liệu) [S4].
- **Out-of-sample:** v2 dùng năm 2026 làm OOS hoàn toàn (cả 4 phương pháp đều lỗ, 0/14 lệnh thắng [S4 §6]). Ở v3, dữ liệu hiện chỉ tới 27/11/2026 (xem §8.2) nên OOS 2026 vẫn là cửa sổ chính; khi có dữ liệu mới hơn, mở rộng OOS và báo cáo rõ cửa sổ nào là OOS thật (không dùng để chỉnh bất cứ thứ gì).
- **Kiểm chứng mới bắt buộc ở v3:** (a) test cắt dữ liệu (chạy tới ngày d phải trùng dòng d của bản toàn bộ) cho từng thị trường; (b) test dữ liệu ngẫu nhiên cho QM-02/QM-06; (c) kiểm chứng tay 1 giao dịch/mỗi phương pháp × thị trường như v2 đã làm cho QM-01 vàng (`scripts/verify_trade.py`); (d) Monte Carlo 1.000 lần bootstrap trên lệnh thật cho từng phương pháp × thị trường; (e) độ nhạy trượt giá 0/5/10 USD/oz cho vàng và tương đương theo đơn vị giá cho dầu/BTC (xem §8.3 — mức trượt giá theo USD/thùng và USD/BTC cần quy đổi, **chưa xác minh** mức tương đương, giai đoạn 2 tính theo bps cho đồng nhất).

---

## 7. BỔ SUNG 1 — Nghiên cứu các giới hạn đã biết (README "Giới hạn đã biết" + REPORT §11)

> Nguồn: README.md mục "Giới hạn đã biết" (7 điểm) và REPORT.md §11 [S4][S5], đối chiếu với dữ liệu đo được trong REPORT. Bảng dưới trả lời cho từng giới hạn: ảnh hưởng thế nào tới kết quả, đo được không, khắc phục bằng cách nào, cái gì không khắc phục được và vì sao, trạng thái sau khi làm ở v3.

| # | Giới hạn | Mức độ ảnh hưởng tới kết quả | Đo được không? | Cách khắc phục | Cái gì KHÔNG khắc phục được, vì sao | Trạng thái sau khi làm ở v3 |
|---|---|---|---|---|---|---|
| 1 | **Dữ liệu GC=F là proxy futures, không phải giá spot XAUUSD; có khoảng nhảy rollover** | **Trung bình–cao.** Backtest đo lợi nhuận trên giá futures liên tục, trong khi hệ thống gốc TCU giao dịch CFD spot trên MT5. Khoảng nhảy rollover tạo ra lợi suất giả tại ngày đáo hạn (có thể tạo/khử tín hiệu EMA/Donchian giả); basis futures–spot làm lệch giá vào/ra và SL. Mức lệch tuyệt đối chưa từng được đo trong v2 | Có — so sánh trực tiếp chuỗi GC=F với chuỗi spot (XAUUSD=X hoặc spot MT5) cùng kỳ: tương quan lợi suất ngày, chênh lệch giá đóng trung bình, số tín hiệu khác nhau, chênh lệch backtest return/Sharpe/MaxDD | Chuyển sang dữ liệu spot MT5 Demo cho cả 3 thị trường (đã được ủy quyền — xem §8.4); giữ GC=F làm nguồn đối chiếu và báo cáo khác biệt trong REPORT v3 | Không loại bỏ được hoàn toàn: (a) dữ liệu spot MT5 là giá của **một broker cụ thể**, vẫn khác spot liên ngân hàng và khác broker khác (spread/feed riêng); (b) lịch sử spot MT5 có thể ngắn hơn GC=F (độ sâu lịch sử phụ thuộc server — chưa xác minh, xem §8.4); (c) vẫn phải nối chuỗi nếu đổi server | **CHƯA khắc phục ở v3 (29/11/2026)** — không lấy được spot MT5: cài đặt Linux bị dừng vì cờ kiểm tra an toàn khi kiểm chứng lại trang cài đặt chính thức; RAM khả dụng chỉ ~0,9 GB; VM headless; đăng ký demo cần email (không có email để dùng). Nguồn dự phòng XAUUSD=X (404), FRED LBMA (bị chặn), Stooq (thử thách JS) đều thất bại. `data/mt5_spot/` không tồn tại; v3 vẫn dùng proxy; contract size dầu/BTC/ETH chưa xác minh. Cần agent có trình duyệt live hoặc Nguyễn tự xuất CSV (xem REPORT.md §14) |
| 2 | **Swap chưa được mô hình hoá** (phí qua đêm, swap ×3 thứ Tư, spread giãn 04:00–06:00 VN) | **Cao đối với QM-02/QM-06, thấp đối với QM-01/QM-03/QM-04.** QM-02/QM-06 giữ vị thế theo tháng: swap vàng long khoảng −50 đến −63 USD/lot/đêm (xem §8.3) — với 0,06 lot ≈ −3 đến −3,8 USD/đêm, giữ 60 đêm ≈ −180 đến −230 USD, tức ~0,2% vốn 100.000 USD mỗi lệnh dài; nhiều lệnh dài cộng dồn có thể đảo dấu return của QM-02 (toàn kỳ chỉ +15,52%). QM-01/QM-03 giữ vài tuần–vài tháng cũng chịu swap nhưng ít hơn; QM-04 giữ ≤ 5 phiên nên ảnh hưởng nhỏ. Swap ×3 thứ Tư làm lệch thêm ~2 đêm/tuần nếu giữ qua thứ Tư. Spread giãn 04:00–06:00 VN chưa đo được — ảnh hưởng tới lệnh khớp gần giờ chuyển ngày | Có — khi có bảng swap (USD/lot/đêm, long/short, từng mã) thì tính được chính xác chi phí swap/lệnh = số đêm giữ × swap × lot (×3 đêm thứ Tư). Spread theo giờ đo được từ dữ liệu tick MT5 demo nếu có | (a) Mô hình swap trong engine: mỗi vị thế mở qua đêm trừ/cộng swap theo hướng long/short, ×3 vào thứ Tư (với vàng/dầu; năng lượng có thể ×3 thứ Sáu tuỳ broker — **chưa xác minh**, kiểm tra trên MT5 demo); (b) dùng bảng swap thật đọc từ MT5 demo (`symbol_info.swap_long/swap_short`) làm mặc định, kèm kịch bản thấp/trung bình/cao (§8.3); (c) đo spread trung bình theo giờ từ MT5 demo hoặc dùng hệ số nhân kịch bản cho khung 04:00–06:00 | Không có bảng swap "chuẩn": swap thay đổi hàng ngày theo lãi suất liên ngân hàng và chính sách broker, khác nhau giữa các broker và loại tài khoản (có tài khoản swap-free); backtest dùng swap cố định vẫn là xấp xỉ. Spread theo giờ trong quá khứ không có sẵn từ dữ liệu nến D1 — chỉ đo được nếu có dữ liệu tick/M1 từ MT5 | **Khắc phục được phần lớn ở v3 (29/11/2026)** — engine swap đã chạy (`src/swap.py`, 3 kịch bản low/mid/high, ×3 thứ Tư vàng/BTC, thứ Sáu dầu): QM-02 vàng đảo dấu +15,52% → −5,95% ở kịch bản mid; QM-01 vàng −10 điểm %; dầu ít ảnh hưởng nhờ swap long dương; BTC mid −20%/năm lấy đi 5–7 điểm %. Còn lại: swap/spread vẫn là kịch bản GIẢ ĐỊNH (nguồn thứ cấp, thay đổi hàng ngày); đơn vị swap BTC và ngày ×3 của dầu chưa xác minh; spread theo giờ chưa đo được (cần tick/M1 MT5) |
| 3 | **QM-02/QM-06 bản 1 tài sản không tương đương bản 3 tài sản gốc** | **Cao — cao nhất trong các giới hạn.** Toàn bộ kết luận v2 về QM-02 ("yếu nhất", Sharpe 0,61) và QM-06 ("tốt nhất", Sharpe 1,07) đều là kết luận về **bản thích ứng**, không phải phương pháp gốc. Đặc biệt QM-02 mất đa dạng hoá (xem §4.1): bản 1 tài sản đứng ngoài mỗi khi vàng âm, trong khi bản gốc chỉ đứng ngoài khi cả 3 cùng âm | Có — bằng cách chạy song song bản 1 tài sản và bản 3 tài sản trên cùng dữ liệu vàng và so sánh: số lệnh, Sharpe, MaxDD, số phiên đứng ngoài, tương quan | Khôi phục bản 3 tài sản đúng đặc tả (§2.2, §2.6): QM-02 rổ 3 mã + benchmark 1/3; QM-06 Risk Parity + ML. Đây là nội dung lõi của v3 | Không có gì không khắc phục được về mặt kỹ thuật — chỉ tốn công đo lại. Lưu ý: kết quả v2 về QM-02/QM-06 **không được dùng** để kết luận về bản gốc; REPORT v3 phải trình bày kết quả bản 3 tài sản độc lập, không gộp với số v2 | **Khắc phục hoàn toàn ở v3 (29/11/2026)** — rổ 3 tài sản đã chạy đầy đủ (`src/portfolio.py`): QM-02 rổ +8,60% S0,18 **BỊ LOẠI** (thua EW-1/3 +82,61% S0,68; WF 2x TB −0,00 < EW 0,35); QM-06 RP-only +59,56% S0,68, L1-QM-01-noML +41,19% S0,49, L1-QM-01-ML +40,35% S0,54 → **lớp ML vẫn bị loại ở cấp rổ** (WF kém hơn), nhưng khoảng cách toàn kỳ đã thu hẹp mạnh. Số cập nhật ở v3.1 sau khi sửa lỗi kill switch rổ (xem đoạn bổ sung cuối §7). Kết luận v2 về QM-02/QM-06 được viết lại hoàn toàn từ số rổ (REPORT.md §4) |
| 4 | **Mẫu lệnh quá nhỏ** (5–21 lệnh/phương pháp/6 năm) | **Cao.** Mọi chỉ số (Sharpe, WF, Monte Carlo) đều có khoảng tin cậy rất rộng: QM-06 chỉ 8 lệnh, MC return p5 −3,5% đến p95 +89,1%; QM-02 P(lỗ) 35,6% [S4 §8]. Một lệnh thắng lớn có thể đổi dấu toàn bộ kết quả; OOS 2026 chỉ có 14 lệnh/4 phương pháp nên "0 lệnh thắng" cũng có thể là nhiễu mẫu nhỏ | Có — Monte Carlo bootstrap cho khoảng tin cậy; PSR cho độ tin cậy Sharpe; đếm số lệnh và ghi rõ trong mọi bảng kết quả | (a) Mở rộng mẫu theo chiều ngang: 3 thị trường × 6 phương pháp → số lệnh tăng gấp nhiều lần (QM-01/QM-03/QM-04 chạy riêng từng thị trường; QM-02/QM-06 ở cấp rổ cho thêm tín hiệu đa tài sản); (b) mở rộng theo chiều dài: thêm dữ liệu 2026 mới nhất và, nếu dữ liệu cho phép, kéo dài về trước 2021 (GC=F có từ 2000 — **chưa xác minh** độ dài khả dụng cho CL=F/BTC-USD, kiểm tra khi tải); (c) cân nhắc khung H4 cho QM-01/QM-03/QM-05 (đặc tả gốc cho phép H4) để tăng số lệnh — nhưng phải báo cáo riêng khung H4, không gộp với D1 | Không khắc phục được hoàn toàn: (a) lịch sử giá 3 thị trường vẫn hữu hạn; (b) thêm thị trường không nhân mẫu độc lập hoàn toàn vì các thị trường tương quan với nhau (đặc biệt trong khủng hoảng); (c) khung H4 tăng số lệnh nhưng cũng tăng phí/trượt giá và nhiễu; (d) mẫu OOS vẫn nhỏ vì OOS là 1–2 năm cuối | **Khắc phục được một phần ở v3 (29/11/2026)** — 15 bảng phương pháp × thị trường (8–48 lệnh mỗi bảng) + rổ (116–382 lệnh tái cân bằng) + 3 cặp QM-05; MC 1.000 lần cho cả 15 bảng (QM-03 P(lỗ) 4,2–18,2%; QM-02 dầu 99,7%, QM-06 BTC 98,9%). Còn lại: OOS vẫn chỉ 2–7 lệnh/phương pháp/thị trường; lệnh rổ không độc lập hoàn toàn; khung H4 chưa làm |
| 5 | **Out-of-sample 2026 âm toàn bộ** (0/14 lệnh thắng, −0,83% đến −1,22%) | **Cao về mặt kết luận, thấp về mặt tiền bạc.** Mức lỗ tuyệt đối nhỏ (mỗi lệnh chỉ rủi ro ~1%, SL chặt) nhưng đây là bằng chứng mạnh nhất rằng kết quả in-sample không đảm bảo tương lai [S4 §6]. Ảnh hưởng: không phương pháp nào đủ bằng chứng để giao dịch tiền thật, kể cả ở dạng demo nâng cao | Có — OOS return/Sharpe/win rate đã đo; cần đo thêm OOS trên dầu/BTC và trên bản 3 tài sản | (a) Mở rộng OOS: thêm dữ liệu cuối 2026 và sang 2027 khi có; dùng Walk-Forward lăn (mỗi năm làm OOS một lần) thay vì chỉ một năm OOS duy nhất; (b) **không** "khắc phục" bằng cách chỉnh tham số cho OOS đẹp lên — đó là overfitting, bị cấm bởi khung TCU; (c) báo cáo trung thực: hệ thống là công cụ quản trị rủi ro (MaxDD nông) chứ không phải máy sinh lợi nhuận | Không "sửa" được kết quả OOS âm bằng kỹ thuật: nếu phương pháp không có lợi thế thật thì OOS âm là kết quả đúng cần chấp nhận. Điều duy nhất làm được là tăng độ tin cậy của kết luận (OOS dài hơn, nhiều thị trường hơn) và chờ dữ liệu mới | **Đo đầy đủ hơn, báo cáo trung thực — không thay đổi phương pháp (29/11/2026)** — OOS 2026 trên 3 thị trường + rổ: vàng âm toàn bộ (0/15 lệnh thắng); dầu/BTC có điểm sáng (QM-03 dầu +4,37% S1,07) nhưng mẫu 2–7 lệnh; rổ OOS đảo chiều mạnh sau khi sửa kill switch v3.1 (QM-02-basket −16,68%, RP-only −0,73%, EW +10,65% — xem REPORT.md §6b); paper 30 ngày rổ QM-02 −6,14% (đã sửa, trước −19,50%). Kết luận giữ nguyên: không phương pháp nào đủ bằng chứng để giao dịch tiền thật |
| 6 | **QM-06 chỉ 8 lệnh** (toàn kỳ @100k, có ML) | **Cao đối với riêng QM-06.** Kết quả "tốt nhất" (+29,06%, Sharpe 1,07) dựa trên mẫu rất nhỏ; bộ lọc ML chưa được chứng minh hiệu quả thật [S4][S5]. Ablation test v2 (có ML 6 lệnh vs không ML 11 lệnh @10k) cũng chỉ trên 6–11 lệnh | Có — đếm lệnh, ablation test, accuracy ML trên tập kiểm tra, kiểm tra rò rỉ random-walk (~50% [S4]) | (a) Bản 3 tài sản cho ML nhiều tín hiệu hơn (3 thị trường × 2 lớp hướng đi); (b) chạy ablation test riêng từng thị trường và ở cấp rổ; (c) đo accuracy/precision của ML trên toàn bộ tín hiệu (không chỉ lệnh đã vào — vì lot tối thiểu lọc bớt); (d) thử lớp 1 = QM-02 thay vì chỉ QM-01 (xem §7) để tăng số tín hiệu ML được đánh giá | Không khắc phục được hoàn toàn: ML meta-labelling theo thiết kế chỉ lọc tín hiệu đã có nên số lệnh sau lọc luôn nhỏ hơn số tín hiệu gốc; nếu tín hiệu gốc ít thì mẫu sau lọc càng ít. Ngoài ra đặc trưng ML chỉ dùng quá khứ, accuracy trên dữ liệu thật "chỉ nhỉnh hơn ngẫu nhiên" theo v2 [S4 §11] | **Khắc phục được một phần ở v3 (29/11/2026)** — ablation ML ở cấp rổ (200–214 lệnh tái cân bằng): có ML +40,35% S0,54, WF TB 0,07 vs không ML +41,19% S0,49, WF TB 0,16 → **ML vẫn bị loại ở cấp rổ** (WF kém hơn ở cả hai lớp 1), nhưng khoảng cách toàn kỳ lớp 1 = QM-01 đã thu hẹp mạnh so với v3; thử lớp 1 = QM-02 (chỉ +16,09% vs QM-01 +78,15%). Còn lại: ML đơn tài sản trên vàng vẫn chỉ 8 lệnh; accuracy ML trên dữ liệu thật vẫn chỉ nhỉnh hơn ngẫu nhiên |
| 7 | **Các phương pháp trùng lệnh, đa dạng hoá gần như không có** | **Trung bình–cao.** QM-01/QM-02/QM-06 cùng là trend-following trên 1 tài sản nên trùng lệnh ở 2024–2026 (cùng 1 lệnh +10,0% năm 2025, cùng 4 lệnh ~−1,1% năm 2026 [S4 §5]). Chạy cả 3 cùng lúc trên vàng không giảm rủi ro mà chỉ nhân ba cùng một cược; đường vốn danh mục gần như trùng đường vốn từng phương pháp | Có — đo tương quan lợi suất giữa các phương pháp (ma trận tương quan), đếm tỷ lệ lệnh trùng nhau (cùng ngày vào, cùng hướng), đo MaxDD danh mục gộp vs MaxDD trung bình từng phương pháp | (a) Bản 3 tài sản tự tạo đa dạng hoá thật: QM-02 rổ xoay vòng giữa các mã, QM-06 Risk Parity chia rủi ro, QM-01/QM-03/QM-04 chạy riêng từng thị trường với tín hiệu khác nhau (xu hướng / phá vỡ / đảo chiều); (b) đo và báo cáo ma trận tương quan phương pháp × thị trường; (c) nếu vẫn trùng lệnh cao, ghi rõ trong REPORT v3 và khuyến nghị không chạy đồng thời các phương pháp tương quan cao | Không loại bỏ được hoàn toàn: QM-01 và QM-06 (lớp 1 = QM-01) vẫn tương quan cao theo thiết kế; trong khủng hoảng, tương quan giữa các thị trường có thể vọt 0,8–0,9 khiến đa dạng hoá mất tác dụng đúng lúc cần nhất (TCU tự cảnh báo [S2]). Đa dạng hoá giảm rủi ro, không tạo ra lợi thế nếu từng phương pháp không có lợi thế | **Khắc phục được phần lớn ở v3 (29/11/2026)** — đã đo ma trận tương quan lợi suất ngày theo từng thị trường: QM-01/QM-06 0,96 vàng → 0,74 dầu → 0,32 BTC; QM-04 tương quan thấp nhất (0,09–0,33) nhưng gần như đã bị loại; rổ tạo đa dạng hoá thật về tài sản nhưng QM-02 rổ tương quan cao với EW trong khủng hoảng (bear BTC 2021–2022: rổ −21,14% vs EW −23,76%). Còn lại: QM-01 và QM-06 (lớp 1 = QM-01) vẫn tương quan cao theo thiết kế; tỷ lệ lệnh trùng nhau chưa đếm riêng — chỉ đo qua tương quan |

> **Bổ sung v3.1 (29/11/2026) — lỗi engine rổ vào lại sau kill switch: ĐÃ SỬA.** Lỗi này không nằm trong 7 giới hạn gốc của v2 (phát hiện trong lúc chạy paper-trading v3): kill switch (−2%/ngày) chỉ cấm vào lại 1 phiên rồi cho vào lại ngay qua cờ `ks_closed`, làm rổ vào–bị đóng–vào lại liên tục trong đợt giảm. Cách sửa (`src/portfolio.py`): bỏ `ks_closed`, thay bằng cờ `ks_blocked` — sau khi kill switch đóng vị thế, chặn toàn bộ khối giao dịch tới ngày quyết định (tái cân bằng) tiếp theo, kể cả khi trọng số hiệu dụng đổi do lớp 1/ML; chỉ gỡ cờ vào ngày `exec_decided`. Test mới `test_kill_switch_blocks_reentry_until_next_decision_day` chứng minh (kịch bản giả lập dầu rơi 10%: kill switch đếm đúng 1 lần, không lệnh mở mới 14/02–28/02 kể cả ngày trọng số đổi, mở lại đúng 01/03; test FAIL với code cũ). Kết quả sau sửa (chạy lại toàn bộ pipeline, đối chiếu lần 2 giống hệt trừ timestamp): số lệnh rổ giảm ~40% (QM-02-basket 129 → 73), số lần kill switch giảm ~50% (44 → 23), MaxDD toàn kỳ nông hơn rõ rệt (QM-02-basket −33,95% → −21,59%; EW −36,12% → −21,62%), paper 30 ngày rổ −19,50%/−12,78%/−14,51% xuống −6,14%/−9,26%/−4,37%. Tác dụng phụ cần ghi rõ: OOS 2026 của QM-02-basket xấu đi (+3,34% → −16,68%) và return toàn kỳ các biến thể rổ đều giảm (ít thời gian trong thị trường hơn); kết luận loại QM-02 rổ và loại lớp ML ở cấp rổ vẫn giữ (WF kém hơn), nhưng khoảng cách ML toàn kỳ lớp 1 = QM-01 đã thu hẹp mạnh (+40,35% so với +41,19%). Chi tiết đầy đủ trong REPORT.md bản v3.1 (§1, §2, §4, §6b, §9, §12, §16, §17).

---

## 8. BỔ SUNG 2 — Nghiên cứu tiền đề cho lộ trình

> Phạm vi: chỉ nghiên cứu để agent xây dựng ở giai đoạn 2 làm được ngay. **Không code ở giai đoạn này.** Chỗ nào là giả định thì ghi rõ "GIẢ ĐỊNH", chỗ nào chưa rõ thì ghi "chưa xác minh".

### 8.1 QM-02/QM-06 bản 3 tài sản

Đã có đầy đủ trong brief cũ — xem §2.2 (QM-02), §2.6 (QM-06), §4.1–§4.2 (khác biệt), §5 (khả năng áp dụng), §6.1–§6.3 (dữ liệu, contract size, khai tử). Không nhắc lại ở đây. Hai quyết định còn mở cho giai đoạn 2 (xem §9): (a) lớp 1 của QM-06 dùng QM-01, QM-02 hay cả hai; (b) tổng rủi ro khi chạy nhiều cặp QM-05 cùng lúc.

### 8.2 Dữ liệu 2026 mới nhất — kiểm tra dữ liệu yfinance hiện có tới ngày nào

- **Kiểm tra trực tiếp ngày 29/11/2026 (lệnh `tail` trên file cache):** `data/XAUUSD.csv` (GC=F) có nến cuối **27/11/2026** (Open 3.590,30 / High 3.683,50 / Low 3.549,90 / Close 3.639,60); `data/XAGUSD.csv` (SI=F) cũng tới **27/11/2026** (Close 43,167). Đây đúng là dữ liệu v2 đã dùng (1.486 nến vàng 04/01/2021 → 27/11/2026 [S4]).
- **Kết luận:** dữ liệu hiện có **dừng ở 27/11/2026** — còn thiếu 28–29/11/2026 (2 ngày giao dịch cuối tháng 11, gồm cả phiên 28/11) và toàn bộ tháng 12/2026. Ngày 29/11/2026 là Chủ Nhật (thị trường vàng đóng cửa) nên nến mới nhất có thể tải được là phiên thứ Sáu 28/11/2026 cho vàng/dầu; BTC chạy 24/7 nên có thêm nến 28–29/11.
- **Cửa sổ OOS mới có thể mở rộng tới đâu:** (a) trước mắt, tải lại toàn bộ ticker tới ngày chạy giai đoạn 2 để lấy thêm cuối tháng 11 + tháng 12/2026 — OOS 2026 sẽ thành gần đủ 12 tháng thay vì 11 tháng; (b) nếu giai đoạn 2 chạy trong tháng 12/2026 thì OOS vẫn chỉ là năm 2026 (chưa đủ 1 năm đầy đủ); OOS 2 năm (2025–2026) chỉ có ý nghĩa nếu chấp nhận 2025 vừa làm in-sample vừa làm OOS — **không làm vậy**; thay vào đó dùng Walk-Forward lăn theo từng năm (mỗi năm là OOS của mô hình khoá tham số từ các năm trước) như v2 đã làm [S4 §5]; (c) khi dữ liệu sang 2027, OOS có thể mở rộng thành 2026–2027.
- **Lưu ý về yfinance:** tải lại bằng `scripts/download_data.py` (mở rộng để tải cả 6 ticker §6.1); ghi rõ ngày tải và nến cuối của từng ticker vào REPORT v3; nếu yfinance lỗi/thiếu nến thì thử lại sau và ghi rõ, không tự điền giá.

### 8.3 Swap và spread theo giờ — mức thực tế, mô hình kịch bản, cách đo độ nhạy

> Nguyên tắc: **không bịa số thật**. Các con số dưới đây đều có nguồn tra cứu công khai kèm ngày; nguồn nào là trang tổng hợp thứ cấp (không phải trang chính thức của broker) thì ghi rõ. Swap/spread thay đổi hàng ngày và khác nhau theo broker, loại tài khoản, thời điểm — mọi con số chỉ có giá trị tham chiếu tại ngày đo.

**8.3.1 Mức spread thực tế (tra cứu công khai ngày 29/11/2026)**

| Mã | Spread trung bình 24h (USD) | Nguồn / ngày đo | Ghi chú |
|---|---|---|---|
| XAUUSD | 0,18 (IC Markets Standard); 0,24 (Exness Standard, đo 08/10/2026); 0,32 (TMGM Standard); 0,55 (XM Standard); 0,08–0,09 (tài khoản Raw/Zero) | Trang tổng hợp ibfxw.com (cập nhật 27–28/11/2026); trang Exness (đo 08/10/2026) | Spread thay đổi theo broker và loại tài khoản gấp ~3 lần (0,18 → 0,55). So với giả định backtest v2: phí 8 bp/chiều ở giá vàng ~3.650 USD ≈ 2,92 USD/oz/chiều — **cao hơn nhiều** so với spread thật 0,18–0,55 USD/oz. Lưu ý: phí 8 bp của TCU bao gồm spread + trượt giá + hoa hồng, không phải chỉ spread — không so sánh trực tiếp 1–1 |
| XAGUSD | 0,020 (IC Markets Standard) | ibfxw.com, 27/11/2026 | — |
| USOIL (WTI) | 0,020 USD/thùng (IC Markets) | ibfxw.com, 27/11/2026 | Phí 8 bp/chiều ở giá dầu ~70 USD ≈ 0,056 USD/thùng/chiều — cùng bậc với spread thật |
| BTCUSD | 5,24 USD (IC Markets Standard, trung bình 24h); 14,06 (TMGM); 40,00 (XM Standard); 12,44 (IC Markets Raw) | ibfxw.com, 27–28/11/2026 | Chênh lệch rất lớn theo broker (5 → 40 USD). Phí 8 bp/chiều ở giá BTC ~60.000 USD ≈ 48 USD/chiều — cao hơn spread thật IC Markets nhưng gần với XM |
| ETHUSD | 2,96 USD (IC Markets) | ibfxw.com, 27/11/2026 | — |

**8.3.2 Mức swap thực tế (USD/lot/đêm, long/short — tra cứu công khai)**

| Mã | Swap long / short (USD/lot/đêm) | Nguồn / ngày đo | Ghi chú |
|---|---|---|---|
| XAUUSD | IC Markets: −50,11 / +34,24 (ibfxw, 27/11/2026); −51,51 / +25,12 (bảng so sánh ibfxw, 28/11/2026); −62,72 / +44,41 (đo trực tiếp từ server MT5 IC Markets, 25/08/2026); Exness −58,00 / +56,30; XM −62,21 / +57,52; Tickmill −58,41 / +46,51; Fusion −56,80 / +49,17 (fxtremes, giữa 02/2026) | Nhiều nguồn thứ cấp, dao động theo thời gian | **Khoảng tham chiếu: long −50 đến −63, short +25 đến +57 USD/lot/đêm.** Lưu ý các nguồn khác nhau đo khác thời điểm nên khác nhau ~20% — đó là bình thường, không phải lỗi số liệu |
| XAGUSD | IC Markets: −5,32 / +3,11 | ibfxw, 27/11/2026 | Nhỏ hơn vàng ~10 lần (hợp đồng bạc 5.000 oz nhưng giá/oz thấp) |
| USOIL (WTI) | IC Markets: +3,04 / −6,52 | ibfxw, 27/11/2026 | Swap dầu nhỏ và **long dương** (giữ long qua đêm được cộng tiền) — khác hẳn vàng; cần kiểm tra lại trên MT5 demo vì swap dầu đổi dấu theo đường cong futures |
| BTCUSD | IC Markets: −20,00% / 0,00% (đơn vị % — **chưa xác minh** % của cái gì: có thể là %/năm trên giá trị vị thế) | ibfxw, 27/11/2026 | Đơn vị % khác với USD/lot/đêm của vàng/dầu — **chưa xác minh cách quy đổi**; giai đoạn 2 phải đọc `symbol_info` trên MT5 demo để biết đơn vị swap của BTCUSD (swap_mode) trước khi mô hình hoá |
| ETHUSD | IC Markets: −20,00% / 0,00% | ibfxw, 27/11/2026 | Như BTCUSD — chưa xác minh đơn vị |

- **Swap ×3:** phí qua đêm nhân 3 vào thứ Tư đối với FX/kim loại; với năng lượng có nguồn ghi ×3 vào thứ Sáu — **chưa xác minh** cho USOIL/UKOIL, kiểm tra trên MT5 demo (xem `swap_3day` trong symbol specification) [nguồn tra cứu: algospecial.com].
- **Spread theo giờ:** TCU cảnh báo spread giãn mạnh 04:00–06:00 VN (chuyển ngày máy chủ) và khi ra tin CPI/NFP/EIA [S1]. **Không tìm được bảng spread theo giờ công khai cho vàng/dầu/BTC** — các trang tổng hợp chỉ cho spread trung bình 24h và spread thấp/cao nhất trong 24h (ví dụ XAUUSD IC Markets: thấp 0,15 / cao 0,66 USD; BTCUSD: thấp 5,00 / cao 37,02 USD [ibfxw, 27/11/2026]). Mức cao nhất trong ngày gấp ~4–7 lần mức trung bình — đó là bằng chứng định lượng duy nhất tìm được về độ giãn spread, nhưng **không gắn được với khung giờ cụ thể: chưa xác minh**.

**8.3.3 Mô hình kịch bản (GIẢ ĐỊNH — ghi rõ khi dùng)**

Vì không có bảng swap/spread theo giờ "chuẩn", giai đoạn 2 dùng mô hình 3 kịch bản cho mỗi mã, với các con số lấy từ khoảng tham chiếu ở §8.3.1–§8.3.2 (không bịa thêm):

| Kịch bản | Spread (vào/ra mỗi chiều) | Swap long/short vàng (USD/lot/đêm) | Swap dầu (USD/lot/đêm) | Swap BTC/ETH |
|---|---|---|---|---|
| Thấp (điều kiện tốt, tài khoản Raw/IC Markets) | XAU 0,10 USD/oz; USOIL 0,02; BTC 5 USD | −50 / +34 | +3 / −6,5 | Đọc từ MT5 demo; nếu chưa có thì dùng 0 (GIẢ ĐỊNH, ghi rõ) |
| Trung bình (tài khoản Standard phổ biến) | XAU 0,25 USD/oz; USOIL 0,03; BTC 15 USD | −58 / +50 | 0 / −7 (GIẢ ĐỊNH) | Đọc từ MT5 demo; nếu chưa có thì dùng −20%/năm quy đổi (GIẢ ĐỊNH, ghi rõ cách quy đổi) |
| Cao (spread giãn / tin / 04:00–06:00 VN) | XAU 0,66 USD/oz (mức cao nhất 24h đo được); USOIL 0,06 (GIẢ ĐỊNH ×2); BTC 37 USD (mức cao nhất 24h đo được) | −63 / +44 | −7 / −10 (GIẢ ĐỊNH) | Như trung bình ×2 (GIẢ ĐỊNH) |

- **Cách tính phí trong backtest (đề xuất, giữ tương thích v2):** phí mỗi chiều (bp) = (spread/2 + trượt giá) / giá × 10.000; trượt giá mặc định 2 bp như v2 [S6]; swap tính riêng theo số đêm giữ vị thế (×3 đêm thứ Tư cho vàng; dầu/BTC theo `swap_3day` đọc từ MT5). Tổng phí/lệnh = phí vào + phí ra + swap tích luỹ. Báo cáo cả 3 kịch bản song song với 2 mức phí 1×/2× của TCU (không thay thế mức phí TCU — kịch bản là **bổ sung**, để đo độ nhạy).
- **Cách đo độ nhạy theo từng kịch bản:** chạy lại toàn bộ backtest + WF + OOS cho từng phương pháp × thị trường ở cả 3 kịch bản; báo cáo bảng return/Sharpe/MaxDD/số lệnh theo kịch bản (như v2 đã làm với trượt giá 0/5/10 USD/oz [S4 §7b]); kết luận "đạt/không đạt" điều kiện khai tử phải ghi rõ ở kịch bản nào (ví dụ: QM-04 âm ở phí 15 bp thì đối chiếu thêm ở kịch bản swap cao).
- **Cách đo spread theo giờ (nếu làm được):** từ dữ liệu tick/M1 trên MT5 demo (xem §8.4), tính spread trung bình theo từng giờ VN trong 30 ngày gần nhất; nếu không có dữ liệu tick thì dùng hệ số nhân kịch bản (spread khung 04:00–06:00 = ×2–3 spread trung bình — **GIẢ ĐỊNH**, ghi rõ) và chỉ áp dụng cho lệnh khớp trong khung giờ đó (backtest D1 khớp ở giá mở cửa nên ít chạm khung này — ghi rõ hạn chế này).

### 8.4 Dữ liệu spot thay cho proxy GC=F — CẬP NHẬT theo ủy quyền mới ngày 29/11/2026

> **Ủy quyền mới (ghi rõ để agent xây dựng ở giai đoạn 2 làm theo):** Nguyễn đã cho **toàn quyền tự lấy dữ liệu demo MT5**, bãi bỏ giới hạn trước đây ("không tự tạo tài khoản thay Nguyễn") **đối với riêng việc lấy dữ liệu demo MT5**. Phần này thay thế hướng "chỉ dùng nguồn spot miễn phí, không tự mở tài khoản demo" trong bản nghiên cứu trước đó.

**Được phép:**
- Tự tải và cài đặt MetaTrader 5 (bản miễn phí, từ trang chính thức của MetaQuotes hoặc broker uy tín) trên máy này.
- Tự mở tài khoản **DEMO** (server demo công khai, ví dụ MetaQuotes-Demo hoặc demo của broker phổ biến) để truy cập dữ liệu spot XAUUSD, USOIL, BTCUSD.
- Xuất dữ liệu lịch sử spot từ MT5 (M1/H1/D1 tuỳ nhu cầu backtest) ra CSV và đưa vào dự án, ghi rõ nguồn và khoảng thời gian.

**Giới hạn vẫn giữ nguyên:**
- **CHỈ demo, KHÔNG dùng tiền thật, KHÔNG nạp tiền, KHÔNG mở tài khoản live/thật dưới mọi hình thức.**
- **KHÔNG dùng thông tin cá nhân, số điện thoại, giấy tờ hay thông tin thanh toán nào của Nguyễn.** Nếu bước đăng ký nào bắt buộc thông tin cá nhân thật của Nguyễn (số điện thoại, CMND/CCCD, thẻ ngân hàng) thì **DỪNG ở bước đó** và ghi rõ cần gì để Nguyễn tự làm.
- Ưu tiên đường ít thông tin cá nhân nhất (demo ẩn danh/nhanh nếu có). Nếu không mở được demo mà không cần thông tin cá nhân, ghi rõ rào cản và dùng nguồn spot miễn phí tốt nhất tìm được thay thế (xem §8.4.5).
- Sau khi lấy được dữ liệu spot, chạy lại toàn bộ backtest/WF/OOS/Monte Carlo trên dữ liệu spot và đối chiếu với kết quả trên proxy GC=F/CL=F, báo cáo khác biệt trong REPORT.md v3.

**8.4.1 Cách cài MT5 trên Linux (máy này) — đã kiểm tra môi trường ngày 29/11/2026**

Môi trường đo được trực tiếp trên máy này (lệnh kiểm tra hệ thống, 29/11/2026): **Ubuntu 24.04.5 LTS (Noble Numbat), x86_64, kernel 7.0.0-44-generic, 4 CPU, RAM 7,7 GB (đang dùng 7,3 GB — còn trống ~135 MB tại thời điểm đo, cần giải phóng RAM hoặc chạy MT5 lúc máy rảnh), ổ đĩa còn trống 115 GB.** Chưa cài Wine (`which wine` không có kết quả, chưa có thư mục `~/.wine`). Gói Python `MetaTrader5` **không import được trên Linux** (ModuleNotFoundError) — phù hợp với tài liệu công khai: gói Python chính thức của MetaQuotes chỉ hỗ trợ Windows, vì nó giao tiếp với terminal MT5 đang chạy trên Windows (nguồn: hướng dẫn MT5 + Python của Quantra và blog tyolab — xem §8.4.6).

Các phương án cài đặt, xếp theo thứ tự ưu tiên (ít thông tin cá nhân nhất và ít phụ thuộc nhất lên trước):

| Phương án | Cách làm (mức đặc tả, không phải lệnh chạy sẵn) | Ưu / nhược | Thông tin cá nhân |
|---|---|---|---|
| **A. Script cài đặt Linux chính thức của MetaQuotes (khuyên dùng)** | MetaQuotes có trang hướng dẫn cài MT5 trên Linux và script cài đặt chính thức: script tự cài Wine (bản staging) + Microsoft WebView2 Runtime + terminal MT5, cấu hình Wine prefix giả lập Windows 11, terminal mặc định nằm trong `~/.mt5/drive_c/Program Files/MetaTrader 5`. Chạy bằng tài khoản người dùng thường, script tự hỏi mật khẩu hệ thống khi cần quyền sudo để cài gói. Yêu cầu tối thiểu theo tài liệu: Ubuntu 22.04+/Debian 11+, Wine 8.0+ (khuyên 9.x), RAM ≥ 2 GB, trống ≥ 3 GB đĩa | Ưu: nguồn chính thức, một lệnh duy nhất, được kiểm chứng bởi nhiều hướng dẫn độc lập (cập nhật 10/2026). Nhược: cần sudo để cài gói hệ thống; cần màn hình đồ hoạ hoặc Xvfb để chạy trình cài đặt giao diện; RAM máy hiện tại đang căng — cần kiểm tra lại RAM trống trước khi chạy | Không cần thông tin cá nhân để **cài đặt**; chỉ cần khi mở tài khoản demo (xem §8.4.2) |
| **B. Cài Wine thủ công rồi chạy `mt5setup.exe`** | Cài Wine (wine64/wine32/winbind/xvfb) từ kho hệ thống, tải file cài đặt MT5 (`mt5setup.exe`) từ trang chính thức của MetaQuotes hoặc trang tải của broker, chạy bằng Wine (dùng `xvfb-run` nếu không có màn hình). Terminal chạy bằng `wine .../terminal64.exe` (thêm cờ `/portable` nếu muốn tách thư mục dữ liệu) | Ưu: kiểm soát từng bước, không chạy script ngoài không rõ nội dung. Nhược: nhiều bước tay hơn; vẫn cần Xvfb vì máy này là VM không có màn hình vật lý | Như phương án A |
| **C. Dùng gói Python MetaTrader5 trên máy Windows khác (nếu có)** | Không áp dụng trực tiếp trên máy này (Linux). Chỉ ghi để biết: nếu Nguyễn có máy Windows có MT5 thì có thể lấy dữ liệu ở đó rồi chuyển CSV sang — nhưng đó là việc của Nguyễn, không phải việc agent tự làm | — | — |
| **D. Cầu nối API bên thứ ba (không khuyên)** | Có các gói như `pmt5api` (nói chuyện trực tiếp với broker, không cần terminal) nhưng cần API key trả phí; `mt5api` (REST server) vẫn cần máy Windows chạy terminal MT5. **Không dùng** vì tốn phí/không giải quyết được vấn đề Linux | — | Cần key trả phí — không dùng |

- **Lưu ý an toàn khi chạy script cài đặt:** chỉ tải script từ trang chính thức của MetaQuotes (kiểm tra lại URL trên trang hướng dẫn cài đặt Linux của MetaQuotes tại thời điểm chạy — **không dùng URL chép từ nguồn thứ cấp**); đọc qua nội dung script trước khi chạy (script cài gói hệ thống bằng sudo); không chạy script nào yêu cầu nhập mật khẩu MT5, token hay thông tin thanh toán.
- **Lưu ý kỹ thuật:** terminal MT5 dưới Wine cần WebView2 để hiển thị một số bảng; nếu terminal chạy nhưng không đăng nhập được thì kiểm tra lại Wine prefix và phiên bản Wine trước khi đổi phương án. Dữ liệu lịch sử MT5 lưu trong Wine prefix (`~/.mt5/...`) — sao lưu CSV xuất ra ngoài `~/workspace/ai-trading-bot/data/` ngay sau khi xuất, không để dữ liệu chỉ nằm trong Wine prefix.
- **Chưa xác minh:** chưa chạy thử cài đặt trên máy này ở giai đoạn nghiên cứu (giai đoạn này chỉ nghiên cứu, không cài đặt) — mọi bước trên đều là kế hoạch cho giai đoạn 2, cần kiểm chứng khi chạy thật và ghi kết quả vào REPORT v3.

**8.4.2 Server demo nào cho phép mở tài khoản demo nhanh / ít thông tin cá nhân nhất**

- **MetaQuotes-Demo (khuyên dùng đầu tiên):** server demo của chính MetaQuotes, có sẵn trong danh sách server của terminal MT5 (gõ tìm "MetaQuotes-Demo" trong cửa sổ mở tài khoản: File → Open an Account → chọn server → "Open a demo account"). Theo các hướng dẫn công khai, form đăng ký demo yêu cầu **họ tên + email** (số điện thoại thường là trường tùy chọn, có thể bỏ trống); **không yêu cầu giấy tờ tùy thân, không yêu cầu nạp tiền**; sau khi tạo, terminal hiển thị số login, mật khẩu chính (master password) và mật khẩu investor (chỉ đọc). **Chưa xác minh trực tiếp trên máy này** — giai đoạn 2 kiểm chứng khi mở thật: nếu form bắt buộc số điện thoại thật hoặc giấy tờ thì **DỪNG** và ghi rõ rào cản (theo giới hạn ủy quyền).
- **Cách giảm thông tin cá nhân tối đa:** dùng tên hiển thị chung chung (ví dụ "Demo User" — các hướng dẫn công khai ghi demo thường không xác minh danh tính thật) và một địa chỉ email **không phải email cá nhân của Nguyễn** (ví dụ email dùng một lần/alias tạo riêng cho mục đích demo — việc tạo email này do agent giai đoạn 2 tự quyết và ghi rõ vào REPORT v3; **tuyệt đối không dùng email, số điện thoại hay tên thật của Nguyễn**). Nếu MetaQuotes-Demo không cho phép mở mà không có email hợp lệ thì dùng email alias đó để nhận thông tin đăng nhập, rồi lưu thông tin đăng nhập vào file riêng **không commit lên GitHub** (xem §8.4.3).
- **Demo của broker phổ biến (phương án dự phòng):** demo Exness / IC Markets / XM mở qua cổng thông tin của broker (thường cũng chỉ cần tên + email, không cần giấy tờ cho demo). Ưu điểm: symbol và điều kiện giao dịch sát với broker thật (contract_size USOIL 100 hay 1.000, swap, spread) — có ích cho §6.2 và §8.3. Nhược điểm: mỗi broker yêu cầu đăng ký qua web, có thể gửi email marketing; chỉ dùng khi MetaQuotes-Demo không đủ dữ liệu (xem §8.4.3). **Không mở tài khoản live ở bất kỳ broker nào.**
- **Dữ liệu spot có sẵn tới đâu (chưa xác minh):** độ sâu lịch sử D1 trên MetaQuotes-Demo phụ thuộc server MetaQuotes (thường nhiều năm cho XAUUSD/USOIL/BTCUSD, nhưng **chưa xác minh** con số cụ thể cho từng symbol). Giai đoạn 2 kiểm tra ngay sau khi đăng nhập: số nến D1 có được cho từng symbol từ 01/01/2021 tới nay; nếu thiếu (ví dụ BTCUSD chỉ có từ 2023) thì ghi rõ và **không tự nối chuỗi** bằng proxy mà không ghi chú — phương án nối chuỗi (spot MT5 cho giai đoạn có dữ liệu + proxy Yahoo cho giai đoạn trước) phải được ghi rõ trong REPORT v3 với điểm nối cụ thể.
- **Mật khẩu investor (chỉ đọc):** sau khi mở demo, dùng **investor password** (không phải master password) cho mọi truy cập bằng code — đúng luật TCU (Bài 14: `trade_mode == DEMO` và `trade_allowed == False`, fail-closed [S1]). Không bao giờ dán mật khẩu vào chat, không commit file chứa mật khẩu lên GitHub; lưu trong `.env` local (đã chặn khỏi Git) hoặc file riêng ngoài repo.

**8.4.3 Kế hoạch xuất CSV (để agent xây dựng làm theo)**

| Mục | Kế hoạch |
|---|---|
| Symbol cần xuất | **XAUUSD, XAGUSD, USOIL, UKOIL, BTCUSD, ETHUSD** (đủ cho 6 phương pháp + 3 cặp QM-05). Kiểm tra tên symbol thực tế trên server demo (có thể có hậu tố, ví dụ `XAUUSD`, `USOIL`, `BTCUSD` trên MetaQuotes-Demo; broker khác có thể là `XBRUSD`, `BTCUSD.a`… — ghi tên đúng vào README dữ liệu) |
| Khung thời gian | **D1 là chính** (mọi phương pháp đều có khung D1). Thêm **H4** cho QM-01/QM-03/QM-05 nếu dung lượng cho phép (đặc tả gốc cho phép H4; H4 tăng số lệnh, phục vụ giới hạn mẫu nhỏ §7-#4 — nhưng báo cáo H4 riêng, không gộp với D1). M1 chỉ khi cần đo spread theo giờ (§8.3.3) — không bắt buộc |
| Khoảng thời gian | Từ **01/01/2021** tới ngày xuất (khớp cửa sổ v2 để đối chiếu được). Ghi rõ ngày xuất và nến cuối của từng symbol |
| Cách xuất (2 cách, dùng cách nào tiện hơn) | (1) **Trong terminal MT5:** View → Symbols → chọn symbol → tab Bars → chọn D1 + khoảng ngày → Export Bars (ra CSV). (2) **Bằng Python qua terminal đang chạy:** dùng thư viện `MetaTrader5` chạy **trong Wine** (Python trên Windows giả lập) với investor password: `mt5.initialize(login, password=investor_password, server="MetaQuotes-Demo")`, kiểm tra `account_info().trade_mode == DEMO`, rồi `mt5.copy_rates_range(symbol, mt5.TIMEFRAME_D1, start, end)` và `mt5.symbol_info(symbol)` để lấy contract_size, volume_min/step, swap_long/swap_short, digits, spread. Cách (2) cho phép xuất đồng loạt + lấy luôn thông số hợp đồng — khuyên dùng nếu chạy được Python trong Wine; cách (1) là dự phòng không cần code |
| Nơi lưu | `data/mt5_spot/` trong repo: `XAUUSD_spot.csv`, `USOIL_spot.csv`, `BTCUSD_spot.csv`, `XAGUSD_spot.csv`, `UKOIL_spot.csv`, `ETHUSD_spot.csv` + file `data/mt5_spot/README.md` ghi: server demo, ngày xuất, symbol đúng tên, múi giờ máy chủ (đo lệch so với UTC), số nến mỗi file, thông số hợp đồng từng symbol (contract_size, min lot, swap long/short, ngày đo swap) |
| Kiểm tra chất lượng sau xuất | Như §6.1 (nến thiếu, High < Low, giá ≤ 0, rollover — **spot không có rollover** nên không còn khoảng nhảy này, đó chính là lợi ích); đối chiếu giá đóng spot với GC=F/CL=F/BTC-USD cùng ngày để đo basis; ghi chênh lệch vào REPORT v3 |
| Bảo mật | File `.env` chứa login/password demo **không commit**; mật khẩu investor chỉ dùng để đọc; không ghi mật khẩu vào `data/mt5_spot/README.md` hay bất kỳ file nào trong repo. Thông tin đăng nhập demo lưu local, ngoài Git |

**8.4.4 Việc phải làm sau khi có dữ liệu spot (đối chiếu với proxy)**

1. Chạy lại **toàn bộ** backtest + Walk-Forward + OOS + Monte Carlo + stress test trên dữ liệu spot (cùng tham số, cùng vốn, cùng phí) cho từng phương pháp × thị trường.
2. Lập bảng đối chiếu spot vs proxy (GC=F/CL=F/BTC-USD): chênh lệch return/Sharpe/MaxDD/số lệnh/win rate từng phương pháp; số tín hiệu khác nhau; chênh lệch giá đóng trung bình và lớn nhất.
3. Đối chiếu lại **điều kiện khai tử** trên dữ liệu spot (đặc biệt QM-04 trên vàng và QM-05 cặp Vàng/Bạc — kết luận loại có thể thay đổi nếu dữ liệu khác).
4. Báo cáo tất cả trong REPORT.md v3 với một mục riêng "Spot vs Proxy"; nếu kết quả khác biệt lớn thì kết luận chính của v3 lấy theo dữ liệu spot (vì spot sát với thị trường MT5 thật hơn), và ghi rõ proxy chỉ còn là nguồn đối chiếu.

**8.4.5 Phương án dự phòng nếu MT5 không mở được demo mà không cần thông tin cá nhân**

Nếu mọi đường mở demo đều bắt buộc thông tin cá nhân thật (số điện thoại, giấy tờ) thì **DỪNG** ở bước đó theo ủy quyền, ghi rõ rào cản, và dùng nguồn spot miễn phí tốt nhất sau đây (xếp theo độ ưu tiên):

| Ưu tiên | Nguồn spot miễn phí dùng được bằng code | Dùng cho | Hạn chế (ghi rõ) |
|---|---|---|---|
| 1 | **Yahoo Finance `XAUUSD=X`** (spot vàng, USD/oz — đã xác nhận tồn tại qua trang tổng hợp PortfoliosLab: "Gold Spot Price US Dollar (XAUUSD=X)", giá 27/11/2026 ~3.652 USD, khớp giá spot) | Vàng spot | **Chưa xác minh** tải được bằng yfinance hay không và lịch sử dài tới đâu — giai đoạn 2 thử tải trực tiếp; nếu được thì đây là nguồn spot tốt nhất không cần tài khoản. Lưu ý: `XAUUSD=X` là chuỗi FX-like, có thể chỉ có giá đóng (không đủ OHLC đầy đủ) — kiểm tra cột dữ liệu khi tải |
| 2 | **FRED `GOLDAMGBD228NLBM`** (giá vàng LBMA, tải CSV không cần key qua `fredgraph.csv?id=...`) | Vàng spot (đối chiếu) | Đây là **giá fix LBMA** (2 lần/ngày), không phải giá đóng phiên — chỉ có 1 giá/ngày, không có OHLC; chỉ dùng để đối chiếu xu hướng dài hạn, không thay thế nến D1 cho backtest |
| 3 | **Stooq `xauusd`** (CSV miễn phí, `stooq.com/q/d/l/?s=xauusd&i=d`) | Vàng spot | Từ ~03/2026 Stooq chặn tải trực tiếp bằng script (trả về trang kiểm tra trình duyệt, cần key miễn phí lấy tay trên trang + mã 4 ký tự) — **không chạy tự động được**; chỉ dùng để tải tay khi cần |
| 4 | **Yahoo `BTC-USD`, `ETH-USD`** | BTC/ETH spot | Đã là spot, dùng được ngay bằng yfinance (không cần MT5) |
| 5 | **Giữ proxy GC=F / CL=F / BZ=F** | Vàng/dầu | Vẫn là proxy futures (có rollover) — nếu phải dùng thì ghi rõ "vẫn là proxy, khác GC=F ở điểm nào" → trả lời: không khác, vẫn là proxy cũ; chỉ dùng khi mọi nguồn spot đều thất bại, và ghi rõ trong REPORT v3 rằng giới hạn #1 (§7) **chưa được khắc phục** |

**8.4.6 Nguồn cho mục này**

- Môi trường máy đo trực tiếp ngày 29/11/2026 (lệnh kiểm tra hệ thống): Ubuntu 24.04.5 LTS, 4 CPU, RAM 7,7 GB, trống 115 GB, chưa có Wine, gói `MetaTrader5` không import được.
- Tài liệu công khai về cài MT5 trên Linux qua Wine và script chính thức của MetaQuotes (các hướng dẫn độc lập, cập nhật 10/2026): yêu cầu Ubuntu 22.04+/Debian 11+, Wine 8.0+ (khuyên 9.x), RAM ≥ 2 GB, trống ≥ 3 GB; terminal mặc định trong `~/.mt5/drive_c/Program Files/MetaTrader 5`.
- Hướng dẫn mở tài khoản demo MT5 (MetaQuotes-Demo): form họ tên + email, điện thoại thường tùy chọn, không cần giấy tờ hay nạp tiền; mật khẩu investor chỉ đọc — **chưa xác minh trực tiếp trên máy này**.
- Blog tyolab (2025): gói Python `MetaTrader5` chỉ chạy trên Windows (cần terminal MT5 đang chạy); xuất Bars trong terminal qua View → Symbols → Bars → Export Bars; độ sâu lịch sử phụ thuộc server của broker; volume trên CFD là tick volume.
- Ủy quyền của Nguyễn ngày 29/11/2026 (ghi trong MEMORY.md cùng ngày): cho toàn quyền tự lấy dữ liệu demo MT5; chỉ demo, không tiền thật, không dùng thông tin cá nhân/thanh toán của Nguyễn.
- **Lưu ý về nguồn:** một kết quả tìm kiếm trong lúc nghiên cứu mục này bị hệ thống gắn cờ kiểm tra an toàn nên tôi **không dùng** các lệnh/URL cài đặt trong đó; các bước trên chỉ dùng nguồn chính thức (MetaQuotes), phép đo môi trường của chính mình, và các nguồn đã xác minh ở lượt nghiên cứu trước. Giai đoạn 2 kiểm chứng lại URL trang cài đặt Linux chính thức của MetaQuotes trước khi chạy.
- **Kết quả giai đoạn 2 (29/11/2026): CHƯA lấy được spot.** Bước kiểm chứng lại trang cài đặt Linux chính thức của MetaQuotes đã bị hệ thống gắn cờ kiểm tra an toàn nên **dừng phần tải/cài MT5, không tải/chạy bất kỳ installer nào**. Rào cản môi trường độc lập: RAM khả dụng chỉ ~0,9 GB, VM headless (cần Xvfb + thao tác GUI), chưa có Wine; đăng ký demo cần họ tên + email (không có email để dùng). Nguồn dự phòng XAUUSD=X (404 delisted), FRED LBMA (bị chặn), Stooq (thử thách JS) đều thất bại. Chi tiết đầy đủ trong REPORT.md §14.

### 8.5 Dashboard paper-trading hàng ngày — đặc tả (trang HTML tĩnh, chạy local, không cần server)

**Mục tiêu:** mỗi ngày (sau khi chạy paper-trading), tự sinh một trang HTML tĩnh xem được bằng trình duyệt local, không cần server, không cần đăng nhập, không gửi dữ liệu ra ngoài.

**Nguồn dữ liệu đầu vào:** các file JSON paper-trading hiện có (`reports/paper_QM-*.json`, `reports/paper_summary.json`) + file trạng thái mới do script paper-trading ghi thêm (vốn hiện tại, drawdown, lệnh gần nhất, ngày chạy). Ở v3, mở rộng cho 3 thị trường: mỗi phương pháp × thị trường có một file riêng hoặc một file tổng có trường `market`.

**Nội dung trang (tối thiểu):**
1. **Tiêu đề + thời gian cập nhật:** ngày chạy paper-trading (giờ VN), cửa sổ dữ liệu tới ngày nào, vốn demo dùng cho paper-trading.
2. **Bảng tổng quan (một dòng mỗi phương pháp × thị trường):** mã phương pháp, thị trường, trạng thái hiện tại (đang giữ vị thế / đứng ngoài tiền mặt / chờ tín hiệu), vốn hiện tại (USD), return từ đầu kỳ paper (%), drawdown hiện tại (%), lệnh gần nhất (ngày, hướng, giá vào, SL, kết quả nếu đã đóng), số lệnh trong 30 ngày.
3. **Chi tiết từng phương pháp (một khối riêng):** tín hiệu hiện tại (EMA20/EMA100, momentum 126 phiên, Donchian H55/L20, RSI(2)/SMA100, z-score spread, P(lãi) ML — chỉ hiện chỉ báo thuộc phương pháp đó), giá hiện tại, khoảng cách tới tín hiệu tiếp theo (ví dụ: EMA20 thấp hơn EMA100 bao nhiêu), nhật ký lệnh 30 ngày (bảng: ngày vào, ngày ra, hướng, giá vào/ra, lot, P/L ròng, lý do ra).
4. **Cảnh báo:** kill switch có kích hoạt trong 30 ngày không (ngày, mức lỗ); drawdown vượt −10% không; dữ liệu có nến thiếu/khuyết không; OOS 2026 âm (nhắc lại cảnh báo trung thực của REPORT).
5. **Chân trang:** "Chỉ paper-trading. Không phải lời khuyên đầu tư." + đường dẫn tới REPORT.md và ngày sinh báo cáo.

**Cách vận hành (đặc tả cho giai đoạn 2):**
- Script mới `scripts/make_dashboard.py`: đọc các file `reports/paper_*.json` + `reports/paper_summary.json`, sinh file `reports/dashboard.html` (một file duy nhất, CSS inline, không phụ thuộc mạng, không dùng thư viện ngoài trừ khi đã có sẵn local). Mở bằng trình duyệt: `file://.../reports/dashboard.html`.
- Script chạy hàng ngày: chạy sau `scripts/run_paper.py` (thủ công hoặc cron local trên máy này — cron chỉ chạy khi máy bật; ghi rõ trong README v3 cách chạy: `python -m scripts.run_paper && python -m scripts.make_dashboard`).
- Không lưu mật khẩu, token, thông tin tài khoản nào vào dashboard; không gửi dữ liệu ra ngoài; file HTML nằm trong `reports/` (không commit dữ liệu nhạy cảm — dữ liệu paper-trading đã là dữ liệu mô phỏng công khai trong repo).
- **Chưa xác minh:** chưa có mẫu dashboard nào trong repo v2 để đối chiếu — đây là thiết kế mới hoàn toàn; giai đoạn 2 tự do chọn bố cục miễn là đủ 5 nội dung trên.

### 8.6 QM-03 với vốn nhỏ hơn — tài khoản cent/micro

**8.6.1 Cấu trúc tài khoản cent/micro (ví dụ điển hình: Exness Standard Cent — tra cứu công khai ngày 29/11/2026)**

| Mục | Exness Standard Cent (theo Exness Help Center) | Ghi chú |
|---|---|---|
| Đơn vị tiền | Số dư hiển thị bằng **cent** (USC), không phải USD: nạp 10 USD hiển thị 1.000 USC | Tiền thật vẫn là USD, chỉ hiển thị theo cent |
| Cent lot | **1 cent lot = 100.000 cent = 1.000 USD = 0,01 standard lot** | Tức là 1 cent lot vàng = 1 oz (0,01 standard lot × 100 oz) |
| Symbol | Hậu tố `-c` (XAUUSDc, XAGUSDc, USOILc, UKOILc; BTCUSDc/ETHUSDc chỉ có trên MT5, không có trên MT4) | Trên một số nguồn thứ cấp ghi hậu tố `m` (XAUUSDm) cho tài khoản cent/mini — **chưa xác minh** ký hiệu nào đúng trên server demo; kiểm tra trực tiếp trên MT5 |
| Khối lượng tối thiểu | **0,01 lot** (theo bảng điều kiện Help Center) | **Điểm chưa rõ quan trọng:** 0,01 lot ở đây là 0,01 **cent lot** (= 0,01 oz vàng) hay 0,01 standard lot (= 1 oz)? Help Center nói tài khoản cent "dùng cent lot thay cho standard lot" và "1 cent lot = 0,01 standard lot", nên 0,01 lot trên tài khoản cent hợp lý nhất là 0,01 cent lot = **0,01 oz** — nhưng một số nguồn thứ cấp lại viết tối thiểu 0,01 lot = 1 oz cho mọi loại tài khoản. **Chưa xác minh — giai đoạn 2 bắt buộc kiểm tra trực tiếp symbol specification XAUUSDc trên MT5 demo trước khi kết luận** |
| Khối lượng tối đa | 200 lot (ngày và đêm) | — |
| Phí vàng | Standard Cent: **không hoa hồng** (phí nằm trong spread); Raw Spread: 3,5 USD/lot/chiều; Zero: 5,5 USD/lot/chiều | Spread Standard Cent "từ 0,3 pip" (pip vàng = 0,01 USD theo Exness) — tức từ ~0,003 USD/oz theo cách ghi này, **chưa xác minh** vì con số này thấp bất thường so với spread đo được 0,18–0,55 USD/oz; có thể "pip" ở đây tính theo đơn vị khác — **không dùng con số 0,3 pip này để tính phí khi chưa kiểm chứng** |
| Đòn bẩy | 1:Unlimited (theo Help Center) | Đòn bẩy không làm giảm vốn tối thiểu theo rủi ro 1%/lệnh — chỉ làm giảm ký quỹ; **không dùng đòn bẩy cao để biện minh cho vốn nhỏ** |
| XAUUSD247 (vàng giao dịch 7 ngày) | Không có trên Standard Cent | — |

- Các loại tài khoản cent/micro khác (XM Micro, FBS Cent, v.v.): **chưa tra cứu** trong nghiên cứu này — chỉ nghiên cứu Exness Standard Cent làm ví dụ điển hình. Giai đoạn 2 nếu muốn so sánh thì tra cứu thêm và ghi rõ nguồn.

**8.6.2 Vốn tối thiểu lý thuyết mới cho QM-03 (tính theo công thức v2, hai trường hợp)**

Công thức v2 (`required_equity` [S4 §4]): vốn tối thiểu để vào 1 lệnh = max(ràng buộc rủi ro, ràng buộc phơi nhiễm), với lot tối thiểu 0,01 và làm tròn hai lần. Trên vàng 2026, v2 đo được: QM-03 min **35.391 USD**, median **41.122 USD** (lệnh dễ nhất / tín hiệu điển hình [S4 §4]) với lot tối thiểu 0,01 standard lot = 1 oz.

- **Trường hợp A — nếu 0,01 lot trên tài khoản cent = 0,01 oz (nhỏ hơn 100 lần):** mọi ngưỡng vốn chia cho 100 (vì lot nhỏ hơn 100 lần thì vốn cần để đạt cùng rủi ro 1% cũng nhỏ hơn 100 lần, bỏ qua hiệu ứng làm tròn). QM-03 năm 2026: min ≈ **354 USD**, median ≈ **411 USD**. Vốn 500–1.000 USD (tức 50.000–100.000 USC hiển thị) sẽ đủ cho hầu hết tín hiệu QM-03 trên vàng 2026. **Đây là tính toán lý thuyết từ công thức v2 — chưa xác minh vì tiền đề (0,01 oz) chưa xác minh.**
- **Trường hợp B — nếu 0,01 lot trên tài khoản cent vẫn = 1 oz:** ngưỡng vốn **không đổi** (35.391 / 41.122 USD); tài khoản cent chỉ đổi đơn vị hiển thị, không giúp vốn nhỏ hơn. Khi đó lộ trình "QM-03 với vốn nhỏ" là **không khả thi** theo cách này và phải ghi rõ lý do.
- **Cảnh báo bắt buộc ghi trong REPORT v3:** (a) tài khoản cent thường có **spread rộng hơn** tài khoản standard (chưa có số đo — cần dữ liệu phí thật từ MT5 demo, xem §8.3); phí rộng hơn làm giảm return của QM-03, phương pháp vốn đã nhạy phí (10/20 bp); (b) vốn nhỏ + rủi ro 1%/lệnh vẫn đúng luật, nhưng vốn vài trăm USD thì **một lệnh thua 1% chỉ là vài USD** — hệ thống vẫn chạy đúng luật nhưng ý nghĩa thực tế thấp; (c) **không** dùng đòn bẩy cao để "bù" vốn nhỏ; (d) tài khoản cent chỉ nên dùng để **kiểm thử phương pháp với vốn nhỏ**, không phải để giao dịch tiền thật — phạm vi dự án vẫn là paper-trading/demo.

**8.6.3 Cần dữ liệu phí thật hay giả định nào để kiểm thử được**

- **Bắt buộc cần (đọc từ MT5 demo):** symbol specification XAUUSDc (contract_size, volume_min, volume_step, spread hiện tại, swap_long/swap_short, đơn vị tiền tệ) + đo spread trung bình theo giờ trong 30 ngày (nếu có dữ liệu tick/M1).
- **Nếu không lấy được phí thật:** dùng kịch bản §8.3.3 (thấp/trung bình/cao) với **GIẢ ĐỊNH ghi rõ**: spread tài khoản cent = spread standard × 1,5 (GIẢ ĐỊNH, chưa có căn cứ đo) và chạy độ nhạy; kết luận về vốn tối thiểu phải ghi rõ "áp dụng với giả định phí này".
- **Kiểm thử cần chạy:** backtest QM-03 vàng với lot tối thiểu 0,01 oz (trường hợp A) ở cả 3 kịch bản phí; so sánh return/Sharpe/MaxDD/số lệnh với bản standard lot (v2); đối chiếu điều kiện khai tử QM-03 (> 12 lệnh thua liên tiếp hoặc kỳ vọng ròng/lệnh âm sau phí 2×) trên cả hai loại tài khoản.
- **Kết quả giai đoạn 2 (29/11/2026): CHƯA kết luận được.** Tiền đề chưa xác minh được vì không lấy được MT5 demo (§8.4). Chỉ làm được tính toán có điều kiện trường hợp A với giả định phí ghi rõ (spread cent = spread standard × 1,5, tức 15 bp): vốn tối thiểu giải tích QM-03 vàng 2026 min 353,52 / median 411,22 USD (chia đúng 100 lần); backtest lot 0,01 oz @10k phí 1x: 18 lệnh, +11,85%, Sharpe 0,51; @1k phí ×1,5: 18 lệnh, +10,44%, Sharpe 0,49. Nếu trường hợp B đúng thì ngưỡng vốn không đổi. Chi tiết đầy đủ trong REPORT.md §11.

---

## 9. BỔ SUNG 3 — Lưu ý cho giai đoạn xây dựng (không thực hiện ở giai đoạn này)

> Những điểm dưới đây là **quy trình bắt buộc** cho agent xây dựng ở giai đoạn 2. Giai đoạn nghiên cứu này không thực hiện chúng — chỉ ghi lại để không bị bỏ sót.

### 9.1 Vòng lặp xây + kiểm thử (lặp cho tới khi đạt)

Sau **mỗi vòng** xây dựng + kiểm thử (mỗi lần thêm một thị trường, một phương pháp, một hạng mục lộ trình, hoặc một sửa đổi), thực hiện đủ các bước sau rồi mới sang vòng tiếp theo:

1. **Chạy toàn bộ test:** `.venv/bin/python -m pytest tests/ -q` — phải **pass hết** (mục tiêu v3: giữ 47 test v2 pass + thêm test mới cho dữ liệu 3 thị trường, Risk Parity, cặp QM-05 mới, mô hình swap, dashboard). Test đỏ thì dừng lại sửa, **không sửa test cho pass** (luật TCU: test đỏ thì sửa code, không sửa test [S1]).
2. **Chạy lại backtest + phân tích toàn diện:** `scripts/run_backtest.py` và `scripts/run_analysis.py` (mở rộng cho 3 thị trường) — ghi kết quả mới vào `reports/` với ngày chạy.
3. **Đối chiếu với vòng trước:** lập bảng so sánh vòng N vs vòng N−1 (return/Sharpe/MaxDD/số lệnh từng phương pháp × thị trường; ngưỡng vốn tối thiểu; kết luận khai tử). Mọi thay đổi số liệu phải giải thích được (do dữ liệu mới, do sửa bug, hay do thay đổi luật — nếu do thay đổi luật thì phải ghi rõ luật cũ/luật mới và lý do).
4. **Cập nhật REPORT.md:** sau mỗi vòng, cập nhật REPORT (không để REPORT lạc hậu so với code quá một vòng).
5. **Lặp lại** cho tới khi: (a) test pass hết; (b) các mục lộ trình làm được đều xong (xem §9.2); (c) các giới hạn còn lại đều ghi rõ lý do không khắc phục được và cần gì để khắc phục (xem §9.3).

### 9.2 Điều kiện xong cho từng mục lộ trình (định nghĩa "xong")

| Mục lộ trình (README v2) | Định nghĩa "xong" ở v3 |
|---|---|
| QM-02/QM-06 bản 3 tài sản | Backtest rổ 3 tài sản chạy được; benchmark chia đều 1/3 (QM-02) và Equal Weight + bản không ML (QM-06) có số liệu; điều kiện khai tử đối chiếu xong; kết quả đối chiếu với bản 1 tài sản v2 trong REPORT v3 |
| Thêm dữ liệu 2026 mới nhất | Mọi ticker tải tới ngày chạy gần nhất; ghi rõ ngày tải + nến cuối từng ticker; OOS mở rộng và báo cáo rõ cửa sổ OOS |
| Mô hình hoá swap và spread theo giờ | Engine tính swap theo số đêm giữ (×3 thứ Tư cho vàng; dầu/BTC theo `swap_3day` MT5); chạy đủ 3 kịch bản §8.3.3; bảng độ nhạy theo kịch bản có trong REPORT v3; nếu có dữ liệu tick MT5 thì thêm đo spread theo giờ, nếu không thì ghi rõ chưa đo được |
| Dữ liệu spot XAUUSD từ MT5 Demo thay cho proxy GC=F | Dữ liệu spot đã xuất theo §8.4.3, có `data/mt5_spot/README.md`; toàn bộ backtest/WF/OOS/Monte Carlo chạy lại trên spot; bảng đối chiếu spot vs proxy có trong REPORT v3 |
| Dashboard paper-trading hàng ngày | `scripts/make_dashboard.py` sinh được `reports/dashboard.html` đủ 5 nội dung §8.5; mở bằng trình duyệt local xem được; README v3 ghi cách chạy hàng ngày |
| QM-03 với vốn nhỏ (tài khoản cent/micro) | Đã kiểm tra trực tiếp XAUUSDc trên MT5 demo và kết luận rõ trường hợp A hay B (§8.6.2); backtest QM-03 lot nhỏ chạy ở 3 kịch bản phí (nếu trường hợp A); REPORT v3 ghi vốn tối thiểu mới + cảnh báo spread/đòn bẩy |

### 9.3 Giới hạn còn lại — cách ghi trong REPORT v3

Với mỗi giới hạn trong §7 chưa khắc phục được hoàn toàn ở v3, REPORT v3 phải có một dòng riêng ghi rõ 3 điều: **(1) lý do không khắc phục được** (ví dụ: dữ liệu quá khứ hữu hạn; swap thay đổi hàng ngày; tương quan khủng hoảng không dự báo được); **(2) ảnh hưởng còn lại tới kết quả** (ví dụ: khoảng tin cậy Monte Carlo vẫn rộng; OOS vẫn chỉ 1–2 năm); **(3) cần gì để khắc phục trong tương lai** (ví dụ: thêm năm dữ liệu mới; đo swap/spread thật từ tài khoản demo của chính mình; chờ dữ liệu spot MT5 dài hơn).

### 9.4 Quyết định còn mở — cần chốt ở giai đoạn 2 (ghi rõ lựa chọn vào REPORT v3)

1. **Lớp 1 của QM-06:** dùng QM-01, QM-02, hay cả hai (tín hiệu hợp nhất)? Mặc định đề xuất: chạy cả hai biến thể và báo cáo ablation riêng — không chọn ngầm.
2. **Tổng rủi ro khi chạy nhiều cặp QM-05 cùng lúc:** cộng dồn 0,5–1%/cặp hay giới hạn tổng (ví dụ tối đa 1%/toàn bộ QM-05)? Trang gốc không ghi — đề xuất mặc định: giới hạn tổng rủi ro QM-05 ≤ 1% vốn, ghi rõ là lựa chọn của dự án.
3. **Nhãn ML của QM-06:** giữ "lợi suất 5 phiên tới > 0" của v2 (để so sánh được với v2) — ghi rõ đây là lựa chọn triển khai, không phải đặc tả TCU.
4. **SL tính lot cho QM-02:** v2 mượn 2,5×ATR(14) của QM-01; ở bản rổ 3 tài sản, giữ cách này hay dùng SL riêng từng mã (ví dụ 2×ATR như QM-03)? Đề xuất: giữ 2,5×ATR như v2 để so sánh được, ghi rõ là lựa chọn triển khai.
5. **Quy ước chân Y/X của QM-05:** Y = mã đầu tiên trong tên cặp (XAUUSD, USOIL, BTCUSD), X = mã thứ hai — ghi rõ trong REPORT v3.
6. **Mục tiêu vol QM-01:** giữ 12%/năm chung cho cả 3 mã theo đúng chữ trên trang, hay đặt riêng từng mã? Đề xuất: giữ 12% chung (đúng đặc tả), đo độ nhạy 10%/15% và báo cáo.
7. **Dữ liệu chính của v3:** spot MT5 (nếu lấy được) hay proxy Yahoo? Đề xuất: spot là chính, proxy là đối chiếu — ghi rõ trong REPORT v3.

### 9.5 Những gì KHÔNG làm ở giai đoạn 2 (nhắc lại để không vượt phạm vi)

- Không nối broker thật, không gửi lệnh thật, không dùng tiền thật — chỉ paper-trading/demo.
- Không mở tài khoản live/thật dưới mọi hình thức; không nạp tiền.
- Không dùng thông tin cá nhân, số điện thoại, giấy tờ hay thông tin thanh toán của Nguyễn; nếu bước nào bắt buộc thì dừng và ghi rõ.
- Không đẩy code lên GitHub trong giai đoạn 2 trừ khi có chỉ đạo mới (nhiệm vụ gốc: chỉ làm local).
- Không tối ưu tham số trên dữ liệu rồi báo cáo trên cùng dữ liệu; không chỉnh tham số để OOS đẹp lên.
- Không đưa dữ liệu TradingView MCP vào script/log/phiếu (ToU mục 27).
- Không sửa test cho pass; không sửa điều kiện khai tử sau khi đã xem kết quả.

---

## Nguồn bổ sung cho các phần Bổ sung 1–2 (tra cứu ngày 29/11/2026)

- **S8a — Đợt giảm WTI/BTC:** tra cứu web 29/11/2026 (các bảng giá lịch sử WTI và drawdown BTC). Chưa xác minh bằng dữ liệu tải về — giai đoạn 2 đo lại từ dữ liệu đã tải.
- **S8b — Spread/swap thực tế:** trang tổng hợp ibfxw.com (cập nhật 27–28/11/2026: IC Markets Standard XAUUSD spread trung bình 0,181 USD, swap long −50,11/short +34,24 USD/lot/đêm; WTI spread 0,020, swap +3,04/−6,52; BTCUSD spread 5,24, swap −20,00%/0,00%); fxtremes.com (swap vàng giữa 02/2026: Exness −58,00/+56,30; XM −62,21/+57,52; IC Markets −58,40/+50,94); metatrader-vps.com (đo trực tiếp từ server MT5 IC Markets 25/08/2026: XAUUSD swap −62,717/+44,41); trang Exness (spread XAUUSD Standard đo 08/10/2026: 0,24 USD/oz). Tất cả đều là nguồn thứ cấp hoặc đo tại một thời điểm — swap/spread thay đổi hàng ngày.
- **S8c — Tài khoản Exness Standard Cent:** Exness Help Center (Standard Cent: 1 cent lot = 0,01 standard lot; số dư hiển thị bằng cent; symbol hậu tố `-c`; XAUUSDc/XAGUSDc/USOILc/UKOILc/BTCUSDc/ETHUSDc; khối lượng tối thiểu 0,01 lot; không hoa hồng vàng trên Standard Cent; đòn bẩy 1:Unlimited) và các trang tổng hợp độc lập (onforex.co, exrebates.com — kiểm chứng 10–21/11/2026). Điểm chưa rõ về 0,01 lot = 0,01 oz hay 1 oz đã ghi rõ trong §8.6.1.
- **S8d — Nguồn spot miễn phí:** PortfoliosLab (XAUUSD=X tồn tại, giá ~3.652 USD ngày 27/11/2026); GitHub finfluencer-audit/references/market-data.md (chuỗi dự phòng Yahoo → Stooq → FRED; `GOLDAMGBD228NLBM` là giá fix LBMA; Stooq chặn tải trực tiếp từ ~03/2026); financialliterature.com (Stooq cần key miễn phí + mã 4 ký tự từ 03/2026).
- **S8e — MT5 trên Linux / demo ẩn danh:** xem §8.4.6. Môi trường máy đo trực tiếp ngày 29/11/2026. Một kết quả tìm kiếm trong lúc nghiên cứu mục này bị hệ thống gắn cờ kiểm tra an toàn nên không dùng các lệnh/URL cài đặt trong đó; giai đoạn 2 kiểm chứng lại URL trang cài đặt Linux chính thức của MetaQuotes trước khi chạy.
- **S8f — Dữ liệu yfinance hiện có:** kiểm tra trực tiếp file cache ngày 29/11/2026: `data/XAUUSD.csv` và `data/XAGUSD.csv` đều tới nến 27/11/2026.

---

*Hết tài liệu nghiên cứu v3. Giai đoạn này chỉ nghiên cứu — không sửa code, không chạy backtest mới, không cài đặt MT5, không đẩy lên GitHub.*
