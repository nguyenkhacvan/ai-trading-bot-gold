# Báo cáo kiểm thử — Bot AI Trading 3 thị trường, bản v3.1 (6 phương pháp)

> **Bản sửa v3.1 (29/11/2026): sửa lỗi thiết kế engine rổ** — kill switch
> (−2%/ngày) trước đây chỉ cấm vào lại 1 phiên rồi cho vào lại ngay, làm
> rổ vào–bị đóng–vào lại liên tục trong đợt giảm (paper 30 ngày QM-02 rổ
> −19,50%). Từ v3.1, kill switch **cấm vào lại tới ngày quyết định (tái
> cân bằng) tiếp theo** (`src/portfolio.py`, cờ `ks_blocked`; test mới
> trong `tests/test_portfolio.py`). Toàn bộ pipeline danh mục đã chạy lại
> (`run_portfolio`, `run_paper`, `run_analysis`, `make_dashboard`) và
> chạy lại lần 2 để đối chiếu — 3 file JSON chính giống hệt lần 1 (trừ
> timestamp). **Mọi số rổ trong báo cáo này là số mới sau khi sửa** (so
> với số v3 cũ ghi trong từng mục); số đơn tài sản và cặp không đổi vì
> engine đó không đụng tới.

Ngày chạy: 29/11/2026. Dữ liệu: Yahoo Finance (proxy), 6 mã — vàng GC=F
(XAUUSD), bạc SI=F (XAGUSD), dầu WTI CL=F (USOIL), dầu Brent BZ=F
(UKOIL), BTC-USD (BTCUSD), ETH-USD (ETHUSD); cửa sổ 04/01/2021 →
27/11/2026 (BTC/ETH tới 28/11/2026). Toàn bộ số liệu dưới đây là kết
quả chạy thật, không ước lượng. File số liệu gốc: `reports/backtest_results.json`
(219 dòng, vốn 10.000 USD), `reports/analysis_results.json` (quét vốn,
ngưỡng vốn, WF, OOS, độ nhạy, Monte Carlo, stress test, swap, cent),
`reports/pairs_results.json` (QM-05 cả 3 cặp),
`reports/portfolio_results.json` (rổ QM-02/QM-06 + benchmark),
`reports/qm04_fee_sensitivity.json` (QM-04 phí 5/10/15/20 bp),
`reports/kill_conditions_v3.json` (đối chiếu khai tử),
`reports/paper_*.json` (paper-trading 30 ngày).

> **Phạm vi:** chỉ paper-trading (mô phỏng). Hệ thống KHÔNG nối broker thật,
> KHÔNG gửi lệnh thật, KHÔNG dùng tiền thật. Đây không phải lời khuyên đầu
> tư; kết quả quá khứ không đảm bảo tương lai.

> **Ghi chú kế thừa (đọc trước):** phần lớn công việc v3 đã được agent xây
> dựng trước làm xong trước khi gặp sự cố runtime: dữ liệu đủ 6 mã, code
> `src/pairs.py`, `src/portfolio.py`, `src/swap.py`, các script
> `run_pairs.py`, `run_portfolio.py`, `make_dashboard.py`, và toàn bộ kết
> quả trong `reports/` (ngày sinh 28/11/2026 23:28–23:47 UTC). Trong giai
> đoạn này tôi đã **kiểm chứng lại bằng cách chạy lại toàn bộ pipeline**
> (`run_backtest`, `run_analysis`, `run_pairs`, `run_portfolio`,
> `run_paper`, `make_dashboard`): cả 5 file JSON kết quả chính **giống hệt**
> vòng trước (chỉ khác timestamp), tức kết quả của agent trước tái lập
> được 100%. Phần tôi làm mới: (1) bảng độ nhạy phí QM-04 5/10/15/20 bp
> (`scripts/run_qm04_fee_sensitivity.py`) — phát hiện các con số QM-04
> ghi trong `src/config.py` **không khớp** lần chạy kiểm chứng nên đã sửa
> lại theo số thật (xem §2); (2) script đối chiếu khai tử
> (`scripts/check_kill_conditions.py`); (3) kiểm chứng tay 1 giao dịch
> QM-01 trên dầu và BTC (đều KHỚP, xem §13); (4) sửa test theo ngữ nghĩa
> v3 + 29 test mới (76/76 pass); (5) thử lấy dữ liệu spot MT5 và nguồn
> spot miễn phí — **không lấy được**, xem §14; (6) viết lại REPORT.md và
> README.md thành bản v3.

## 0. Phạm vi v3 và dữ liệu

- **Phạm vi mới so với v2:** đủ 6 phương pháp QM-01..QM-06 trên cả 3 thị
  trường XAUUSD/USOIL/BTCUSD; QM-02 khôi phục bản rổ 3 tài sản (tỉ trọng
  ∝ 1/σ) + benchmark chia đều 1/3; QM-06 khôi phục Risk Parity 3 tài sản
  (Ledoit-Wolf) + ablation ML (lớp 1 = QM-01 hoặc QM-02, có/không ML);
  QM-04 kiểm thử lại riêng từng thị trường; QM-05 kiểm thử cả 3 cặp
  (Vàng/Bạc, WTI/Brent, BTC/ETH).
- **Dữ liệu (tải lại ngày 29/11/2026, không có nến mới):** tải lại toàn bộ
  6 ticker qua yfinance — nến cuối không đổi (vàng/dầu 27/11/2026,
  BTC/ETH 28/11/2026). Ngày 29/11/2026 là Chủ Nhật (vàng/dầu đóng cửa);
  BTC chạy 24/7 nhưng cũng không có nến 29/11 trong dữ liệu Yahoo tải
  về. OOS 2026 vì vậy vẫn dừng ở 27–28/11/2026.

| Mã | Ticker | Nến | Từ → tới | Ghi chú |
|---|---|---:|---|---|
| XAUUSD | GC=F | 1.486 | 04/01/2021 → 27/11/2026 | Proxy futures vàng |
| XAGUSD | SI=F | 1.485 | 04/01/2021 → 27/11/2026 | Proxy futures bạc |
| USOIL | CL=F | 1.485 | 04/01/2021 → 27/11/2026 | Proxy futures WTI |
| UKOIL | BZ=F | 1.486 | 04/01/2021 → 27/11/2026 | Proxy futures Brent |
| BTCUSD | BTC-USD | 2.158 | 01/01/2021 → 28/11/2026 | **Đã là giá spot** |
| ETHUSD | ETH-USD | 2.158 | 01/01/2021 → 28/11/2026 | **Đã là giá spot** |

- **Không có nến lỗi** (High < Low, High < Close, giá ≤ 0, trùng ngày)
  trong cả 6 file — đã kiểm tra trực tiếp.
- **Điểm dữ liệu cần biết:** vàng có một đợt bong bóng rồi vỡ trong năm
  2026 theo dữ liệu GC=F: đỉnh Close **5.318,4 USD ngày 29/01/2026**
  (High trong phiên 5.586,2) → đáy Low **3.425,2 USD ngày 25/11/2026**,
  **−35,6% trong 209 nến**. Cửa sổ này được dùng làm stress test chính
  cho vàng (xem §9). Mua-và-giữ vàng cùng cửa sổ lỗ −34,71%.
- **Dữ liệu vẫn là proxy** (trừ BTC/ETH đã là spot). Dữ liệu spot MT5
  **chưa lấy được** — xem §14. Mọi kết luận v3 vẫn dựa trên proxy
  GC=F/CL=F/BZ=F như v2.

## 1. Kết luận ngắn

- **Không có phương pháp nào vượt mua-và-giữ về lợi nhuận tuyệt đối**
  trên bất kỳ thị trường nào (mua-giữ: vàng +90,73%, dầu +71,65%,
  BTC +104,79% toàn kỳ) — nhưng MaxDD của các phương pháp đơn tài sản
  chỉ −0,4% đến −8,2% so với −33,9% đến −76,6% của mua-giữ.
- **QM-03 là phương pháp duy nhất ĐẠT điều kiện khai tử trên cả 3 thị
  trường** (chuỗi thua tối đa 3/3/5 lệnh, kỳ vọng ròng/lệnh sau phí 2x
  +566/+336/+360 USD) và bền vững nhất theo Monte Carlo (P(lỗ) 4,6%
  vàng, 18,2% dầu, 4,2% BTC).
- **QM-04 chỉ sống được trên dầu — và rất yếu:** kỳ vọng ròng/lệnh ở
  phí 15 bp là −54,28 USD (vàng), **+10,72 USD (dầu)**,
  −7,34 USD (BTC) ở vốn 100.000 USD. Trên dầu, +10,72 USD/lệnh tương
  đương +0,28% trong 6 năm — giữ theo đúng luật khai tử, nhưng không có
  ý nghĩa thực tế.
- **QM-05 chỉ có cặp WTI/Brent còn đứng được — có điều kiện:** half-life
  9,5 ngày, beta ổn định 1,01–1,06, backtest +19,92% (Sharpe 0,92)
  @100k phí 1x. Nhưng ADF gộp ngoài mẫu 2023–2026 p = 0,153 > 0,10 và
  năm 2023 p = 0,282 — theo đúng chữ điều kiện khai tử thì cặp này ở
  ranh giới, phải theo dõi sát (xem §2).
- **Rổ 3 tài sản KHÔNG tốt hơn bản 1 tài sản — với QM-02 thì tệ hơn
  hẳn (sau khi sửa kill switch, số v3.1):** QM-02 rổ +8,60% (Sharpe
  0,18, MaxDD −21,59%, 23 lần kill switch) so với QM-02 vàng đơn tài sản
  +15,52% (Sharpe 0,61, MaxDD −8,24%); so với benchmark chia đều 1/3
  (+82,61%, Sharpe 0,68) thì rổ QM-02 **bị loại** theo điều kiện khai tử.
  Ngoại lệ duy nhất là **Risk Parity (QM-06 RP-only): +59,56%, Sharpe
  0,68** — tốt nhất trong các biến thể rổ, nhưng MaxDD −18,38% và paper
  30 ngày −9,26%.
- **Lớp ML của QM-06 vẫn bị loại ở cấp rổ (WF kém hơn bản không ML ở
  cả hai lớp 1), nhưng khoảng cách đã thu hẹp mạnh sau khi sửa kill
  switch:** lớp 1 = QM-01, có ML +40,35% (Sharpe 0,54) gần ngang không
  ML +41,19% (Sharpe 0,49); WF trung bình có ML 0,07 so với không ML
  0,16 và RP-only 0,24. Ở lớp 1 = QM-02, có ML vẫn kém xa (−6,34% so
  với +12,16%).
- **Swap là chi phí thật lớn nhất với chiến lược giữ dài:** cộng swap
  kịch bản trung bình, QM-02 vàng đơn tài sản đảo từ +15,52% thành
  **−5,95%**; QM-01 vàng từ +20,86% còn +10,61%; QM-06 vàng từ +29,06%
  còn +19,06%. Dầu được hưởng swap long dương nên ít bị ảnh hưởng hơn.
- **OOS 2026:** vàng vẫn âm toàn bộ như v2 (0 lệnh thắng trong 15 lệnh
  đơn tài sản); dầu và BTC khá hơn (QM-03 dầu OOS +4,37%, QM-06 dầu
  2/2 lệnh thắng) nhưng mẫu chỉ 2–7 lệnh/thị trường.
- **Paper-trading 30 ngày (28/10–27/11/2026):** vàng đứng ngoài hoàn
  toàn (0 lệnh); dầu/BTC lỗ nhẹ (−0,02% đến −1,50%); **rổ lỗ ít hơn hẳn
  sau khi sửa kill switch: QM-02 rổ −6,14% (chỉ 1 lệnh, bị chặn vào lại
  tới kỳ tái cân bằng sau), RP-only −9,26%, L1-QM-01-noML −4,37%** (xem
  §12).
- **Unit test 77/77 pass** (76 test v3 + 1 test mới chứng minh kill
  switch rổ chặn vào lại tới ngày quyết định tiếp theo).

## 2. Đối chiếu điều kiện khai tử của TCU (từng phương pháp × thị trường/cặp/rổ)

Bảng này là kết luận chính của v3. Mỗi dòng đối chiếu điều kiện khai tử
đã viết **trước** khi xem kết quả (research-v3 §6.3). Số liệu chi tiết
trong `reports/kill_conditions_v3.json`.

| Phương pháp | Thị trường / cặp / rổ | Điều kiện khai tử | Bằng chứng đo được | Kết luận |
|---|---|---|---|---|
| QM-01 | XAUUSD | WF Sharpe 2x < 0,3, hoặc MaxDD sâu hơn benchmark > 5 điểm % | WF Sharpe 2x: −1,61; +0,22; −0,30; +1,61; +2,23; −0,57 (chỉ 2/6 năm ≥ 0,3). MaxDD −4,99% vs benchmark −33,90% (nông hơn nhiều) | **Chưa rõ ràng** |
| QM-01 | USOIL | như trên | WF Sharpe 2x: +0,77; +0,55; −0,35; −0,86; −1,52; +0,20 (2/6 năm ≥ 0,3). MaxDD −4,66% vs −55,32% | **Chưa rõ ràng** |
| QM-01 | BTCUSD | như trên | WF Sharpe 2x: −0,10; −1,31; +0,70; +0,55; −0,26; −0,84 (2/6 năm ≥ 0,3). MaxDD −4,07% vs −76,63% | **Chưa rõ ràng** |
| QM-02 | Rổ 3 tài sản | WF Sharpe < danh mục chia đều 1/3 (sau phí 2x + swap), hoặc vượt chuẩn > 15/20 chuỗi ngẫu nhiên | WF Sharpe 2x trung bình **−0,00 < EW 0,35**; toàn kỳ 2x Sharpe 0,02 < EW 0,66; + swap-mid −14,42% (Sharpe −0,17). Chuỗi ngẫu nhiên 5/20 (không chạm ngưỡng) | **BỊ LOẠI** |
| QM-02 | Đơn tài sản (từng thị trường) | — (điều kiện khai tử chỉ có ý nghĩa ở cấp rổ) | XAU +15,52% S0,61; USOIL −3,87% S−0,60; BTC +12,53% S0,44 @100k 1x | Không đối chiếu; giữ để so sánh với bản rổ |
| QM-03 | XAUUSD | > 12 lệnh thua liên tiếp ngoài mẫu, hoặc kỳ vọng ròng/lệnh âm sau phí 2x | Chuỗi thua tối đa toàn kỳ 3, OOS 2026: 1; kỳ vọng ròng/lệnh 2x **+566,36 USD** | **ĐẠT** |
| QM-03 | USOIL | như trên | Chuỗi thua tối đa 3, OOS 2026: 1; kỳ vọng ròng/lệnh 2x **+336,47 USD** | **ĐẠT** |
| QM-03 | BTCUSD | như trên | Chuỗi thua tối đa 5, OOS 2026: 2; kỳ vọng ròng/lệnh 2x **+360,27 USD** | **ĐẠT** |
| QM-04 | XAUUSD | Kỳ vọng ròng âm ở phí 15 bp | Phí 5/10/15/20 bp: −27,79/−43,12/**−54,28**/−65,43 USD/lệnh @100k — âm ở **mọi** mức phí | **BỊ LOẠI** |
| QM-04 | USOIL | như trên | Phí 5/10/15/20 bp: +16,17/+13,45/**+10,72**/+8,00 USD/lệnh @100k; tổng +0,28% @15 bp. WF các năm trái dấu | **ĐẠT (rất yếu)** |
| QM-04 | BTCUSD | như trên | Phí 5/10/15/20 bp: −3,38/−5,36/**−7,34**/−9,33 USD/lệnh @100k — âm ở mọi mức phí | **BỊ LOẠI** |
| QM-05 | XAU-XAG | ADF p ngoài mẫu > 0,10, hoặc half-life > 60 ngày | ADF p: 0,152; 0,752; 0,462; 0,616 (gộp 0,668); half-life **317,5 ngày**; beta 0,482 | **BỊ LOẠI** |
| QM-05 | USOIL-UKOIL | như trên | ADF p: 0,282 (2023); 0,006; 0,085; 0,000 (gộp **0,153**); half-life **9,5 ngày**; beta 1,02 (ổn định 1,01–1,06); backtest +19,92% @100k 1x | **ĐẠT CÓ ĐIỀU KIỆN** |
| QM-05 | BTC-ETH | như trên | ADF p: 0,482; 0,883; 0,688; 0,088 (gộp 0,068); half-life **69,5 ngày**; beta 0,905; backtest −12,73% @100k 1x | **BỊ LOẠI** |
| QM-06 | Rổ 3 tài sản (lớp Risk Parity) | WF ngoài mẫu kém hơn bản không ML, hoặc ML chính xác cao bất thường trên random-walk | RP-only toàn kỳ +59,56% Sharpe 0,68, WF Sharpe TB 0,24; L1-QM-01-noML +41,19% Sharpe 0,49, WF TB 0,16; EW +82,61% Sharpe 0,68 | **Lớp RP: ĐẠT** |
| QM-06 | Rổ 3 tài sản (lớp ML) | như trên (lớp ML) | Có ML (lớp 1 = QM-01): +40,35% Sharpe 0,54, WF TB **0,07** — toàn kỳ gần ngang không ML (+41,19%, S0,49) nhưng WF vẫn kém (0,07 < 0,16); lớp 1 = QM-02: có ML −6,34% so với không ML +12,16%, WF −0,52 < −0,03 | **Lớp ML: BỊ LOẠI ở cấp rổ** |
| QM-06 | Đơn tài sản | — (khai tử ở cấp rổ) | XAU +29,06% S1,07 (8 lệnh); USOIL −0,45% S−0,05; BTC −1,37% S−0,46 @100k 1x | Chỉ vàng tốt; dầu/BTC âm |

**Lưu ý về QM-04 trên vàng:** ghi chú cũ trong `src/config.py`
(−49,82 USD/lệnh @100k, −0,79 USD/lệnh @10k ở phí 15 bp) đã được kiểm
chứng lại bằng lần chạy mới (`reports/qm04_fee_sensitivity.json`, phí
mỗi chiều + trượt giá 2 bp/chiều như bảng v2) và **không khớp**: số thật
là **−54,28 USD/lệnh @100k** và **−1,56 USD/lệnh @10k**. Tương tự dầu
(+10,72 chứ không phải +11,81) và BTC (−7,34 chứ không phải −6,55).
Ghi chú trong `config.py` đã sửa lại theo số đã kiểm chứng; kết luận
loại/đạt không đổi (vàng và BTC âm ở mọi mức phí 5–20 bp).

**Lưu ý về QM-05 WTI/Brent ("đạt có điều kiện"):** đây là cặp duy nhất
còn đứng được, nhưng có 2 điểm phải ghi rõ thay vì chỉ nói "đạt 3/4
năm": (1) ADF **gộp** ngoài mẫu 2023–2026 p = **0,153 > 0,10** — nếu đọc
điều kiện khai tử theo kiểu gộp thì cặp này cũng chạm ngưỡng loại;
(2) z-score vượt ngưỡng cắt lỗ |z| > 4 trong 2 phiên năm 2026 (tối đa
|z| = 4,14) và 1 phiên năm 2025 (tối đa 4,64), so với 0 phiên các năm
2022–2024 — chưa phải phá vỡ cấu trúc, nhưng spread đã bắt đầu chạm
ngưỡng cắt lỗ. Vì vậy: giữ trong hệ thống chạy chính **với điều kiện
kiểm tra lại ADF mỗi năm**; nếu năm tiếp theo ADF p > 0,10 nữa thì loại.

**Quyết định chốt ở v3 (research-v3 §9.4), cập nhật số v3.1:** (1) Lớp 1 của QM-06: chạy
cả hai biến thể — **QM-01 tốt hơn QM-02** (L1-QM-01-noML +41,19% vs
L1-QM-02-noML +12,16% toàn kỳ 1x); (2) tổng rủi ro QM-05 khi chạy nhiều
cặp: giới hạn tổng ≤ 1% vốn (lựa chọn của dự án, `PAIRS_TOTAL_RISK_PCT`);
(3) nhãn ML giữ "lợi suất 5 phiên tới > 0" của v2; (4) SL tính lot QM-02
giữ 2,5×ATR như v2; (5) chân Y/X: Y = mã đầu tiên trong tên cặp;
(6) mục tiêu vol QM-01 giữ 12%/năm chung cho cả 3 mã; (7) dữ liệu chính
của v3 **vẫn là proxy Yahoo** vì spot MT5 chưa lấy được (xem §14).

## 3. Backtest toàn kỳ từng phương pháp × từng thị trường (vốn 100.000 USD)

Phí 1x = 8 bp/chiều (QM-03: 10 bp), phí 2x = 16 bp/chiều (QM-03: 20 bp),
cộng trượt giá 2 bp mỗi chiều. Lệnh vào ở giá mở cửa phiên sau tín hiệu
(shift(1)), SL kiểm tra bằng giá Low trong phiên. Cửa sổ: vàng/dầu
04/01/2021 → 27/11/2026; BTC 01/01/2021 → 28/11/2026. Nguồn:
`reports/analysis_results.json` → `capital_sweep` (quét vốn 4 mức;
bảng dưới lấy mức 100.000 USD; `reports/backtest_results.json` là bản
chạy ở vốn 10.000 USD, 219 dòng).

### 3a. Phí 1x, vốn 100.000 USD

| Phương pháp | Thị trường | Lệnh | Return | Sharpe | MaxDD | Win rate | Kỳ vọng/lệnh (USD) |
|---|---|---:|---:|---:|---:|---:|---:|
| Mua-và-giữ | XAUUSD | 1 | +90,73% | 0,66 | −33,90% | — | — |
| QM-01 | XAUUSD | 15 | +20,86% | 0,83 | −4,99% | 26,7% | +1.391 |
| QM-02 | XAUUSD | 21 | +15,52% | 0,61 | −8,24% | 19,0% | +739 |
| QM-03 | XAUUSD | 18 | +11,13% | 0,52 | −3,87% | 44,4% | +618 |
| QM-04 | XAUUSD | 29 | −1,12% | −0,37 | −1,99% | 51,7% | −39 |
| QM-06 | XAUUSD | 8 | **+29,06%** | **1,07** | −4,37% | 50,0% | +3.633 |
| Mua-và-giữ | USOIL | 1 | +71,65% | 0,44 | −55,32% | — | — |
| QM-01 | USOIL | 14 | +1,14% | 0,10 | −4,66% | 21,4% | +81 |
| QM-02 | USOIL | 19 | −3,87% | −0,60 | −5,56% | 15,8% | −203 |
| QM-03 | USOIL | 13 | +4,58% | 0,36 | −2,47% | 38,5% | +353 |
| QM-04 | USOIL | 26 | +0,38% | 0,30 | −0,38% | 46,2% | +15 |
| QM-06 | USOIL | 11 | −0,45% | −0,05 | −2,73% | 27,3% | −41 |
| Mua-và-giữ | BTCUSD | 1 | +104,79% | 0,41 | −76,63% | — | — |
| QM-01 | BTCUSD | 23 | +5,36% | 0,25 | −4,07% | 26,1% | +233 |
| QM-02 | BTCUSD | 20 | +12,53% | 0,44 | −5,70% | 35,0% | +626 |
| QM-03 | BTCUSD | 23 | **+8,47%** | **0,63** | −2,20% | 43,5% | +368 |
| QM-04 | BTCUSD | 48 | −0,22% | −0,08 | −1,05% | 56,2% | −5 |
| QM-06 | BTCUSD | 9 | −1,37% | −0,46 | −1,51% | 11,1% | −152 |

### 3b. Phí 2x, vốn 100.000 USD (chỉ dòng thay đổi đáng kể)

| Phương pháp | Thị trường | Lệnh | Return | Sharpe | MaxDD |
|---|---|---:|---:|---:|---:|
| QM-01 | XAUUSD | 15 | +20,32% | 0,81 | −5,41% |
| QM-02 | XAUUSD | 21 | +14,88% | 0,58 | −8,68% |
| QM-03 | XAUUSD | 18 | +10,19% | 0,47 | −4,02% |
| QM-04 | XAUUSD | 29 | −1,64% | −0,52 | −2,41% |
| QM-06 | XAUUSD | 8 | +28,76% | 1,06 | −4,54% |
| QM-01 | USOIL | 14 | +1,02% | 0,09 | −4,77% |
| QM-02 | USOIL | 19 | −4,00% | −0,61 | −5,68% |
| QM-03 | USOIL | 13 | +4,37% | 0,35 | −2,51% |
| QM-04 | USOIL | 26 | +0,26% | 0,21 | −0,40% |
| QM-06 | USOIL | 11 | −0,54% | −0,06 | −2,81% |
| QM-01 | BTCUSD | 23 | +5,19% | 0,24 | −4,12% |
| QM-02 | BTCUSD | 20 | +12,41% | 0,44 | −5,70% |
| QM-03 | BTCUSD | 23 | +8,29% | 0,62 | −2,24% |
| QM-04 | BTCUSD | 48 | −0,37% | −0,13 | −1,11% |
| QM-06 | BTCUSD | 9 | −1,40% | −0,47 | −1,54% |

Nhận xét:
- **Vàng vẫn là thị trường duy nhất mọi phương pháp trend-following đều
  dương** (QM-01/02/03/06 đều +11% đến +29%). Trên dầu chỉ QM-01/QM-03/
  QM-04 dương (tối đa +4,58%); trên BTC chỉ QM-01/02/03 dương.
- **QM-06 đơn tài sản chỉ tốt trên vàng** (+29,06%, 8 lệnh). Trên dầu
  (−0,45%) và BTC (−1,37%) nó âm — bộ lọc ML trên 1 tài sản không mang
  lại lợi thế ngoài vàng. Ở vốn 10.000 USD, QM-06 BTC thậm chí **0 lệnh**
  (ML lọc hết + lot tối thiểu chặn hết).
- **QM-02 đơn tài sản trái ngược nhau theo thị trường:** vàng +15,52%
  nhưng dầu −3,87%; BTC +12,53% lại là phương pháp tốt thứ hai trên BTC.
  Không có "phương pháp tốt nhất chung" — mỗi thị trường một bảng xếp
  hạng khác nhau.
- **QM-04 có nhiều lệnh nhất** (29 vàng, 26 dầu, 48 BTC @100k) nhưng
  kỳ vọng/lệnh gần như bằng 0 hoặc âm — đúng bản chất mean-reversion
  tần suất cao, phí bào mòn.
- Phí 2x chỉ làm giảm return 0,1–0,9 điểm % ở mọi phương pháp × thị
  trường: giao dịch ít (8–48 lệnh/6 năm) nên không nhạy phí bp. **Phí
  qua đêm (swap) mới là chi phí quyết định** — xem §10.

### 3c. Quét vốn 10.000 USD (phí 1x) — để thấy giới hạn vốn

| Phương pháp | XAUUSD | USOIL | BTCUSD |
|---|---|---|---|
| QM-01 | 11 lệnh, +17,35%, S0,86 | 14 lệnh, +1,05%, S0,10 | 9 lệnh, +2,10%, S0,16 |
| QM-02 | 7 lệnh, +20,13%, S1,05 | 18 lệnh, −3,57%, S−0,60 | 7 lệnh, +10,23%, S0,46 |
| QM-03 | 10 lệnh, +2,28%, S0,19 | 13 lệnh, +4,24%, S0,36 | 9 lệnh, +5,69%, S0,55 |
| QM-04 | 2 lệnh, +0,02%, S0,03 | 21 lệnh, +0,29%, S0,28 | 2 lệnh, −0,28%, S−0,14 |
| QM-06 | 6 lệnh, +19,99%, S1,03 | 11 lệnh, −0,46%, S−0,06 | **0 lệnh, 0,00%** |

Ở vốn 10.000 USD, QM-04 vàng/BTC chỉ còn 2 lệnh (lot tối thiểu lọc bỏ
27–46 lệnh) và QM-06 BTC 0 lệnh — đây chính là lý do v2 kết luận sai về
QM-04 trên vàng khi chỉ nhìn vốn nhỏ. Mọi kiểm thử sâu của v3 dùng vốn
100.000 USD.

## 4. Rổ 3 tài sản: QM-02 basket và QM-06 Risk Parity

Nguồn: `reports/portfolio_results.json` (99 dòng: toàn kỳ + WF từng năm,
phí 1x/2x, vốn 100.000 USD).

### 4a. Toàn kỳ, vốn 100.000 USD

| Biến thể rổ | Phí | Lệnh | Return | Sharpe | MaxDD | Win rate | Kill switch |
|---|---:|---:|---:|---:|---:|---:|---:|
| **QM-02-basket** (rổ momentum 1/σ) | 1x | 73 | +8,60% | 0,18 | −21,59% | 56,2% | 23 |
| QM-02-basket | 2x | 101 | −3,28% | 0,02 | −22,07% | 56,4% | 21 |
| QM-02-basket + swap-mid | 1x+swap | 80 | −14,42% | −0,17 | −25,32% | 65,0% | 19 |
| **EW-1/3** (benchmark chia đều) | 1x | 174 | +82,61% | 0,68 | −21,62% | 53,4% | 50 |
| EW-1/3 | 2x | 180 | +78,85% | 0,66 | −23,13% | 51,7% | 53 |
| **QM-06-RP-only** (chỉ Risk Parity) | 1x | 156 | +59,56% | 0,68 | −18,38% | 59,6% | 23 |
| QM-06-RP-only | 2x | 158 | +37,02% | 0,49 | −18,93% | 59,5% | 25 |
| QM-06 L1-QM-01, không ML | 1x | 133 | **+41,19%** | 0,49 | −19,09% | 54,1% | 35 |
| QM-06 L1-QM-01, không ML | 2x | 126 | +26,97% | 0,37 | −19,65% | 51,6% | 35 |
| QM-06 L1-QM-01, có ML | 1x | 131 | +40,35% | 0,54 | −16,39% | 55,0% | 29 |
| QM-06 L1-QM-01, có ML | 2x | 130 | +21,42% | 0,35 | −17,38% | 51,5% | 30 |
| QM-06 L1-QM-02, không ML | 1x | 76 | +12,16% | 0,22 | −24,11% | 57,9% | 23 |
| QM-06 L1-QM-02, có ML | 1x | 127 | −6,34% | −0,07 | −21,15% | 49,6% | 20 |

> Số v3 cũ để đối chiếu: QM-02-basket 1x 129 lệnh, +11,26%, S0,19,
> MaxDD −33,95%, KS 44; EW-1/3 1x 378 lệnh, +99,46%, S0,62, KS 102;
> RP-only 1x 209 lệnh, +74,70%, S0,72, KS 31; L1-QM-01-noML 1x 214
> lệnh, +78,15%, S0,66, KS 56. Sau khi sửa, **số lệnh giảm ~40%, số lần
> kill switch giảm ~50%, MaxDD nông hơn rõ rệt ở mọi biến thể** (rổ
> đứng ngoài trong đợt giảm thay vì vào–bị đóng–vào lại), nhưng return
> cũng giảm theo vì ít thời gian trong thị trường hơn.

### 4b. Walk-forward rổ (Sharpe 1x theo từng năm)

| Biến thể | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Trung bình |
|---|---:|---:|---:|---:|---:|---:|---:|
| QM-02-basket | −1,25 | −0,09 | −0,23 | +2,18 | +0,80 | −1,14 | +0,05 |
| EW-1/3 | +1,59 | −0,53 | −0,46 | +0,97 | −0,02 | +0,73 | +0,38 |
| QM-06-RP-only | −0,50 | +0,04 | −0,50 | +1,86 | +0,54 | +0,02 | **+0,24** |
| QM-06 L1-QM-01, không ML | −0,14 | +0,60 | +0,71 | +1,57 | −0,16 | −1,61 | +0,16 |
| QM-06 L1-QM-01, có ML | 0,00 | −0,19 | −0,03 | +1,21 | +0,53 | −1,09 | +0,07 |
| QM-06 L1-QM-02, không ML | −1,18 | −0,10 | −0,17 | +1,97 | +0,95 | −1,67 | −0,03 |
| QM-06 L1-QM-02, có ML | 0,00 | −1,20 | −0,39 | +1,15 | −0,80 | −1,85 | −0,52 |

Ở phí 2x, WF Sharpe trung bình: QM-02-basket **−0,00** vs EW **0,35**
(2021: −1,29 vs +1,51; 2022: −0,17 vs −0,64; 2023: −0,16 vs −0,21;
2024: +2,11 vs +0,88; 2025: +0,73 vs −0,09; 2026: −1,23 vs +0,66) —
rổ QM-02 thắng EW 4/6 năm nhưng thua về trung bình → **bị loại**.

### 4c. Rổ có tốt hơn bản 1 tài sản không? — Không, trừ Risk Parity

- **QM-02 rổ tệ hơn QM-02 vàng đơn tài sản trên mọi chỉ số quan trọng:**
  return +8,60% so với +15,52%; Sharpe 0,18 so với 0,61; MaxDD
  −21,59% so với −8,24%; kill switch 23 lần so với 1 lần. Rổ giữ vị thế
  73 lệnh, giữ trung bình 65,3 ngày — và trong stress test bear BTC
  2021–2022, rổ lỗ **−16,81%** trong khi từng phương pháp đơn tài sản
  chỉ lỗ −0,1% đến −1,3% (xem §9). Đa dạng hoá ở đây làm tăng rủi ro
  chứ không giảm. (Số v3 cũ: +11,26%, MaxDD −33,95%, 44 lần kill
  switch, bear BTC −21,14% — bản sửa làm MaxDD nông hơn nhưng return
  cũng thấp hơn.)
- **Risk Parity là ngoại lệ:** RP-only +59,56% (Sharpe 0,68) và
  L1-QM-01-noML +41,19% (Sharpe 0,49) vượt mọi phương pháp đơn tài sản
  về return tuyệt đối — nhưng MaxDD −18,38% / −19,09% sâu gấp 4–7 lần
  các phương pháp đơn tài sản, và paper 30 ngày lỗ −9,26% / −4,37%.
  Đây là đánh đổi return/rủi ro, không phải "tốt hơn" tuyệt đối.
- **Lớp ML vẫn kém hơn không ML về WF ở cả hai lớp 1, và về toàn kỳ ở
  lớp 1 = QM-02** (−6,34% so với +12,16%); nhưng ở lớp 1 = QM-01,
  toàn kỳ 1x có ML (+40,35%, Sharpe 0,54) gần ngang không ML (+41,19%,
  Sharpe 0,49) — khoảng cách v3 (+78,15% vs +35,36%) đã thu hẹp mạnh
  vì bản không ML mất nhiều hơn sau khi sửa kill switch (ít thời gian
  trong thị trường hơn). Kết luận loại ML ở cấp rổ vẫn giữ, nhưng giờ
  dựa chủ yếu vào WF và lớp 1 = QM-02, không còn áp đảo như v3.
- **Test dữ liệu ngẫu nhiên QM-02:** vượt EW trên 5/20 chuỗi (ngưỡng
  khai tử > 15) — không có dấu hiệu code lỗi; rổ QM-02 yếu là yếu thật,
  không phải bug.
- **Vốn tối thiểu danh mục (lưới thô):** QM-02 rổ và QM-06 RP-only đều
  có lệnh từ vốn 10.000 USD (chỉ kiểm tra "có ≥ 1 lệnh toàn kỳ", chưa đo
  min/median/max chi tiết như đơn tài sản).

## 5. Ngưỡng vốn tối thiểu từng phương pháp × thị trường (năm 2026)

Công thức giải tích v2 (`src/analysis.py:required_equity`, đã tính đúng
hiệu ứng làm tròn lot hai lần) + kiểm chứng bằng backtest. "Min" = vốn
để vào được ít nhất 1 tín hiệu dễ nhất trong năm; "Median" = tín hiệu
điển hình. Nguồn: `reports/analysis_results.json` →
`min_capital_by_year`.

| Phương pháp | XAUUSD min / median | USOIL min / median | BTCUSD min / median |
|---|---:|---:|---:|
| QM-01 | **42.969 / 105.356** | 1.500 / 5.541 | 10.391 / 21.532 |
| QM-02 | 42.969 / 100.280 | 3.625 / 5.978 | 10.391 / 22.362 |
| QM-03 | 35.391 / 41.122 | 1.062 / 2.912 | 9.375 / 17.746 |
| QM-04 | 84.766 / 188.270 | 7.031 / 12.409 | 23.281 / 24.306 |
| QM-06 | 42.969 / 87.741 | 1.625 / 6.047 | 15.078 / 26.307 |

Đơn vị: USD. Kết luận:
- **Vàng vẫn đắt nhất:** tín hiệu điển hình 2026 cần ~88.000–105.000 USD
  (QM-01/02/06), QM-04 cần tới 188.270 USD (rủi ro chỉ 0,5%/lệnh, SL
  2×ATR). Vốn 100.000 USD chỉ vừa đủ cho vàng.
- **Dầu rẻ nhất:** tín hiệu điển hình chỉ 2.912–12.409 USD — vốn 10.000
  USD đủ cho mọi phương pháp trên dầu (đúng như bảng quét vốn §3c).
- **BTC ở giữa:** 17.746–26.307 USD cho tín hiệu điển hình; vốn 25.000
  USD đủ cho QM-01/02/03, QM-04/QM-06 cần ~25.000 USD.
- Số tín hiệu 2026: QM-01 vàng 118, dầu 161, BTC 109; QM-03 vàng chỉ
  14 tín hiệu (ít nhất), QM-04 vàng chỉ 6 tín hiệu.

## 6. Walk-forward theo từng năm và Out-of-sample 2026 (vốn 100.000 USD, phí 1x)

### 6a. Walk-forward — Sharpe từng năm (phí 1x)

| Phương pháp | Thị trường | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---:|---:|---:|---:|---:|---:|
| QM-01 | XAUUSD | −1,61 | +0,22 | −0,30 | +1,61 | +2,23 | −0,57 |
| QM-01 | USOIL | +0,77 | +0,55 | −0,35 | −0,86 | −1,52 | +0,20 |
| QM-01 | BTCUSD | −0,10 | −1,31 | +0,70 | +0,55 | −0,26 | −0,84 |
| QM-02 | XAUUSD | −0,76 | −1,30 | −0,38 | +1,61 | +2,23 | −0,62 |
| QM-02 | USOIL | −0,12 | +0,29 | −0,60 | −1,06 | −1,86 | +0,11 |
| QM-02 | BTCUSD | −0,04 | 0,00 | +1,45 | +1,01 | −0,88 | −1,63 |
| QM-03 | XAUUSD | −0,77 | +0,27 | +0,12 | +0,91 | +1,10 | −0,59 |
| QM-03 | USOIL | −0,25 | +0,22 | +0,31 | +0,59 | −0,69 | +1,07 |
| QM-03 | BTCUSD | −0,14 | −1,50 | +1,67 | +1,02 | −0,97 | +0,01 |
| QM-04 | XAUUSD | −1,92 | −1,15 | −0,39 | −0,59 | +1,74 | −1,43 |
| QM-04 | USOIL | +1,20 | −0,43 | −0,52 | +1,00 | −0,62 | −0,16 |
| QM-04 | BTCUSD | −1,69 | −1,03 | −0,34 | +0,51 | +0,32 | −0,23 |
| QM-06 | XAUUSD | 0,00 | +0,09 | +0,08 | +1,54 | +2,23 | −0,62 |
| QM-06 | USOIL | 0,00 | +0,55 | −0,35 | −0,86 | −1,50 | +0,30 |
| QM-06 | BTCUSD | 0,00 | 0,00 | 0,00 | −1,13 | −0,16 | −0,94 |

(Lưu ý: WF 2021 của QM-01/QM-02/QM-06 vàng giống hệt nhau ở 2024–2025
vì cùng là trend-following 1 tài sản — xem REPORT v2 §5. Trên dầu/BTC,
QM-01 và QM-06 cũng trùng WF ở nhiều năm vì ML ít khi lọc được lệnh.)

### 6b. Out-of-sample thật: năm 2026 (in-sample 2021–2025 để đối chiếu)

| Phương pháp | Thị trường | In-sample 2021–2025 | OOS 2026 |
|---|---|---|---|
| QM-01 | XAUUSD | 13 lệnh, +21,81%, S0,94 | **4 lệnh, −1,10%, S−0,55, win 0%** |
| QM-02 | XAUUSD | 15 lệnh, +13,69%, S0,68 | **4 lệnh, −1,22%, S−0,60, win 0%** |
| QM-03 | XAUUSD | 17 lệnh, +9,20%, S0,50 | **2 lệnh, −0,83%, S−0,57, win 0%** |
| QM-04 | XAUUSD | 28 lệnh, −1,01%, S−0,36 | 1 lệnh, −0,11%, S−1,37, win 0% |
| QM-06 | XAUUSD | 6 lệnh, +30,02%, S1,21 | **4 lệnh, −1,19%, S−0,60, win 0%** |
| QM-01 | USOIL | 12 lệnh, +0,55%, S0,07 | 2 lệnh, +0,59%, S0,20, win 50% |
| QM-02 | USOIL | 16 lệnh, −3,90%, S−0,66 | 3 lệnh, +0,05%, S0,12, win 33% |
| QM-03 | USOIL | 11 lệnh, +0,18%, S0,03 | **2 lệnh, +4,37%, S1,07, win 50%** |
| QM-04 | USOIL | 19 lệnh, +0,38%, S0,33 | 7 lệnh, −0,01%, S−0,06, win 43% |
| QM-06 | USOIL | 9 lệnh, −1,15%, S−0,25 | 2 lệnh, +0,70%, S0,30, win 100% |
| QM-01 | BTCUSD | 20 lệnh, +6,02%, S0,31 | 3 lệnh, −0,60%, S−0,81, win 0% |
| QM-02 | BTCUSD | 14 lệnh, +14,06%, S0,54 | 6 lệnh, −1,30%, S−1,61, win 17% |
| QM-03 | BTCUSD | 19 lệnh, +8,33%, S0,70 | 4 lệnh, +0,05%, S0,05, win 50% |
| QM-04 | BTCUSD | 42 lệnh, −0,18%, S−0,07 | 6 lệnh, −0,03%, S−0,12, win 67% |
| QM-06 | BTCUSD | 7 lệnh, −0,72%, S−0,33 | 2 lệnh, −0,64%, S−0,92, win 0% |

- **Vàng OOS 2026 vẫn âm toàn bộ** (0/15 lệnh thắng đơn tài sản) — năm
  2026 vàng trải qua bong bóng rồi vỡ (−35,6% từ đỉnh tháng 1), trend-
  following không bắt được chiều nào.
- **Dầu/BTC OOS 2026 khá hơn nhưng mẫu quá nhỏ** (2–7 lệnh): QM-03 dầu
  +4,37% là điểm sáng duy nhất có Sharpe > 1; QM-06 dầu 2/2 thắng
  (+0,70%) cũng chỉ là 2 lệnh.
- Rổ OOS 2026 (từ portfolio WF-2026, phí 1x, số mới sau khi sửa kill
  switch): QM-02-basket **−16,68%** (Sharpe −1,14, 19 lệnh), RP-only
  −0,73% (Sharpe 0,02, 30 lệnh), L1-QM-01-ML −12,44%, L1-QM-01-noML
  −18,61%, EW-1/3 **+10,65%** (Sharpe 0,73, 27 lệnh). **OOS rổ đảo
  chiều mạnh so với v3** (QM-02-basket từ +3,34% thành −16,68%; EW từ
  −13,82% thành +10,65%; RP-only từ −15,53% còn −0,73%) — vì bản sửa đổi
  hẳn mẫu vào/ra: rổ vào lại vàng ở mỗi kỳ tái cân bằng tháng rồi bị
  đóng trong đợt vàng rơi từ đỉnh tháng 1, trong khi bản cũ vào lại
  hàng ngày nên bắt được các nhịp hồi khác nhau. OOS 1 năm của rổ rất
  nhạy với thời điểm vào/ra — không dùng một năm OOS để kết luận về bản
  sửa; bằng chứng chính của bản sửa là MaxDD toàn kỳ nông hơn (§4a) và
  paper 30 ngày (§12).

## 7. Độ nhạy

### 7a. QM-04: độ nhạy phí 5/10/15/20 bp (toàn kỳ, kỳ vọng ròng/lệnh, USD)

Nguồn mới của v3: `reports/qm04_fee_sensitivity.json` (chạy ngày
29/11/2026). Phí tính mỗi chiều + trượt giá 2 bp/chiều (như bảng v2).

| Thị trường | Vốn | 5 bp | 10 bp | 15 bp | 20 bp |
|---|---|---:|---:|---:|---:|
| XAUUSD | 100.000 | −27,79 (30 lệnh) | −43,12 (29) | **−54,28 (29)** | −65,43 (29) |
| XAUUSD | 10.000 | +2,30 (2) | +0,37 (2) | **−1,56 (2)** | −3,48 (2) |
| USOIL | 100.000 | +16,17 (26) | +13,45 (26) | **+10,72 (26)** | +8,00 (26) |
| USOIL | 10.000 | +1,54 (21) | +1,28 (21) | **+1,01 (21)** | +0,74 (21) |
| BTCUSD | 100.000 | −3,38 (48) | −5,36 (48) | **−7,34 (48)** | −9,33 (48) |
| BTCUSD | 10.000 | −13,87 (2) | −14,41 (2) | **−14,95 (2)** | −15,49 (2) |

- Vàng và BTC âm ở **mọi** mức phí, kể cả 5 bp — không phải "nhạy phí"
  mà là không có lợi thế. Dầu dương ở mọi mức phí nhưng độ dốc rất nhỏ:
  tăng phí từ 5 lên 20 bp chỉ làm mất ~8 USD/lệnh; tổng return toàn kỳ
  @100k chỉ +0,42% (5 bp) → +0,21% (20 bp).
- Ở vốn 10.000 USD, vàng/BTC chỉ còn 2 lệnh (lot tối thiểu lọc bỏ gần
  hết) nên số TB/lệnh ở vốn nhỏ không có ý nghĩa thống kê.

### 7b. Trượt giá (toàn kỳ @100.000 USD, phí 1x)

Trượt giá theo bp (0/2/14/28 bp mỗi chiều; 14/28 bp ≈ 5/10 USD/oz ở
giá vàng ~3.600 USD). Với vàng có thêm biến thể USD/oz kiểu v2 (0/5/10
USD/oz mỗi chiều).

| Phương pháp | Thị trường | 0 bp | 2 bp (mặc định) | 14 bp | 28 bp |
|---|---|---:|---:|---:|---:|
| QM-01 | XAUUSD | +21,01% | +20,86% | +20,03% | +19,01% |
| QM-02 | XAUUSD | +15,67% | +15,52% | +14,98% | +10,02% |
| QM-03 | XAUUSD | +11,32% | +11,13% | +10,01% | +8,70% |
| QM-04 | XAUUSD | −0,99% | −1,12% | −1,90% | −2,80% |
| QM-06 | XAUUSD | +29,14% | +29,06% | +28,61% | +28,07% |
| QM-01 | USOIL | +1,17% | +1,14% | +0,96% | +0,73% |
| QM-02 | USOIL | −3,83% | −3,87% | −4,06% | −4,29% |
| QM-03 | USOIL | +4,62% | +4,58% | +4,34% | +4,10% |
| QM-04 | USOIL | +0,41% | +0,38% | +0,21% | +0,01% |
| QM-06 | USOIL | −0,43% | −0,45% | −0,60% | −0,76% |
| QM-01 | BTCUSD | +5,40% | +5,36% | +5,11% | +4,81% |
| QM-02 | BTCUSD | +12,56% | +12,53% | +12,35% | +12,14% |
| QM-03 | BTCUSD | +8,52% | +8,47% | +8,24% | +7,90% |
| QM-04 | BTCUSD | −0,18% | −0,22% | −0,45% | −0,71% |
| QM-06 | BTCUSD | −1,36% | −1,37% | −1,42% | −1,48% |

Vàng theo USD/oz: QM-02 vẫn là mong manh nhất — trượt 10 USD/oz đẩy
return từ +15,67% xuống **−5,05%** (v2 đã cảnh báo); QM-01 +21,01% →
+15,25%; QM-03 +11,32% → +6,93%; QM-06 +29,14% → +25,35% (bền nhất).
Trên dầu/BTC, trượt giá theo bp chỉ làm mất tối đa ~0,5 điểm % vì giá
trị USD mỗi bp nhỏ hơn nhiều so với vàng.

### 7c. Tham số chính (dữ liệu 2021–2025, vốn 100.000 USD, phí 1x)

Chỉ đo mức độ ổn định, không chọn tham số tốt nhất rồi báo cáo trên
cùng dữ liệu. Giá trị gốc TCU làm chuẩn (dòng "base").

| Phương pháp | Thị trường | Biến thể | Lệnh | Return | Sharpe |
|---|---|---|---:|---:|---:|
| QM-01 | XAUUSD | base | 13 | +21,81% | 0,94 |
| QM-01 | XAUUSD | ema_fast 15 / 25 | 12 / 12 | +23,41% / +21,37% | 1,02 / 0,94 |
| QM-01 | XAUUSD | ema_slow 80 / 120 | 11 / 10 | +24,54% / +22,67% | 1,08 / 1,00 |
| QM-01 | XAUUSD | target_vol 10% / 15% | 13 / 13 | +17,92% / +28,60% | 0,93 / 1,01 |
| QM-01 | XAUUSD | sl_mult 2,0 / 3,0 | 16 / 11 | +31,05% / +18,22% | 0,97 / 0,96 |
| QM-01 | USOIL | base | 12 | +0,55% | 0,07 |
| QM-01 | USOIL | ema_fast 15 / 25 | 11 / 12 | +1,12% / +0,86% | 0,16 / 0,10 |
| QM-01 | USOIL | sl_mult 2,0 / 3,0 | 13 / 11 | +0,66% / +0,71% | 0,07 / 0,10 |
| QM-01 | BTCUSD | base | 20 | +6,02% | 0,31 |
| QM-01 | BTCUSD | ema_slow 80 / 120 | 21 / 17 | +6,12% / +7,08% | 0,31 / 0,35 |
| QM-01 | BTCUSD | sl_mult 2,0 / 3,0 | 24 / 17 | +7,59% / +4,70% | 0,32 / 0,29 |
| QM-02 | XAUUSD | base / lookback 90 / 180 | 15 / 8 / 13 | +13,69% / +25,17% / +36,52% | 0,68 / 1,12 / 1,10 |
| QM-02 | USOIL | base / lookback 90 / 180 | 16 / 19 / 13 | −3,90% / −5,08% / −3,06% | −0,66 / −0,75 / −0,49 |
| QM-02 | BTCUSD | base / lookback 90 / 180 | 14 / 17 / 14 | +14,06% / +3,02% / +2,71% | 0,54 / 0,35 / 0,25 |
| QM-03 | XAUUSD | base | 17 | +9,20% | 0,50 |
| QM-03 | XAUUSD | dc_high 40 / 70 | 18 / 16 | +7,94% / +7,33% | 0,44 / 0,40 |
| QM-03 | XAUUSD | dc_low 15 / 25 | 20 / 15 | +5,75% / +12,02% | 0,39 / 0,59 |
| QM-03 | XAUUSD | sl_mult 1,5 / 2,5 | 20 / 15 | +14,10% / +8,32% | 0,56 / 0,57 |
| QM-03 | USOIL | base | 11 | +0,18% | 0,03 |
| QM-03 | USOIL | dc_high 40 / 70 | 14 / 11 | −0,35% / −1,62% | −0,04 / −0,24 |
| QM-03 | BTCUSD | base | 19 | +8,33% | 0,70 |
| QM-03 | BTCUSD | sl_mult 1,5 / 2,5 | 20 / 18 | +11,72% / +6,62% | 0,74 / 0,69 |
| QM-06 | XAUUSD | base / ml 0,50 / 0,60 | 6 / 6 / 4 | +30,02% / +29,87% / +29,04% | 1,21 / 1,20 / 1,24 |
| QM-06 | USOIL | base / ml 0,50 / 0,60 | 9 / 9 / 8 | −1,15% / −1,26% / −1,14% | −0,25 / −0,27 / −0,26 |
| QM-06 | BTCUSD | base / ml 0,50 / 0,60 | 7 / 13 / 2 | −0,72% / +0,11% / −0,27% | −0,33 / +0,03 / −0,47 |

Nhận xét: không có vách đá tham số trên vàng và BTC (mọi biến thể hẹp
đều cùng dấu với base); trên dầu, QM-02 và QM-03 đổi dấu khi đổi
lookback/dc_high — nhưng base của chúng vốn đã gần 0 nên đổi dấu không
có ý nghĩa. **Không chọn tham số theo bảng này.**

## 8. Monte Carlo (1.000 lần bootstrap, lệnh toàn kỳ @100.000 USD, phí 1x)

| Phương pháp | Thị trường | Lệnh | Return p5 / p50 / p95 | P(lỗ) | P(MaxDD < −10%) |
|---|---|---:|---:|---:|---:|
| QM-01 | XAUUSD | 15 | −7,8% / +19,9% / +72,7% | 34,0% | 0,5% |
| QM-02 | XAUUSD | 21 | −12,7% / +15,0% / +66,0% | 35,6% | **26,2%** |
| QM-03 | XAUUSD | 18 | **+0,2% / +10,6% / +23,3%** | **4,6%** | 0,0% |
| QM-04 | XAUUSD | 29 | −2,9% / −1,1% / +0,8% | 83,7% | 0,0% |
| QM-06 | XAUUSD | 8 | −3,5% / +28,6% / +89,1% | 27,2% | 0,0% |
| QM-01 | USOIL | 14 | −3,2% / +0,9% / +6,5% | 37,3% | 0,0% |
| QM-02 | USOIL | 19 | −5,7% / −3,9% / −2,1% | **99,7%** | 0,0% |
| QM-03 | USOIL | 13 | −1,7% / +4,1% / +13,2% | 18,2% | 0,0% |
| QM-04 | USOIL | 26 | −0,4% / +0,4% / +1,1% | 20,1% | 0,0% |
| QM-06 | USOIL | 11 | −2,5% / −0,6% / +1,7% | 66,0% | 0,0% |
| QM-01 | BTCUSD | 23 | −5,1% / +4,3% / +20,7% | 32,1% | 0,0% |
| QM-02 | BTCUSD | 20 | −3,7% / +11,8% / +41,3% | 35,8% | 0,0% |
| QM-03 | BTCUSD | 23 | **+0,3% / +8,3% / +18,5%** | **4,2%** | 0,0% |
| QM-04 | BTCUSD | 48 | −1,2% / −0,2% / +0,8% | 64,0% | 0,0% |
| QM-06 | BTCUSD | 9 | −2,1% / −1,4% / −0,5% | **98,9%** | 0,0% |

- **QM-03 bền vững nhất trên cả 3 thị trường:** p5 vẫn dương trên vàng
  (+0,2%) và BTC (+0,3%); P(lỗ) thấp nhất nhóm ở mọi thị trường.
- **QM-02 dầu và QM-06 BTC gần như chắc chắn lỗ** theo bootstrap
  (P(lỗ) 99,7% và 98,9% — cả phân vị p95 vẫn âm: −2,1% và −0,5%),
  phù hợp với kết quả backtest âm của chúng.
- QM-04 dầu có P(lỗ) thấp nhất trong các biến thể QM-04 (20,1%) nhưng
  khoảng return chỉ −0,4% đến +1,1% — "bền vững" quanh 0, không phải
  sinh lời.

## 9. Stress test: các đợt giảm mạnh đo từ dữ liệu

Cửa sổ đo trực tiếp từ dữ liệu đã tải (không dùng số tra cứu web chưa
xác minh nữa — research-v3 §6.4 đã đo lại và chốt các cửa sổ dưới đây).

| Cửa sổ | Đỉnh → Đáy | Mức giảm | Mua-giữ | Kết quả các phương pháp đơn tài sản |
|---|---|---:|---:|---|---|
| Vàng 29/01 → 25/11/2026 (209 nến) | Close 5.318,4 → Low 3.425,2 | −35,6% | −34,71% | QM-01 −0,77% (3 lệnh), QM-02 −1,03% (4), QM-03 −0,75% (2), QM-04 −0,11% (1), QM-06 −0,71% (3) |
| Vàng 09/10 → 25/11/2026 (34 nến) | Close 4.216,3 → Low 3.425,2 | −18,76% | −15,00% | **Tất cả 0 lệnh, 0,00%** (đã kiểm chứng: không lệnh nào chồng lên cửa sổ) |
| Dầu 08/06 → 26/09/2022 (76 nến) | Close 122,11 → Low 76,25 | −37,56% | −35,96% | QM-01 −0,87% (4), QM-02 −1,11% (5), QM-03 −0,30% (1), QM-04 −0,14% (1), QM-06 −0,87% (4) |
| Dầu 18/05 → 02/07/2026 (32 nến) | Close 108,66 → Low 67,04 | −38,30% | −35,20% | QM-01 −0,41% (3), QM-02 −0,50% (4), QM-03 0,00% (0), QM-04 −0,03% (2), QM-06 −0,27% (2) |
| BTC 08/11/2021 → 21/11/2022 (379 nến) | Close 67.566,83 → Low 15.599,05 | −76,91% | −75,08% | QM-01 −1,30% (8), QM-02 −0,91% (6), QM-03 −0,50% (3), QM-04 −0,12% (2), QM-06 0,00% (0). **Rổ: QM-02-basket −16,81% (14 lệnh), RP-only +1,34% (24), EW-1/3 −14,22% (36)** |
| BTC 06/10/2025 → 01/07/2026 (269 nến) | Close 124.752,53 → Low 57.747,77 | −53,71% | −51,42% | QM-01 −1,31% (5), QM-02 −1,69% (7), QM-03 −0,79% (3), QM-04 −0,22% (2), QM-06 −1,30% (4) |

- **Phương pháp đơn tài sản bảo vệ vốn rất tốt trong mọi đợt giảm:**
  lỗ tối đa −1,69% (QM-02 BTC 2025–2026) so với mua-giữ −15% đến −75%.
  Đây là điểm mạnh duy nhất nhất quán của hệ thống.
- **Ngoại lệ: rổ QM-02 trong bear BTC 2021–2022 lỗ −16,81%** (v3:
  −21,14%) — vì rổ tái cân bằng hàng tháng vào tài sản momentum còn
  dương nhưng giá vẫn rơi; sau khi sửa kill switch, rổ đứng ngoài tới
  kỳ tái cân bằng sau nên lỗ ít hơn và MaxDD nông hơn (−17,20% so với
  −23,90%). RP-only thì lãi nhẹ +1,34% cùng cửa sổ (nhờ phân bổ rủi ro
  và đứng ngoài một phần).
- QM-04 "sụt sâu khi thị trường sập"? Không: QM-04 lỗ tối đa −0,22%
  trong mọi cửa sổ stress (giữ ≤ 5 phiên, time stop hoạt động). Điều
  kiện khai tử thứ hai của QM-04 không chạm ở bất kỳ thị trường nào —
  QM-04 bị loại (vàng/BTC) hoàn toàn vì kỳ vọng ròng âm ở phí 15 bp.

## 10. Mô hình swap/spread: 3 kịch bản low/mid/high

Mô hình: `src/swap.py`, số liệu theo research-v3 §8.3 (tra cứu công khai
29/11/2026, nguồn thứ cấp ibfxw/fxtremes/Exness). **Mọi con số swap/
spread dưới đây đều là GIẢ ĐỊNH kịch bản, không phải phí thật của một
broker cụ thể** — swap thay đổi hàng ngày theo broker. Cách chạy:
backtest giữ nguyên phí 1x của TCU (8 bp, QM-03: 10 bp) và **cộng thêm**
swap mỗi đêm giữ vị thế (×3 vào thứ Tư cho vàng/BTC, thứ Sáu cho dầu —
ngày ×3 của dầu là GIẢ ĐỊNH chưa xác minh). Cột "phí suy ra từ spread"
chỉ là thông tin tham chiếu, **không** dùng trong các lần chạy swap.

| Mã | Kịch bản | Spread/chiều | Swap long (USD/lot/đêm) | Phí suy ra từ spread (bp/chiều, + trượt 2 bp) |
|---|---|---:|---:|---:|
| XAUUSD | low / mid / high | 0,10 / 0,25 / 0,66 USD/oz | −50 / −58 / −63 | 2,14 / 2,34 / 2,91 (giá cuối kỳ 3.639,6) |
| USOIL | low / mid / high | 0,02 / 0,03 / 0,06 USD/thùng | +3,04 / 0 / −7 | — |
| BTCUSD | low / mid / high | 5 / 15 / 37 USD | 0% / −20%/năm / −40%/năm trên notional (GIẢ ĐỊNH) | — |

Kết quả toàn kỳ @100.000 USD (return %, phí 1x + swap theo kịch bản;
cột "không swap" để đối chiếu):

| Phương pháp | Thị trường | Không swap | Swap-low | Swap-mid | Swap-high |
|---|---|---:|---:|---:|---:|
| QM-01 | XAUUSD | +20,86% | +11,72% | +10,61% | +9,98% |
| QM-02 | XAUUSD | +15,52% | **−5,71%** | **−5,95%** | **−6,42%** |
| QM-03 | XAUUSD | +11,13% | +5,68% | +4,96% | +4,64% |
| QM-04 | XAUUSD | −1,12% | −1,47% | −1,53% | −1,56% |
| QM-06 | XAUUSD | +29,06% | +20,15% | +19,06% | +18,38% |
| QM-01 | USOIL | +1,14% | +3,90% | +1,14% | −5,01% |
| QM-02 | USOIL | −3,87% | −2,75% | −3,87% | −6,44% |
| QM-03 | USOIL | +4,58% | +6,03% | +4,58% | +1,29% |
| QM-04 | USOIL | +0,38% | +0,51% | +0,38% | +0,07% |
| QM-06 | USOIL | −0,45% | +0,67% | −0,45% | −3,01% |
| QM-01 | BTCUSD | +5,36% | +5,36% | +0,76% | −3,86% |
| QM-02 | BTCUSD | +12,53% | +12,53% | +5,97% | +0,47% |
| QM-03 | BTCUSD | +8,47% | +8,47% | +5,98% | +3,46% |
| QM-04 | BTCUSD | −0,22% | −0,22% | −0,43% | −0,63% |
| QM-06 | BTCUSD | −1,37% | −1,37% | −2,06% | −2,74% |

Nhận xét:
- **Swap đảo dấu QM-02 vàng:** từ +15,52% thành −5,71% ngay ở kịch bản
  thấp — vì QM-02 vàng giữ vị thế trung bình ~66–95 ngày/lệnh, mỗi đêm
  long vàng bị trừ ~50–63 USD/lot. Đây là chi phí lớn nhất của chiến
  lược giữ theo tháng, đúng như research-v3 §7 cảnh báo. Kết luận "QM-02
  rổ bị loại" càng vững hơn khi cộng swap (rổ + swap-mid: −14,42%).
- **QM-01/QM-06 vàng mất ~9–10 điểm %** khi cộng swap (giữ dài ngày);
  QM-03 mất ~6 điểm % (giữ ~26–30 ngày/lệnh); QM-04 gần như không bị
  ảnh hưởng (giữ ≤ 5 phiên).
- **Dầu được hưởng swap long dương ở kịch bản thấp** (swap-low tốt hơn
  cả không swap: QM-01 +3,90% vs +1,14%, QM-03 +6,03% vs +4,58%) — vì
  nguồn tra cứu ghi swap long WTI +3,04 USD/lot/đêm. Ở kịch bản cao
  (swap long −7), dầu mất 6–9 điểm % so với kịch bản thấp. **Dấu của
  swap dầu đổi theo đường cong futures** — con số này phải đọc lại từ
  MT5 demo trước khi tin (xem §14).
- **BTC kịch bản thấp = không swap** (giả định swap 0% ở kịch bản thấp);
  kịch bản mid (−20%/năm trên notional) lấy đi ~5–7 điểm %; kịch bản
  cao (−40%/năm) lấy đi ~9–12 điểm %. Đơn vị "%/năm trên notional" là
  GIẢ ĐỊNH chưa xác minh (nguồn chỉ ghi "−20,00%", không nói % của cái
  gì) — cần đọc `symbol_info.swap_mode` trên MT5 demo.
- **Spread theo giờ (04:00–06:00 VN) chưa đo được:** không có dữ liệu
  tick/M1; kịch bản high (spread vàng 0,66 USD/oz = mức cao nhất 24h
  đo được) là đại diện duy nhất cho spread giãn. Backtest D1 khớp ở giá
  mở cửa nên ít chạm khung giờ này — ghi rõ hạn chế này.

## 11. QM-03 với vốn nhỏ (tài khoản cent/micro) — chỉ làm được một nửa

**Tiền đề chưa xác minh được:** 0,01 lot trên tài khoản cent = 0,01 oz
hay 1 oz? Không lấy được dữ liệu MT5 demo (§14) nên **không kiểm tra
được trực tiếp symbol XAUUSDc**. Kết quả dưới đây là **tính toán có
điều kiện theo trường hợp A** (0,01 lot cent = 0,01 oz, tức min_lot
hiệu dụng 0,0001 lot chuẩn), chạy với **giả định phí ghi rõ**: spread
tài khoản cent = spread standard × 1,5 (tức 15 bp/chiều — GIẢ ĐỊNH,
chưa có căn cứ đo).

- Vốn tối thiểu giải tích cho QM-03 vàng năm 2026, trường hợp A:
  **min 353,52 USD, median 411,22 USD** (chia đúng 100 lần so với
  35.391 / 41.122 USD bản standard — đã kiểm chứng bằng
  `required_equity` trong test).
- Backtest QM-03 vàng lot 0,01 oz, toàn kỳ: vốn 10.000 USD, phí 1x:
  **18 lệnh, +11,85%, Sharpe 0,51, MaxDD −4,12%** (so với bản standard
  10 lệnh, +2,28%, Sharpe 0,19 — vì lot nhỏ vào được đủ tín hiệu).
  Vốn **1.000 USD**, phí ×1,5 (15 bp): **18 lệnh, +10,44%, Sharpe 0,49,
  MaxDD −3,84%** — hiệu quả giữ được ở vốn 1.000 USD với giả định phí
  này.
- **Nếu trường hợp B đúng** (0,01 lot cent vẫn = 1 oz): ngưỡng vốn
  **không đổi** (35.391 / 41.122 USD); tài khoản cent chỉ đổi đơn vị
  hiển thị, lộ trình vốn nhỏ là **không khả thi** theo cách này.
- **Cảnh báo bắt buộc:** (a) tài khoản cent thường có spread rộng hơn
  (chưa có số đo); (b) vốn vài trăm USD + rủi ro 1%/lệnh thì một lệnh
  thua chỉ vài USD — chạy đúng luật nhưng ý nghĩa thực tế thấp;
  (c) không dùng đòn bẩy cao để "bù" vốn nhỏ; (d) chỉ dùng để kiểm thử
  phương pháp với vốn nhỏ, phạm vi dự án vẫn là paper-trading/demo.
- **Kết luận mục này: CHƯA XONG** — cần đọc trực tiếp symbol
  XAUUSDc trên MT5 demo (contract_size, volume_min/step, spread, swap)
  mới kết luận được trường hợp A hay B.

## 12. Paper-trading 30 ngày gần nhất (28/10 → 27/11/2026)

Vốn demo **100.000 USD**, phí 1x, tín hiệu warm-up từ toàn bộ lịch sử.
Nguồn: `reports/paper_summary.json` (17 mục) + `reports/paper_*.json`.

| Phương pháp | Thị trường | Lệnh | Return | Ghi chú |
|---|---|---:|---:|---|
| QM-01 | XAUUSD | 0 | 0,00% | EMA20 < EMA100 cả cửa sổ |
| QM-02 | XAUUSD | 0 | 0,00% | Momentum 126 phiên âm |
| QM-03 | XAUUSD | 0 | 0,00% | Không có phá vỡ Donchian |
| QM-06 | XAUUSD | 0 | 0,00% | Tín hiệu QM-01 tắt |
| QM-01 | USOIL | 3 | −0,72% | 3 lệnh, đều chạm SL hoặc tín hiệu thoát |
| QM-02 | USOIL | 0 | 0,00% | — |
| QM-03 | USOIL | 0 | 0,00% | — |
| QM-04 | USOIL | 1 | −0,02% | Vào 05/11 @ 88,05, ra 10/11 @ 86,43, −21,53 USD |
| QM-06 | USOIL | 2 | −0,33% | — |
| QM-01 | BTCUSD | 1 | −0,38% | — |
| QM-02 | BTCUSD | 6 | −1,50% | 5/6 lệnh chạm SL trong đợt BTC rơi 77.775 → 57.709 |
| QM-03 | BTCUSD | 0 | 0,00% | — |
| QM-06 | BTCUSD | 0 | 0,00% | — |
| QM-05 | USOIL-UKOIL | 0 | 0,00% | Không có tín hiệu \|z\| > 2 |
| **QM-02-basket** | **BASKET** | **1** | **−6,14%** | Chỉ dầu; vào 02/11, kill switch đóng 03/11, bị chặn vào lại tới kỳ tái cân bằng sau (ngoài cửa sổ) |
| **QM-06-RP-only** | **BASKET** | **3** | **−9,26%** | Vào cả 3 mã 02/11, kill switch đóng 17/11, không vào lại trong cửa sổ |
| **QM-06 L1-QM-01-noML** | **BASKET** | **2** | **−4,37%** | Vào dầu + BTC 02/11, kill switch đóng 03/11, không vào lại |

> Số v3 cũ để đối chiếu: QM-02-basket 5 lệnh, −19,50%; RP-only 9 lệnh,
> −12,78%; L1-QM-01-noML 8 lệnh, −14,51%.

- Vàng đứng ngoài là hành vi đúng (đang điều chỉnh −18,76% từ
  09/10) — không phải do thiếu vốn.
- **Rổ lỗ ít hơn hẳn sau khi sửa kill switch (v3.1) — đây là bằng
  chứng trực tiếp bản sửa hoạt động:** trong 30 ngày, dầu WTI rơi từ
  ~102 USD xuống ~80 USD. QM-02 rổ vào dầu ngày 02/11 @ 102,39, bị
  kill switch đóng ngày 03/11 @ 96,30 (−6.137,76 USD) — rồi **đứng
  ngoài tới hết cửa sổ** vì kỳ tái cân bằng tiếp theo (30/11) nằm ngoài
  30 ngày: chỉ 1 lệnh, −6,14% (v3: vào–bị đóng–vào lại 4 lần, −19,50%).
  RP-only vào cả 3 mã ngày 02/11, bị kill switch đóng ngày 17/11
  (−9.262 USD gộp 3 mã), không vào lại: 3 lệnh, −9,26% (v3: 9 lệnh,
  −12,78%). L1-QM-01-noML vào dầu + BTC ngày 02/11, đóng ngày 03/11:
  2 lệnh, −4,37% (v3: 8 lệnh, −14,51%). **Rổ vẫn lỗ trong đợt giảm
  (vào đúng đỉnh đợt rơi), nhưng không còn chảy máu do vào lại liên
  tục** — tổng lỗ rổ giảm từ −19,50%/−12,78%/−14,51% xuống
  −6,14%/−9,26%/−4,37%.

## 13. Kiểm chứng tay 1 giao dịch trên thị trường mới

Chạy: `.venv/bin/python -m scripts.verify_trade USOIL` và
`.venv/bin/python -m scripts.verify_trade BTCUSD` (script đã hỗ trợ
tham số thị trường từ trước; tính tay độc lập EMA/ATR/tín hiệu/lot/P&L
bằng vòng lặp, không dùng hàm của `src`).

**Dầu — lệnh QM-01 đầu tiên:** vào 06/01/2021 @ 49,82, ra 06/12/2021
@ 67,02 (tín hiệu thoát), 0,14 lot, P/L ròng +239,16 USD.
EMA20 tay 47,8400 = engine 47,8400; EMA100 47,6657 = 47,6657; ATR14
2,6721 = 2,6721; tín hiệu vào KHỚP; lot thô 0,1497 → làm tròn 0,14,
hệ số vol = 1,000 (vol 30 phiên chưa đủ dữ liệu đầu kỳ) → lot 0,14
KHỚP; P/L gộp 240,80 = engine; phí 1,64 = engine; P/L ròng +239,16
KHỚP. **TẤT CẢ KHỚP.**

**BTC — lệnh QM-01 đầu tiên:** vào 03/01/2021 @ 32.129,41, ra
04/01/2021 @ 29.553,43 (stop-loss = đúng giá vào − 2,5×ATR), 0,03 lot,
P/L ròng −79,13 USD. EMA20 tay 29.636,3538 = engine; EMA100
29.428,6695 = engine; ATR14 1.030,3906 = engine; tín hiệu vào KHỚP;
lot thô 0,0388 → 0,03 KHỚP; P/L gộp −77,28, phí 1,85, P/L ròng −79,13
KHỚP. **TẤT CẢ KHỚP.** (Lưu ý: lệnh BTC này thoát ngay phiên sau vì SL
2,5×ATR = 2.575,98 USD, giá Low phiên sau chạm đúng SL — hành vi đúng
luật, không phải lỗi.)

Vàng đã kiểm chứng ở v1 (24/05/2021 → 16/06/2021, tất cả khớp) và
không đổi trong v3.

## 14. Dữ liệu spot MT5 Demo — KHÔNG lấy được (rào cản ghi rõ)

Đây là mục lộ trình duy nhất của v3 **không làm được**. Đã thử theo
thứ tự sau, ngày 29/11/2026:

1. **Cài MT5 trên Linux (phương án A — script chính thức MetaQuotes):
   DỪNG.** Bước kiểm chứng lại trang cài đặt Linux chính thức của
   MetaQuotes đã bị hệ thống gắn cờ kiểm tra an toàn, nên tôi **không
   tải và không chạy bất kỳ script cài đặt nào** từ kết quả đó, theo
   đúng lưu ý an toàn trong nhiệm vụ. Không có lệnh/URL cài đặt nào từ
   nguồn bị gắn cờ được sử dụng.
2. **Rào cản môi trường độc lập (dù không có cờ an toàn thì vẫn khó):**
   RAM khả dụng chỉ ~0,9 GB (tổng 7,7 GB, đang dùng 7,0 GB), máy là VM
   không có màn hình (cần Xvfb + thao tác giao diện đồ hoạ để bấm qua
   trình cài đặt MT5), chưa có Wine. Cài MT5 dưới Wine trong điều kiện
   này có nguy cơ treo máy hoặc thất bại giữa chừng.
3. **Rào cản đăng ký demo:** form demo MetaQuotes yêu cầu họ tên +
   email; tôi **không có địa chỉ email nào để dùng** (tuyệt đối không
   dùng email/số điện thoại/tên thật của Nguyễn; việc tạo email alias
   mới là việc ngoài phạm vi và cần Nguyễn quyết). Nếu form bắt buộc
   email hợp lệ để nhận thông tin đăng nhập thì dừng ở đó theo ủy quyền.
4. **Nguồn spot miễn phí dự phòng (research-v3 §8.4.5) — đều thất bại:**
   - `XAUUSD=X` qua yfinance: **HTTP 404, "possibly delisted"** —
     không tải được.
   - FRED `GOLDAMGBD228NLBM` (giá fix LBMA): endpoint CSV trả về trang
     HTML (bị chặn) — không tải được bằng script.
   - Stooq `xauusd`: trả về trang kiểm tra JavaScript (yêu cầu xác minh
     trình duyệt) — không tải tự động được.
   - BTC-USD/ETH-USD qua yfinance: đã là spot, dùng được ngay (không
     cần MT5) — nhưng đó là 2 mã đã có, không thay thế được spot
     vàng/dầu.

**Hậu quả cụ thể:**
- `data/mt5_spot/` **không tồn tại**; không có file spot nào, không có
  bảng đối chiếu spot vs proxy; kết luận chính của v3 vẫn dựa trên
  proxy GC=F/CL=F/BZ=F.
- Contract size USOIL (100 vs 1.000 thùng/lot), UKOIL, BTCUSD, ETHUSD
  **vẫn chưa xác minh** — mọi tính lot trên dầu/BTC/ETH đều dựa trên
  giả định trong `config.MARKETS` (USOIL 100 theo ví dụ TCU; UKOIL 100
  và ETH 1 coin là GIẢ ĐỊNH). Nhầm 100 vs 1.000 làm cỡ lệnh sai gấp
  10 lần — đây là rủi ro lớn nhất còn lại về mặt tính toán.
- Swap/spread "thật" và spread theo giờ vẫn là kịch bản giả định (§10);
  tiền đề tài khoản cent (§11) vẫn chưa xác minh.
- **Cần gì để làm tiếp:** (a) một agent có quyền dùng trình duyệt live
  (hoặc Nguyễn tự làm) mở trang cài đặt Linux chính thức của MetaQuotes
  và chạy script cài đặt; (b) máy có đủ RAM trống (≥ 2 GB khả dụng) và
  Xvfb; (c) một địa chỉ email không phải của Nguyễn để nhận thông tin
  demo (Nguyễn tự tạo alias hoặc tự mở demo rồi đưa file CSV);
  (d) sau khi có terminal MT5, xuất CSV D1 6 symbol theo kế hoạch
  research-v3 §8.4.3 rồi chạy lại toàn bộ backtest trên spot.

## 15. Dashboard paper-trading hàng ngày

- File: `dashboard/dashboard.html` (một file duy nhất, CSS inline,
  không phụ thuộc mạng) + `dashboard/README.md`.
- Sinh lại bằng: `.venv/bin/python -m scripts.run_paper &&
  .venv/bin/python -m scripts.make_dashboard` (đã chạy lại ngày
  29/11/2026, 17 mục phương pháp × thị trường).
- Nội dung: tổng quan 30 ngày (trạng thái giữ/đứng ngoài, vốn, return,
  drawdown, lệnh gần nhất); tín hiệu hiện tại (EMA20/100, momentum 126
  phiên, Donchian 55/20, RSI(2)/SMA100, P(lãi) ML, z-score cặp
  WTI/Brent); nhật ký lệnh 30 ngày; cảnh báo (drawdown vượt −10%, OOS
  2026 âm, momentum crash). Mở bằng trình duyệt:
  `file://.../dashboard/dashboard.html`.
- Dashboard phản ánh đúng paper-trading §12, kể cả các lệnh rổ lỗ
  (−6,14% QM-02 rổ sau khi sửa kill switch; v3: −19,50%) — không giấu
  kết quả xấu.

## 16. Kiểm thử đã chạy

### Unit test: 77/77 pass (7 cảnh báo FutureWarning của statsmodels, đã có từ v2)

```
.venv/bin/python -m pytest tests/ -q   # 77 passed
```

- 40 test cũ giữ nguyên (indicator, lot, kill switch, không look-ahead,
  Monte Carlo, trượt giá, tham số, pairs/ML).
- 3 test trong `tests/test_eliminated.py` **viết lại theo ngữ nghĩa v3**
  (không phải "sửa test cho pass"): registry giờ chứa QM-04 đã khôi phục;
  `get_strategy("QM-04", market)` chặn theo thị trường (chỉ USOIL được
  phép; vàng/BTC từ chối kèm lý do); `get_strategy("QM-05")` chuyển
  hướng sang `src.pairs` kèm trạng thái từng cặp.
- 29 test mới:
  - `tests/test_multi_market.py` (8): đủ 6 file dữ liệu sạch; cửa sổ dữ
    liệu v3; BTC dùng 365 ngày; contract size chưa xác minh được ghi rõ;
    thứ tự ngưỡng vốn 2026 (dầu < BTC < vàng); vốn cent chia đúng 100
    lần + số giải tích 353,52/411,22 USD; bảng phí QM-04 khớp điều kiện
    khai tử; backtest chạy được trên cả 3 thị trường.
  - `tests/test_portfolio.py` (7): trọng số rổ QM-02 tổng = 1 hoặc 0,
    vàng được chia nhiều hơn BTC khi cùng momentum dương; benchmark
    chia đều 1/3; Ledoit-Wolf cho ma trận hiệp phương sai hợp lệ;
    Risk Parity đóng góp rủi ro đúng 1/3 mỗi tài sản (sai lệch < 1 điểm
    %); trường hợp không tương quan cho ra equal weight; **mới ở v3.1:
    kill switch rổ chặn vào lại tới ngày quyết định tiếp theo** (kịch
    bản giả lập dầu rơi 10%: kill switch đếm đúng 1 lần, đóng đúng 2 vị
    thế ngày 13/02, không lệnh mở mới nào 14/02–28/02 kể cả ngày trọng
    số đổi do lớp 1, mở lại đúng ngày 01/03 — test này FAIL với code
    cũ, đã kiểm chứng bằng cách tạm khôi phục logic cũ).
  - `tests/test_swap.py` (7): swap vàng mid −58 USD/lot/đêm, ×3 thứ Tư;
    swap dầu long dương +3,04 (×3 thứ Sáu); swap theo lot; swap BTC theo
    % notional (giả định); công thức phí suy ra từ spread.
  - `tests/test_pairs_v3.py` (5): beta/half-life 3 cặp khớp báo cáo;
    ADF ngoài mẫu WTI/Brent đạt 3/4 năm; backtest cặp @100k (WTI/Brent
    dương, 2 cặp còn lại âm); z-score không look-ahead (với beta cố
    định); engine cặp chạy được trên dữ liệu tổng hợp.
- Kiểm chứng tay: QM-01 dầu (06/01/2021) và BTC (03/01/2021) — tất cả
  khớp (§13).

## 17. Hạn chế còn lại và bảng tổng kết giới hạn (research-v3 §7)

### 17a. Hạn chế quan trọng (đọc trước khi dùng)

1. **Dữ liệu vẫn là proxy futures (GC=F/CL=F/BZ=F), không phải giá spot
   MT5** — spot chưa lấy được (§14). Rollover tạo lợi suất giả tại ngày
   đáo hạn; basis làm lệch giá vào/ra và SL.
2. **Swap/spread là kịch bản giả định, không phải phí thật** — swap thay
   đổi hàng ngày theo broker; đơn vị swap BTC ("% /năm trên notional")
   và ngày swap ×3 của dầu là giả định chưa xác minh.
3. **Contract size dầu/BTC/ETH chưa xác minh bằng MT5** — nhầm 100 vs
   1.000 thùng/lot làm cỡ lệnh sai gấp 10 lần.
4. **Mẫu lệnh vẫn nhỏ** (8–48 lệnh/phương pháp/thị trường/6 năm; rổ
   73–180 lệnh nhưng là lệnh tái cân bằng, không độc lập). Mọi chỉ số
   Sharpe/WF/Monte Carlo chỉ mang tính tham khảo; OOS 2026 chỉ có
   2–7 lệnh/phương pháp/thị trường.
5. **OOS 2026 vàng âm toàn bộ; rổ OOS 2026 đảo chiều mạnh sau khi sửa
   kill switch** (QM-02-basket −16,68%, EW +10,65% — xem §6b). Không
   phương pháp nào đủ bằng chứng để giao dịch tiền thật, kể cả ở dạng
   demo nâng cao.
6. **Engine rổ vào lại sau kill switch — ĐÃ SỬA ở v3.1** (§12): kill
   switch giờ cấm vào lại tới ngày quyết định (tái cân bằng) tiếp theo
   (`ks_blocked` trong `src/portfolio.py`, test mới chứng minh). Paper
   30 ngày rổ giảm từ −19,50%/−12,78%/−14,51% xuống
   −6,14%/−9,26%/−4,37%; MaxDD toàn kỳ rổ nông hơn rõ rệt (QM-02-basket
   −33,95% → −21,59%). Nhưng OOS 2026 của QM-02-basket xấu đi
   (+3,34% → −16,68%) — OOS 1 năm rất nhạy với mẫu vào/ra, xem §6b.
7. **QM-06 rổ tốt nhất (RP-only) vẫn có MaxDD −18,38%** và paper
   −9,26%/30 ngày — return cao đi kèm drawdown sâu.
8. **Tương quan giữa các phương pháp vẫn cao:** QM-01/QM-06 tương quan
   0,96 trên vàng, 0,74 trên dầu, 0,32 trên BTC; QM-01/QM-03 tương quan
   0,73/0,63/0,48. Chỉ QM-04 tương quan thấp (0,09–0,33) — nhưng QM-04
   gần như đã bị loại hết. Đa dạng hoá giữa các phương pháp gần như
   không có trên vàng.

### 17b. Bảng tổng kết: giới hạn nào đã giảm được bao nhiêu (research-v3 §7)

| # | Giới hạn (v2) | Trạng thái sau v3 | Đã giảm được bao nhiêu | Còn lại và cần gì |
|---|---|---|---|---|
| 1 | Dữ liệu GC=F là proxy, không phải spot; có nhảy rollover | **CHƯA khắc phục** | 0 — không lấy được spot MT5 (§14); chỉ xác minh thêm: BTC/ETH đã là spot, không có nến lỗi, tải lại không có nến mới | Cần agent có trình duyệt live hoặc Nguyễn tự xuất CSV MT5; sau đó chạy lại toàn bộ trên spot và đối chiếu |
| 2 | Swap chưa mô hình hoá | **Khắc phục được phần lớn** | Engine đã tính swap mỗi đêm (×3 thứ Tư/T6) + 3 kịch bản low/mid/high cho cả 3 thị trường; đo được tác động: QM-02 vàng đảo dấu (+15,52% → −5,95% ở mid), QM-01 vàng −10 điểm %, dầu ít ảnh hưởng nhờ swap long dương | Swap/spread vẫn là giả định kịch bản (nguồn thứ cấp, thay đổi hàng ngày); spread theo giờ chưa đo được (cần dữ liệu tick/M1 MT5) |
| 3 | QM-02/QM-06 bản 1 tài sản không tương đương bản gốc | **Khắc phục hoàn toàn** | Rổ 3 tài sản đã chạy đầy đủ + benchmark gốc (EW 1/3, RP-only, ablation ML cả hai lớp 1); kết luận v2 về QM-02/QM-06 được viết lại từ số rổ (cập nhật v3.1: QM-02 rổ +8,60% S0,18 **BỊ LOẠI** — thua EW-1/3 +82,61% S0,68, WF 2x TB −0,00 < EW 0,35; RP-only +59,56% S0,68; L1-QM-01-noML +41,19% S0,49, L1-QM-01-ML +40,35% S0,54 → lớp ML vẫn bị loại ở cấp rổ vì WF kém hơn, nhưng khoảng cách toàn kỳ đã thu hẹp mạnh) | Kết luận mới: QM-02 rổ bị loại; lớp ML bị loại ở cấp rổ — không còn "chưa rõ" như v2 |
| 4 | Mẫu lệnh quá nhỏ (5–21 lệnh) | **Khắc phục một phần** | Mở rộng ngang: 15 bảng phương pháp × thị trường (8–48 lệnh mỗi bảng) + rổ (73–180 lệnh tái cân bằng sau khi sửa kill switch) + 3 cặp QM-05; MC cho cả 15 bảng | Mẫu OOS vẫn nhỏ (2–7 lệnh); lệnh rổ không độc lập hoàn toàn (tương quan thị trường); khung H4 chưa làm (có thể tăng số lệnh nhưng tăng phí/nhiễu) |
| 5 | OOS 2026 âm toàn bộ | **Không "sửa" — đo đầy đủ hơn, báo cáo trung thực** | OOS mở rộng lên 3 thị trường + rổ: vàng vẫn âm toàn bộ, dầu/BTC có điểm sáng (QM-03 dầu +4,37%) nhưng mẫu nhỏ; rổ OOS đảo chiều mạnh sau khi sửa kill switch v3.1 (QM-02-basket −16,68%, RP-only −0,73%, EW +10,65% — xem §6b) | OOS vẫn chỉ 1 năm (tới 27–28/11/2026); cần thêm dữ liệu 2027 để có OOS 2 năm; tuyệt đối không chỉnh tham số cho OOS đẹp lên |
| 6 | QM-06 chỉ 8 lệnh | **Khắc phục một phần** | Bản rổ cho ML nhiều tín hiệu hơn (126–133 lệnh tái cân bằng sau khi sửa kill switch, WF 6 năm); ablation test riêng từng biến thể; kết luận ML bị loại ở cấp rổ dựa trên WF (có ML +40,35% S0,54, WF TB 0,07 vs không ML +41,19% S0,49, WF TB 0,16 — khoảng cách toàn kỳ đã thu hẹp mạnh so với v3) | ML đơn tài sản trên vàng vẫn chỉ 8 lệnh; accuracy ML trên dữ liệu thật vẫn chỉ nhỉnh hơn ngẫu nhiên |
| 7 | Các phương pháp trùng lệnh, đa dạng hoá gần như không có | **Khắc phục một phần** | Đã đo ma trận tương quan lợi suất ngày theo từng thị trường (QM-01/QM-06: 0,96 vàng → 0,32 BTC); rổ tạo đa dạng hoá thật về tài sản nhưng QM-02 rổ lại tương quan cao với EW trong khủng hoảng | QM-01 và QM-06 (lớp 1 = QM-01) vẫn tương quan cao theo thiết kế; tương quan khủng hoảng có thể vọt 0,8–0,9 đúng lúc cần đa dạng hoá nhất |

**Bổ sung v3.1 — lỗi engine rổ vào lại sau kill switch: ĐÃ SỬA.** Lỗi này
không nằm trong 7 giới hạn gốc của v2 (phát hiện trong lúc chạy
paper-trading v3, REPORT §12): kill switch chỉ cấm vào lại 1 phiên rồi
cho vào lại ngay, làm rổ lỗ −19,50% trong paper 30 ngày. Cách sửa: cờ
`ks_blocked` trong `src/portfolio.py` — sau khi kill switch đóng vị thế,
chặn toàn bộ khối giao dịch tới ngày quyết định (tái cân bằng) tiếp
theo, kể cả khi trọng số hiệu dụng đổi do lớp 1/ML; test mới
`test_kill_switch_blocks_reentry_until_next_decision_day` chứng minh
(kịch bản giả lập, FAIL với code cũ). Kết quả sau sửa: số lệnh rổ giảm
~40%, số lần kill switch giảm ~50%, MaxDD toàn kỳ nông hơn rõ rệt
(QM-02-basket −33,95% → −21,59%), paper 30 ngày −19,50%/−12,78%/−14,51%
xuống −6,14%/−9,26%/−4,37%; nhưng OOS 2026 của QM-02-basket xấu đi
(+3,34% → −16,68%) — OOS 1 năm rất nhạy với mẫu vào/ra, xem §6b.

## 18. Cách chạy lại và cấu trúc dự án

```bash
cd ~/workspace/ai-trading-bot
.venv/bin/python -m pytest tests/ -q                      # unit test (77 test)
.venv/bin/python -m scripts.download_data                 # tải 6 mã -> data/ (đã đủ, không có nến mới 29/11)
.venv/bin/python -m scripts.run_backtest                  # backtest đơn tài sản (219 dòng, vốn 10.000 USD)
.venv/bin/python -m scripts.run_analysis                  # phân tích toàn diện A-L (quét vốn, ngưỡng vốn, WF, OOS, độ nhạy, MC, stress, swap, cent)
.venv/bin/python -m scripts.run_pairs                    # QM-05 cả 3 cặp
.venv/bin/python -m scripts.run_portfolio                 # rổ QM-02/QM-06 + benchmark (99 dòng)
.venv/bin/python -m scripts.run_qm04_fee_sensitivity      # NEW v3: QM-04 phí 5/10/15/20 bp
.venv/bin/python -m scripts.check_kill_conditions         # NEW v3: đối chiếu khai tử từ các JSON đã chạy
.venv/bin/python -m scripts.run_paper                     # paper-trading 30 ngày (17 mục)
.venv/bin/python -m scripts.make_dashboard                # dashboard tĩnh -> dashboard/dashboard.html
.venv/bin/python -m scripts.verify_trade USOIL            # kiểm chứng tay 1 lệnh dầu (KHỚP)
.venv/bin/python -m scripts.verify_trade BTCUSD           # kiểm chứng tay 1 lệnh BTC (KHỚP)
```

Kết quả lưu vào `reports/` (+ `dashboard/dashboard.html`):

| File | Nội dung |
|---|---|
| `backtest_results.json` | 219 dòng: toàn kỳ + WF, phí 1x/2x, vốn 10.000 USD (5 phương pháp đơn tài sản × 3 thị trường) |
| `analysis_results.json` | quét vốn 4 mức, ngưỡng vốn tối thiểu từng năm, WF @100k, OOS 2026, độ nhạy tham số/trượt giá, Monte Carlo, stress test, swap 3 kịch bản, QM-03 cent, vốn tối thiểu danh mục, tương quan phương pháp |
| `pairs_results.json` | QM-05: beta/ADF/half-life + backtest cả 3 cặp, vốn 10.000/100.000 USD |
| `portfolio_results.json` | 99 dòng: rổ QM-02, EW-1/3, 5 biến thể QM-06 RP/ML + random-walk 20 chuỗi |
| `qm04_fee_sensitivity.json` | NEW v3: QM-04 phí 5/10/15/20 bp × 3 thị trường × vốn 10.000/100.000 USD |
| `kill_conditions_v3.json` | NEW v3: đối chiếu khai tử từng phương pháp × thị trường/cặp/rổ |
| `paper_*.json`, `paper_summary.json` | nhật ký paper-trading 30 ngày (17 mục) |

Cấu trúc dự án (chỉ liệt kê phần mới/đổi so với v2):

```
ai-trading-bot/
├── README.md                 # hướng dẫn sử dụng (bản v3)
├── REPORT.md                 # báo cáo này (v3)
├── docs/research-v3.md       # nghiên cứu v3 (đã cập nhật cột trạng thái §7)
├── data/                     # XAUUSD, XAGUSD, USOIL, UKOIL, BTCUSD, ETHUSD (.csv)
├── data/mt5_spot/            # CHƯA CÓ — spot MT5 chưa lấy được (xem §14)
├── src/
│   ├── config.py             # tham số + METHOD_MARKET_STATUS (trạng thái giữ/loại theo thị trường/cặp)
│   ├── pairs.py              # NEW v3: QM-05 cả 3 cặp
│   ├── portfolio.py          # NEW v3: rổ QM-02, Risk Parity Ledoit-Wolf, benchmark EW
│   ├── swap.py               # NEW v3: swap/spread 3 kịch bản
│   ├── strategies.py         # QM-01..QM-04, QM-06 + get_strategy() chặn theo thị trường
│   └── eliminated/           # code QM-04/QM-05 bản v2 (giữ để đối chiếu)
├── scripts/
│   ├── run_pairs.py          # NEW v3
│   ├── run_portfolio.py      # NEW v3
│   ├── run_qm04_fee_sensitivity.py  # NEW v3
│   ├── check_kill_conditions.py     # NEW v3
│   ├── make_dashboard.py     # NEW v3
│   └── verify_trade.py       # đã hỗ trợ tham số thị trường (USOIL/BTCUSD)
├── dashboard/
│   ├── dashboard.html        # NEW v3: trang theo dõi paper-trading
│   └── README.md
├── tests/                    # 77 unit test (test_eliminated viết lại + 4 file mới)
└── reports/                  # xem bảng trên
```
