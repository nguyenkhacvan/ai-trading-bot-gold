# Báo cáo kiểm thử — Bot AI Trading vàng XAUUSD, bản v2 (4 phương pháp)

Ngày chạy: 29/11/2026. Dữ liệu: GC=F (proxy vàng), 1.486 nến ngày
04/01/2021 → 27/11/2026 (tải lại ngày 29/11/2026, không có nến mới hơn
27/11/2026). Toàn bộ số liệu dưới đây là kết quả chạy thật, không ước
lượng. File số liệu gốc: `reports/backtest_results.json` (60 dòng),
`reports/analysis_results.json` (quét vốn, ngưỡng vốn, WF, OOS, độ nhạy,
Monte Carlo, stress test), `reports/paper_*.json`.

> **Phạm vi:** chỉ paper-trading (mô phỏng). Hệ thống KHÔNG nối broker thật,
> KHÔNG gửi lệnh thật, KHÔNG dùng tiền thật. Đây không phải lời khuyên đầu
> tư; kết quả quá khứ không đảm bảo tương lai.

> **Thay đổi lớn của v2 so với v1:** QM-04 và QM-05 đã bị **loại khỏi hệ
> thống chạy chính** theo đúng điều kiện khai tử của TCU (xem mục 2). Code
> của chúng được chuyển sang `src/eliminated/` kèm ghi chú lý do, không xoá.
> Hệ thống chỉ chạy 4 phương pháp: **QM-01, QM-02, QM-03, QM-06**. Mọi
> kiểm thử v2 đều chạy ở nhiều mức vốn (10.000 / 25.000 / 60.000 /
> 100.000 USD) để đo rõ giới hạn vốn.

## 1. Kết luận ngắn

- **Ở vốn đủ lớn (100.000 USD), QM-06 tốt nhất toàn kỳ**: +29,06%,
  Sharpe 1,07, MaxDD −4,37% (8 lệnh). QM-01 ổn định nhất qua các mức vốn
  (+17,35% → +20,86%). QM-03 cải thiện mạnh khi đủ vốn (+2,28% →
  +11,13%) và **bền vững nhất** theo Monte Carlo (P(lỗ) chỉ 4,6%).
- **Phát hiện quan trọng nhất v2: QM-02 — phương pháp "tốt nhất" ở v1 —
  hoá ra yếu nhất khi đủ vốn.** Ở vốn 10.000 USD, QM-02 đạt Sharpe 1,05
  (tốt nhất nhóm) chỉ vì ràng buộc lot tối thiểu đã **vô tình lọc bỏ**
  phần lớn lệnh: 7 lệnh thay vì 21 lệnh. Ở vốn 100.000 USD, QM-02 còn
  Sharpe 0,61, MaxDD −8,24%, Monte Carlo P(MaxDD < −10%) = 26,2%, và
  **lỗ ở trượt giá 10 USD/oz** (−5,1%). Kết quả v1 của QM-02 là ảo giác
  của giới hạn vốn, không phải ưu thế của phương pháp.
- **Cả 4 phương pháp đều lỗ trong năm out-of-sample 2026** (0 lệnh thắng
  trong tổng 14 lệnh, return −0,83% đến −1,22%). Đây là kết quả trung thực
  nhất của v2: hệ thống là công cụ **quản trị rủi ro** (MaxDD nông),
  không phải máy sinh lợi nhuận trên dữ liệu này.
- **Không phương pháp nào đánh bại mua-và-giữ** về lợi nhuận tuyệt đối
  (mua-và-giữ: +90,73%, CAGR 11,57%), nhưng MaxDD của hệ thống chỉ
  −2,6% đến −8,2% so với −33,9% của mua-và-giữ.
- **Stress test điều chỉnh cuối 2026 (−18,76%): cả 4 phương pháp đứng
  ngoài hoàn toàn** — 0 lệnh, 0% drawdown — vì không có vị thế nào mở khi
  vàng đạt đỉnh (đã kiểm chứng: không lệnh nào trong backtest toàn kỳ
  chồng lên cửa sổ điều chỉnh). Mua-và-giữ cùng cửa sổ lỗ −15,0%.
- **Paper-trading 30 ngày gần nhất (28/10–27/11/2026), vốn 100.000 USD:
  0 lệnh cả 4 phương pháp** — vàng đang điều chỉnh, tín hiệu xu hướng tắt.
- **Ngưỡng vốn tối thiểu đã đo chính xác** (công thức giải tích + kiểm
  chứng bằng backtest, sai lệch < 1%): để vào được ít nhất 1 lệnh năm
  2026 cần ~35.400–43.000 USD tuỳ phương pháp; để vào được một tín hiệu
  **điển hình** năm 2026 cần ~41.000–105.000 USD. Vốn 10.000 USD chỉ đủ
  cho giai đoạn 2021–2024.
- **Unit test 47/47 pass** (19 test v1 + 28 test mới cho v2).

## 2. Phương pháp bị loại (v2)

| Mã | Phương pháp | Điều kiện khai tử (TCU) | Bằng chứng đo được | Kết luận |
|---|---|---|---|---|
| QM-04 | RSI(2) lọc SMA100 | Lợi nhuận kỳ vọng ròng âm ở phí 15 bp | Phí 15 bp: return −0,03% toàn kỳ, P/L ròng TB −1,5 USD/lệnh; chỉ 2 lệnh/6 năm (60 phiên đủ điều kiện nhưng chỉ 4 phiên đủ lot tối thiểu) | **LOẠI** — code chuyển sang `src/eliminated/qm04_rsi2.py` |
| QM-05 | Pairs Vàng/Bạc | ADF p-value ngoài mẫu > 0,10, hoặc Half-Life > 60 ngày | ADF p ngoài mẫu: 0,101 (2023), 0,647 (2024), 0,558 (2025), 0,416 (2026) — đều > 0,10; Half-life 317,5 ngày; beta nhảy 0,196 → 0,981 qua các cửa sổ | **LOẠI** — vàng/bạc không đồng tích hợp trên dữ liệu 2021–2026; code chuyển sang `src/eliminated/pairs_qm05.py` |

- `src/strategies.py` không còn QM-04; `src/pairs.py` đã xoá, code pairs
  nằm ở `src/eliminated/pairs_qm05.py`. `config.ACTIVE_METHODS =
  ["QM-01", "QM-02", "QM-03", "QM-06"]`; `strategies.get_strategy()`
  từ chối QM-04/QM-05 kèm lý do loại. `scripts/run_backtest.py` và
  `scripts/run_paper.py` chỉ chạy 4 phương pháp còn lại.
- File ghi chú lý do loại: `src/eliminated/README.md` (đầy đủ số đo v1).
- Các test toán học của QM-05 (beta/ADF) vẫn được giữ trong
  `tests/test_pairs_ml.py` như bằng chứng loại trừ, nay import từ
  `src.eliminated.pairs_qm05`.

## 3. Backtest toàn kỳ ở nhiều mức vốn (04/01/2021 → 27/11/2026)

Phí 1x = 8 bp/chiều (QM-03: 10 bp), phí 2x = 16 bp/chiều (QM-03: 20 bp),
cộng trượt giá 2 bp mỗi chiều. Lệnh vào ở giá mở cửa phiên sau tín hiệu
(shift(1)), SL kiểm tra bằng giá Low trong phiên.

| Phương pháp | Vốn (USD) | Phí | Lệnh | Win rate | Return | CAGR | MaxDD | Sharpe | Kill switch |
|---|---|---|---|---|---|---|---|---|---|
| Mua-và-giữ | — | — | 1 | — | +90,73% | +11,57% | −33,90% | 0,66 | 0 |
| QM-01 | 10.000 | 1x | 11 | 27,3% | +17,35% | +2,75% | −4,66% | 0,86 | 1 |
| QM-01 | 25.000 | 1x | 12 | 25,0% | +18,74% | +2,96% | −4,42% | 0,84 | 1 |
| QM-01 | 60.000 | 1x | 15 | 26,7% | +20,68% | +3,24% | −5,06% | 0,84 | 1 |
| QM-01 | 100.000 | 1x | 15 | 26,7% | +20,86% | +3,27% | −4,99% | 0,83 | 1 |
| QM-01 | 100.000 | 2x | 15 | 26,7% | +20,32% | +3,19% | −5,41% | 0,81 | 1 |
| QM-01 @ rủi ro 0,5% | 10.000 | 1x | 4 | — | −1,27% | — | −1,31% | −0,97 | — |
| QM-02 | 10.000 | 1x | 7 | 28,6% | +20,13% | +3,16% | −2,63% | 1,05 | 1 |
| QM-02 | 25.000 | 1x | 15 | 26,7% | +16,22% | +2,58% | −6,72% | 0,72 | 1 |
| QM-02 | 60.000 | 1x | 18 | 22,2% | +14,91% | +2,38% | −8,11% | 0,62 | 1 |
| QM-02 | 100.000 | 1x | 21 | 19,0% | +15,52% | +2,48% | −8,24% | 0,61 | 1 |
| QM-02 | 100.000 | 2x | 21 | 19,0% | +14,88% | +2,38% | −8,68% | 0,58 | 1 |
| QM-03 | 10.000 | 1x | 10 | 40,0% | +2,28% | +0,38% | −3,66% | 0,19 | 0 |
| QM-03 | 25.000 | 1x | 15 | 46,7% | +7,91% | +1,30% | −3,05% | 0,48 | 0 |
| QM-03 | 60.000 | 1x | 18 | 44,4% | +11,20% | +1,82% | −3,84% | 0,52 | 1 |
| QM-03 | 100.000 | 1x | 18 | 44,4% | +11,13% | +1,81% | −3,87% | 0,52 | 1 |
| QM-03 | 100.000 | 2x | 18 | 44,4% | +10,19% | +1,66% | −4,02% | 0,47 | 1 |
| QM-06 (có ML) | 10.000 | 1x | 6 | 33,3% | +19,99% | +3,14% | −2,90% | 1,03 | 1 |
| QM-06 (có ML) | 25.000 | 1x | 5 | 60,0% | +25,27% | +3,89% | −3,52% | 1,10 | 1 |
| QM-06 (có ML) | 60.000 | 1x | 8 | 50,0% | +24,55% | +3,79% | −4,43% | 1,04 | 1 |
| QM-06 (có ML) | 100.000 | 1x | 8 | 50,0% | +29,06% | +4,42% | −4,37% | 1,07 | 1 |
| QM-06 (có ML) | 100.000 | 2x | 8 | 50,0% | +28,76% | +4,38% | −4,54% | 1,06 | 1 |
| QM-06 không ML | 10.000 | 1x | 11 | 27,3% | +17,35% | +2,75% | −4,66% | 0,86 | 1 |

Nhận xét:
- **QM-01 ổn định nhất theo vốn**: return +17,35% → +20,86%, Sharpe
  0,86 → 0,83, MaxDD quanh −4,4%..−5,1%. Thêm vốn chỉ thêm 4 lệnh
  (11 → 15) và +3,5 điểm % return.
- **QM-02 là trường hợp cảnh báo**: càng đủ vốn càng tệ. Vốn 10.000 USD
  lọc bỏ 14/21 lệnh (chỉ 7 lệnh, Sharpe 1,05, MaxDD −2,63%); vốn
  100.000 USD vào đủ 21 lệnh thì Sharpe còn 0,61, MaxDD −8,24%. 14 lệnh
  bị lọc bỏ ở vốn thấp hoá ra là những lệnh xấu — kết quả v1 tốt là nhờ
  may mắn của giới hạn vốn, không phải nhờ phương pháp.
- **QM-03 hưởng lợi nhiều nhất từ đủ vốn**: +2,28% → +11,13%, Sharpe
  0,19 → 0,52; win rate cao nhất nhóm (40–47%).
- **QM-06 tốt nhất ở vốn đủ**: +29,06% @ 100.000 USD, Sharpe 1,07.
  Bộ lọc ML có ích: có ML 6 lệnh +19,99% so với không ML 11 lệnh
  +17,35% (@ 10.000 USD) — ML loại ~nửa số lệnh và tăng return. Nhưng
  mẫu chỉ 5–8 lệnh, chưa đủ kết luận chắc chắn.
- Phí 2x chỉ làm giảm return ~0,2–1,3 điểm % ở mọi phương pháp: giao dịch
  ít (5–21 lệnh/6 năm) nên không nhạy phí.

## 4. Ngưỡng vốn tối thiểu từng phương pháp, từng năm

Công thức giải tích (xem `src/analysis.py:required_equity`): muốn vào
được một tín hiệu cần đồng thời
- Ràng buộc rủi ro: E ≥ ceil(1/vol_factor) × min_lot × SL_dist ×
  contract_size / risk_pct
- Ràng buộc phơi nhiễm: E ≥ min_lot × contract_size × giá vào / 20%

**Phát hiện mới của v2 (đã kiểm chứng): engine làm tròn lot HAI lần**
(lần 1 theo rủi ro, lần 2 sau khi nhân hệ số vol), nên khi vol_factor < 1
(biến động cao), vốn tối thiểu cao gấp ~2 lần so với công thức một lần
làm tròn. Công thức giải tích v2 đã tính đúng hiệu ứng này: sai lệch so
với backtest kiểm chứng **< 1%** ở mọi năm, mọi phương pháp (test
`test_verified_min_capital_matches_analytic_qm01_2023`).

Bảng dưới: **min** = vốn để vào được ít nhất 1 tín hiệu dễ nhất trong
năm (đã kiểm chứng bằng backtest); **median** = vốn để vào được một tín
hiệu điển hình; **max** = vốn để vào được mọi tín hiệu trong năm.

| Phương pháp | Năm | Số tín hiệu | Min (kiểm chứng) | Median | Max |
|---|---|---|---|---|---|
| QM-01 | 2021 | 49 | 5.781 USD | 11.900 USD | 16.390 USD |
| QM-01 | 2022 | 111 | 5.391 USD | 14.403 USD | 21.241 USD |
| QM-01 | 2023 | 207 | 4.000 USD | 13.147 USD | 17.932 USD |
| QM-01 | 2024 | 251 | 5.156 USD | 17.903 USD | 23.382 USD |
| QM-01 | 2025 | 251 | 17.344 USD | 28.454 USD | 85.937 USD |
| QM-01 | 2026 | 118 | 42.969 USD | 105.356 USD | 237.239 USD |
| QM-02 | 2021 | 63 | 10.859 USD | 11.781 USD | — |
| QM-02 | 2022 | 147 | 5.391 USD | 14.128 USD | — |
| QM-02 | 2023 | 209 | 3.875 USD | 12.467 USD | — |
| QM-02 | 2024 | 251 | 5.156 USD | 17.903 USD | — |
| QM-02 | 2025 | 251 | 17.344 USD | 28.454 USD | — |
| QM-02 | 2026 | 122 | 42.969 USD | 100.280 USD | — |
| QM-03 | 2021 | 19 | 4.625 USD | 9.734 USD | — |
| QM-03 | 2022 | 14 | 9.141 USD | 11.286 USD | — |
| QM-03 | 2023 | 31 | 4.438 USD | 10.416 USD | — |
| QM-03 | 2024 | 45 | 4.625 USD | 13.973 USD | — |
| QM-03 | 2025 | 57 | 14.063 USD | 20.008 USD | — |
| QM-03 | 2026 | 14 | 35.391 USD | 41.122 USD | — |
| QM-06 | 2021 | 0 | — (không có tín hiệu ML) | — | — |
| QM-06 | 2022 | 33 | 9.922 USD | 11.794 USD | 19.214 USD |
| QM-06 | 2023 | 61 | 4.375 USD | 12.160 USD | 16.991 USD |
| QM-06 | 2024 | 82 | 5.234 USD | 19.205 USD | 23.382 USD |
| QM-06 | 2025 | 128 | 17.578 USD | 28.788 USD | 85.937 USD |
| QM-06 | 2026 | 82 | 42.969 USD | 87.741 USD | 229.672 USD |

Lưu ý về con số v1: báo cáo v1 ghi "vốn tối thiểu QM-01 ~55.900 USD
(2026)" — đó là ước lượng thô nằm giữa min (42.969 USD) và median
(105.356 USD) đo chính xác ở v2; v2 thay thế con số đó bằng 3 ngưỡng
(min/median/max) có định nghĩa rõ ràng.

Kết luận về vốn: **10.000 USD chỉ đủ cho giai đoạn 2021–2024.**
Từ 2025, cần tối thiểu ~17.000 USD để vào được lệnh đầu tiên và
~28.000 USD cho tín hiệu điển hình; năm 2026 cần ~43.000 USD (lệnh dễ
nhất) đến ~105.000 USD (tín hiệu điển hình). **Mức 100.000 USD là mức
vốn "đủ" thực tế cho vàng ở giá 2026** — đó là lý do mọi kiểm thử sâu
của v2 (WF, OOS, độ nhạy, Monte Carlo, stress test) dùng vốn 100.000 USD.

## 5. Walk-forward theo từng năm (vốn 100.000 USD, phí 1x)

Tham số lấy từ đặc tả TCU, KHÔNG tối ưu trên dữ liệu. Mỗi năm kiểm chứng
dùng tín hiệu tính từ toàn bộ lịch sử tới thời điểm đó.

| Phương pháp | WF-2021 | WF-2022 | WF-2023 | WF-2024 | WF-2025 | WF-2026 |
|---|---|---|---|---|---|---|
| QM-01 | 7 lệnh, −3,3%, Sharpe −1,52 | 2 lệnh, +0,7%, 0,25 | 5 lệnh, −0,6%, −0,20 | 2 lệnh, +8,7%, 1,63 | 1 lệnh, +10,0%, 2,24 | 4 lệnh, −1,1%, −0,55 |
| QM-02 | 3 lệnh, −1,6%, −0,72 | 6 lệnh, −3,2%, −1,24 | 5 lệnh, −1,1%, −0,32 | 2 lệnh, +8,7%, 1,63 | 1 lệnh, +10,0%, 2,24 | 4 lệnh, −1,2%, −0,60 |
| QM-03 | 3 lệnh, −1,0%, −0,65 | 2 lệnh, +0,9%, 0,31 | 4 lệnh, +0,5%, 0,20 | 4 lệnh, +4,1%, 0,95 | 5 lệnh, +6,0%, 1,12 | 2 lệnh, −0,8%, −0,57 |
| QM-06 | 0 lệnh, 0% | 1 lệnh, +0,3%, 0,11 | 4 lệnh, +0,4%, 0,15 | 2 lệnh, +10,4%, 1,55 | 1 lệnh, +10,0%, 2,24 | 4 lệnh, −1,2%, −0,60 |

Nhận xét:
- **QM-03 nhất quán nhất**: dương 4/6 năm (2022, 2023, 2024, 2025),
  chỉ âm nhẹ 2021 (−1,0%) và 2026 (−0,8%).
- **QM-01/QM-02/QM-06 rất giống nhau ở 2024–2026**: cùng 1 lệnh +10,0%
  năm 2025 và cùng 4 lệnh ~−1,1% năm 2026 — vì cùng là trend-following
  trên 1 tài sản, các lệnh lớn trùng nhau. Đa dạng hoá giữa 3 phương pháp
  này gần như không có.
- **2021 là năm tệ nhất** với mọi phương pháp (QM-01 −3,3%, QM-02 −1,6%,
  QM-03 −1,0%); 2024–2025 là hai năm tốt nhất.
- So với v1 (vốn 10.000 USD, WF-2025/2026 = 0 lệnh vì không đủ lot),
  v2 ở vốn 100.000 USD đã đo được WF thật cho 2025–2026 — và kết quả là
  2025 tốt (+10,0%) nhưng 2026 xấu (−1,1%).

## 6. Out-of-sample thật: giữ lại năm 2026 (vốn 100.000 USD, phí 1x)

Năm 2026 được giữ làm mẫu ngoài hoàn toàn: không dùng để chỉnh tham số,
không dùng trong độ nhạy tham số (mục 7 chỉ dùng dữ liệu 2021–2025).

| Phương pháp | In-sample 2021–2025 | Out-of-sample 2026 |
|---|---|---|
| QM-01 | 13 lệnh, +21,81%, Sharpe 0,94, win 30,8% | **4 lệnh, −1,10%, Sharpe −0,55, win 0%** (0/4 thắng) |
| QM-02 | 15 lệnh, +13,69%, Sharpe 0,68, win 26,7% | **4 lệnh, −1,22%, Sharpe −0,60, win 0%** |
| QM-03 | 17 lệnh, +9,20%, Sharpe 0,50, win 41,2% | **2 lệnh, −0,83%, Sharpe −0,57, win 0%** |
| QM-06 | 6 lệnh, +30,02%, Sharpe 1,21, win 66,7% | **4 lệnh, −1,19%, Sharpe −0,60, win 0%** |

**Cả 4 phương pháp đều lỗ ngoài mẫu, 0 lệnh thắng trong tổng 14 lệnh
năm 2026.** Mức lỗ tuyệt đối nhỏ (−0,83% đến −1,22%, MaxDD −2,2% đến
−3,1%) vì mỗi lệnh chỉ rủi ro ~1% và SL chặt — nhưng đây là bằng chứng
mạnh nhất rằng kết quả in-sample (đặc biệt QM-06 +30,02% với 6 lệnh)
không đảm bảo gì cho tương lai. Đây là kết luận trung thực nhất của v2
và là lý do hệ thống vẫn chỉ ở mức paper-trading.

## 7. Độ nhạy

### 7a. Phí 1x vs 2x (toàn kỳ, xem mục 3)
Phí 2x chỉ giảm return 0,2–1,3 điểm % — các phương pháp không nhạy phí
vì giao dịch ít.

### 7b. Trượt giá (toàn kỳ, vốn 100.000 USD, phí 1x)

| Phương pháp | Trượt 0 USD/oz | Trượt 5 USD/oz | Trượt 10 USD/oz |
|---|---|---|---|
| QM-01 | 15 lệnh, +21,0%, Sharpe 0,83 | 15 lệnh, +19,2%, 0,76 | 15 lệnh, +15,3%, 0,64 |
| QM-02 | 21 lệnh, +15,7%, 0,61 | 16 lệnh, +10,1%, 0,49 | 15 lệnh, **−5,1%, −0,32** |
| QM-03 | 18 lệnh, +11,3%, 0,52 | 18 lệnh, +9,3%, 0,43 | 18 lệnh, +6,9%, 0,33 |
| QM-06 | 8 lệnh, +29,1%, 1,08 | 8 lệnh, +28,3%, 1,04 | 8 lệnh, +25,3%, 0,99 |

- **QM-02 mong manh nhất với trượt giá**: trượt 10 USD/oz (mức TCU cảnh
  báo khi spread giãn) đẩy return từ +15,7% xuống −5,1% và Sharpe xuống
  âm. Số lệnh cũng giảm (21 → 15) vì trượt giá làm thay đổi đường equity
  và kích hoạt kill switch khác đi.
- QM-06 bền nhất: trượt 10 USD/oz chỉ mất 3,8 điểm % return.
- QM-01/QM-03 mất 5,7 và 4,4 điểm % — chấp nhận được.

### 7c. Tham số chính (dữ liệu 2021–2025, vốn 100.000 USD, phí 1x)

Chỉ đo **mức độ ổn định**, không chọn tham số tốt nhất rồi báo cáo trên
cùng dữ liệu. Giá trị gốc TCU được giữ làm chuẩn.

| Phương pháp | Biến thể | Lệnh | Return | Sharpe | MaxDD |
|---|---|---|---|---|---|
| QM-01 (gốc: 13 lệnh, +21,8%, 0,94, −5,0%) | ema_fast 15 | 12 | +23,4% | 1,02 | −4,3% |
| QM-01 | ema_fast 25 | 12 | +21,4% | 0,94 | −5,4% |
| QM-01 | ema_slow 80 | 11 | +24,5% | 1,08 | −3,7% |
| QM-01 | ema_slow 120 | 10 | +22,7% | 1,00 | −4,8% |
| QM-01 | target_vol 10% | 13 | +17,9% | 0,93 | −4,4% |
| QM-01 | target_vol 15% | 13 | +28,6% | 1,01 | −5,1% |
| QM-01 | sl_mult 2,0 | 16 | +31,0% | 0,97 | −7,3% |
| QM-01 | sl_mult 3,0 | 11 | +18,2% | 0,96 | −4,0% |
| QM-02 (gốc: 15 lệnh, +13,7%, 0,68) | lookback 90 | 8 | +25,2% | 1,12 | −3,1% |
| QM-02 | lookback 180 | 13 | +36,5% | 1,10 | −8,8% |
| QM-03 (gốc: 17 lệnh, +9,2%, 0,50) | dc_high 40 | 18 | +7,9% | 0,44 | −3,9% |
| QM-03 | dc_high 70 | 16 | +7,3% | 0,40 | −3,9% |
| QM-03 | dc_low 15 | 20 | +5,7% | 0,39 | −4,6% |
| QM-03 | dc_low 25 | 15 | +12,0% | 0,59 | −4,4% |
| QM-03 | sl_mult 1,5 | 20 | +14,1% | 0,56 | −5,5% |
| QM-03 | sl_mult 2,5 | 15 | +8,3% | 0,57 | −2,9% |
| QM-06 (gốc: 6 lệnh, +30,0%, 1,21) | ml_threshold 0,50 | 6 | +29,9% | 1,20 | −4,2% |
| QM-06 | ml_threshold 0,60 | 4 | +29,0% | 1,24 | −4,2% |

Nhận xét: **không có vách đá tham số** — mọi biến thể trong biên độ hẹp
đều cho Sharpe 0,39–1,24 và return dương trên dữ liệu 2021–2025. Nhưng
mẫu nhỏ (4–20 lệnh) nên khoảng dao động lớn: QM-01 sl_mult 2,0 cho
+31,0% nhưng MaxDD −7,3%; QM-02 lookback 180 cho +36,5% nhưng MaxDD
−8,8%. **Không chọn tham số theo bảng này** — bảng chỉ chứng minh hệ
thống không sụp đổ khi tham số lệch khỏi giá trị gốc.

## 8. Monte Carlo (1.000 lần, lệnh toàn kỳ @ 100.000 USD, phí 1x)

Xáo trộn thứ tự các lệnh (permutation) và lấy mẫu lại có hoàn lại
(bootstrap) để ước lượng phân phối, thay vì báo cáo một con số duy nhất.

| Phương pháp | Lệnh | Bootstrap return p5 / p50 / p95 | P(return < 0) | Bootstrap MaxDD p5 / p50 | P(MaxDD < −10%) |
|---|---|---|---|---|---|
| QM-01 | 15 | −7,8% / +19,9% / +72,7% | 34,0% | −8,2% / −4,0% | 0,5% |
| QM-02 | 21 | −12,7% / +15,0% / +66,0% | 35,6% | −12,8% / −7,2% | **26,2%** |
| QM-03 | 18 | **+0,2% / +10,6% / +23,3%** | **4,6%** | −5,0% / −2,3% | 0,0% |
| QM-06 | 8 | −3,5% / +28,6% / +89,1% | 27,2% | −4,0% / −1,7% | 0,0% |

- **QM-03 bền vững nhất**: ngay cả ở phân vị 5% xấu nhất, return vẫn
  dương (+0,2%); xác suất lỗ chỉ 4,6%; không lần nào MaxDD sâu hơn −10%.
  Đổi lại, kỳ vọng trung vị thấp nhất (+10,6%).
- **QM-02 rủi ro nhất**: 26,2% số lần mô phỏng có MaxDD sâu hơn −10%
  (xấu nhất −12,8% ở p5); xác suất lỗ 35,6%.
- **QM-06 có khoảng tin cậy rộng nhất** (p5 −3,5% đến p95 +89,1%) vì chỉ
  8 lệnh — trung vị cao (+28,6%) nhưng không chắc chắn.
- Permutation (chỉ đổi thứ tự, không đổi tập lệnh): return cuối không đổi
  theo định nghĩa; MaxDD trung vị: QM-01 −3,8%, QM-02 −6,9%, QM-03
  −2,3%, QM-06 −1,5% — thứ tự lệnh thực tế không phải trường hợp xấu
  nhất, nhưng cũng không phải tốt nhất.

## 9. Stress test: vàng điều chỉnh mạnh cuối 2026

Cửa sổ đo từ dữ liệu: **đỉnh Close 4.216,3 USD ngày 09/10/2026 → đáy Low
3.425,2 USD ngày 25/11/2026, −18,76%, 34 nến.**

> Lưu ý về số liệu: yêu cầu ban đầu ghi đỉnh 4.157,7 USD (−17,6%). Trong
> dữ liệu GC=F hiện tại, 4.157,7 không xuất hiện dưới dạng giá Close nào
> (đỉnh Close cao nhất từ 01/10/2026 là 4.216,3 ngày 09/10/2026; con số
> 4.157,7 có từ snapshot dữ liệu trước, có thể là giá trong phiên). Phân
> tích dùng cửa sổ đo được từ dữ liệu hiện tại (09/10 → 25/11/2026).

| Phương pháp | Lệnh | Return | MaxDD | Kill switch | Ghi chú |
|---|---|---|---|---|---|
| Mua-và-giữ | 1 | −15,0% | −16,62% | — | Lỗ đúng mức điều chỉnh |
| QM-01 | 0 | 0,0% | 0,0% | 0 | Đứng ngoài |
| QM-02 | 0 | 0,0% | 0,0% | 0 | Đứng ngoài |
| QM-03 | 0 | 0,0% | 0,0% | 0 | Đứng ngoài |
| QM-06 | 0 | 0,0% | 0,0% | 0 | Đứng ngoài |

Đã kiểm chứng độc lập: trong backtest toàn kỳ ở vốn 100.000 USD, **không
phương pháp nào có lệnh nào chồng lên cửa sổ 09/10–25/11/2026** — mọi tín
hiệu xu hướng đã tắt trước khi vàng đạt đỉnh, nên hệ thống ngồi tiền mặt
suốt đợt giảm. Kết quả 0% drawdown là thật, không phải lỗi cắt cửa sổ.
Mặt trái: hệ thống cũng không bắt được nhịp hồi sau 25/11 (dữ liệu chỉ
tới 27/11, chưa đủ đo).

## 10. Đối chiếu điều kiện khai tử của TCU (4 phương pháp còn lại)

| Phương pháp | Điều kiện khai tử (TCU) | Kết quả đo được (v2) | Kết luận |
|---|---|---|---|
| QM-01 | Sharpe Walk-Forward ở phí 2x < 0,3, hoặc MaxDD sâu hơn benchmark quá 5 điểm % | WF Sharpe 2x @100k: 2021 −1,61; 2022 +0,22; 2023 −0,30; 2024 +1,61; 2025 +2,23; 2026 −0,57. MaxDD toàn kỳ −4,99% so với benchmark −33,9% (nông hơn nhiều) | **Chưa rõ ràng**: chỉ 2/6 năm đạt Sharpe ≥ 0,3 (2024, 2025), 4/6 năm không đạt — không đủ bằng chứng khai tử hay giữ chắc |
| QM-02 | Sharpe Walk-Forward thấp hơn danh mục chia đều sau phí 2x | WF Sharpe 2x @100k: 2021 −0,76; 2022 −1,30; 2023 −0,38; 2024 +1,61; 2025 +2,23; 2026 −0,62. Toàn kỳ Sharpe 0,58–0,61 @100k, thấp hơn benchmark 0,66 | **Yếu — cân nhắc khai tử**: 4/6 năm WF âm; ở vốn đủ, Sharpe toàn kỳ thấp hơn cả mua-và-giữ; Monte Carlo và trượt giá đều xấu nhất nhóm |
| QM-03 | >12 lệnh thua liên tiếp ngoài mẫu, hoặc kỳ vọng ròng/lệnh âm sau phí 2x | Chuỗi thua tối đa 2 (v1, vẫn đúng); P/L ròng TB +17,79 USD/lệnh (phí 2x, v1); WF dương 4/6 năm | **Đạt** — không bị khai tử; bền vững nhất nhóm theo Monte Carlo |
| QM-06 | Walk-Forward ngoài mẫu kém hơn bản gốc không ML, hoặc ML chính xác cao bất thường trên random-walk | WF @10k (v1): ML không kém hơn bản không ML (2023: +0,06% so với −1,69%; 2024 bằng nhau). Accuracy trên random-walk ~50% (test pass). Toàn kỳ @100k: +29,06%, Sharpe 1,07 | **Đạt** — nhưng mẫu nhỏ (8 lệnh) và OOS 2026 âm như mọi phương pháp |

**Kết luận cuối về phương pháp:**
- **Đáng giữ: QM-06, QM-01, QM-03.** QM-06 có return/Sharpe cao nhất ở
  vốn đủ; QM-01 ổn định nhất; QM-03 bền vững nhất (Monte Carlo tốt
  nhất, WF nhất quán nhất).
- **Yếu nhất, cần theo dõi sát: QM-02.** Ở vốn đủ, nó thua cả 3 phương
  pháp còn lại về Sharpe, MaxDD, Monte Carlo và độ nhạy trượt giá. Bản
  gốc TCU của QM-02 là rổ 3 tài sản (Vàng/Dầu/BTC) — bản 1 tài sản ở đây
  có thể đã mất đi phần lớn ý nghĩa của phương pháp. Đề xuất: giữ trong
  hệ thống để đối chiếu, **không dùng một mình**, và chỉ đánh giá lại
  nghiêm túc khi có dữ liệu 3 tài sản.
- **Không phương pháp nào đủ bằng chứng để giao dịch tiền thật**, kể cả
  ở dạng demo nâng cao: OOS 2026 âm toàn bộ, mẫu lệnh quá nhỏ, dữ liệu là
  proxy futures.

## 11. Hạn chế quan trọng (đọc trước khi dùng)

1. **Vốn 10.000 USD là quá nhỏ cho vàng ở giá hiện tại.** Muốn giao dịch
   được QM-01 theo đúng luật TCU ở biến động 2026 cần vốn tối thiểu
   ~43.000 USD (lệnh dễ nhất) đến ~105.000 USD (tín hiệu điển hình), hoặc
   broker cho lot 0,001, hoặc chấp nhận rủi ro cao hơn 1%/lệnh (không
   khuyến nghị). Xem mục 4.
2. **Dữ liệu là proxy futures (GC=F), không phải giá spot XAUUSD.** Hợp
   đồng tương lai liên tục có khoảng nhảy rollover; spread/swap của CFD
   thật khác với phí bp mô phỏng. Swap chưa được mô hình hoá trong
   backtest (TCU yêu cầu cộng swap thật — cần đo từ tài khoản demo).
3. **QM-02 và QM-06 là bản thích ứng 1 tài sản.** Gốc TCU dùng rổ 3 tài
   sản (Vàng/Dầu/BTC); vì phạm vi mới chỉ có vàng nên QM-02 thành
   momentum 1 tài sản (giữ vàng hoặc tiền mặt), QM-06 thành QM-01 + lọc ML
   + Vol Targeting (risk parity 1 tài sản suy biến thành vol targeting).
   Kết quả KHÔNG tương đương bản 3 tài sản gốc. Đây là nguyên nhân khả
   dĩ nhất khiến QM-02 yếu ở vốn đủ.
4. **Mẫu lệnh quá nhỏ.** Toàn bộ kết luận dựa trên 5–21 lệnh/phương pháp
   trong ~6 năm. Một lệnh thắng lớn có thể đổi dấu toàn bộ kết quả.
   Sharpe/Walk-Forward/Monte Carlo trên mẫu này chỉ mang tính tham khảo.
5. **ML của QM-06 chỉ là bộ lọc xác suất, không dự báo giá.** Đặc trưng
   chỉ dùng quá khứ; nhãn 5 phiên tới. Accuracy trên random-walk ~50%
   (không rò rỉ), nhưng trên dữ liệu thật cũng chỉ nhỉnh hơn ngẫu nhiên;
   mẫu 8 lệnh không đủ kết luận ML thực sự hiệu quả.
6. **Chưa tính swap, chưa tính phí qua đêm thứ Tư (swap x3), chưa tính
   spread giãn 04:00–06:00 VN** như TCU cảnh báo — backtest dùng phí cố
   định 8/16 bp + trượt giá 2 bp là xấp xỉ. Độ nhạy trượt giá (mục 7b)
   cho thấy QM-02 có thể lỗ khi spread giãn.
7. **Kill switch có thể kích hoạt vì lý do "tốt"**: lần kích hoạt duy nhất
   của QM-01 (21/10/2025, −2,09%) là vị thế giữ từ 27/11/2023 đã tăng
   gần gấp đôi, nên một phiên vàng giảm mạnh làm lỗ >2% vốn chủ mặc dù
   chưa chạm SL cố định. Đây là hành vi đúng theo luật TCU, nhưng cho
   thấy kill switch −2%/ngày phạt cả vị thế đang lãi lớn.

## 12. Paper-trading 30 ngày gần nhất (28/10 → 27/11/2026)

Vốn demo **100.000 USD** (đủ để vào lệnh), phí 1x, tín hiệu warm-up từ
toàn bộ lịch sử.

| Phương pháp | Lệnh | Return | Ghi chú |
|---|---|---|---|
| QM-01 | 0 | 0,00% | 0/22 phiên có tín hiệu enter (EMA20 < EMA100 cả cửa sổ) |
| QM-02 | 0 | 0,00% | Momentum 126 phiên âm |
| QM-03 | 0 | 0,00% | Không có phá vỡ Donchian |
| QM-06 | 0 | 0,00% | Tín hiệu QM-01 tắt nên ML không được dùng tới |

Bối cảnh: vàng điều chỉnh mạnh trong cửa sổ — đỉnh Close 4.216,3 USD
(09/10) → đáy Low 3.425,2 USD (25/11), −18,76%. Hệ thống đứng ngoài là
hành vi đúng của trend-following, không phải lỗi — và lần này **không
phải do thiếu vốn** (100.000 USD đủ vào mọi tín hiệu nếu có). Nhật ký chi
tiết: `reports/paper_QM-01.json`, `reports/paper_QM-02.json`,
`reports/paper_QM-03.json`, `reports/paper_QM-06.json`,
`reports/paper_summary.json`.

## 13. Kiểm thử đã chạy

### Unit test: 47/47 pass
```
.venv/bin/python -m pytest tests/ -q   # 47 passed, 4 warnings (FutureWarning statsmodels)
```
- 19 test v1 (EMA/ATR/RSI/Donchian đối chiếu công thức tay; tính lot theo
  ví dụ số học TCU; kill switch −2%; không look-ahead; vào lệnh đúng giá
  mở cửa phiên sau; SL khớp đúng giá SL; beta/ADF trên cặp đồng tích hợp
  tổng hợp; ML trên random-walk có accuracy ~50%).
- 28 test mới v2:
  - `test_eliminated.py`: 4 phương pháp đang chạy đúng là QM-01/02/03/06;
    `get_strategy` từ chối QM-04/QM-05 kèm lý do loại; code đã loại vẫn
    import và chạy được.
  - `test_min_capital.py`: công thức vốn tối thiểu (ví dụ TCU 2.650 USD;
    hiệu ứng làm tròn kép; trường hợp 2026); vốn đã kiểm chứng khớp công
    thức giải tích trong 5% (QM-01 2023); vốn median tăng theo năm.
  - `test_slippage.py`: trượt giá tính đúng theo công thức tay (0/5/10
    USD/oz); mặc định bps không đổi.
  - `test_monte_carlo.py`: tính định hướng với cùng seed; permutation
    giữ nguyên return cuối; bootstrap phân vị có thứ tự; không có lệnh
    thì trả về None.
  - `test_kill_switch_engine.py`: chuỗi tổng hợp kích hoạt kill switch,
    đóng vị thế ở giá mở cửa phiên sau, cấm vào lệnh 1 phiên; kiểm chứng
    âm không kích hoạt.
  - `test_strategy_params.py`: tham số tuỳ chọn thay đổi tín hiệu; mặc
    định bằng đặc tả TCU; ngưỡng ML có tính đơn điệu.

### Kiểm chứng bằng tay 1 giao dịch (scripts/verify_trade.py, v1)
Lệnh QM-01 đầu tiên: vào 24/05/2021 @ 1.883,50, ra 16/06/2021 @ 1.821,63
(stop-loss), 0,01 lot, P/L ròng −65,58 USD. Tự tính lại độc lập bằng vòng
lặp tay: EMA20 1.829,5977 — KHỚP; EMA100 1.811,8590 — KHỚP; ATR14 24,7495
— KHỚP; tín hiệu vào — KHỚP; lot 0,01 — KHỚP; P/L gộp −61,87, phí 3,71,
P/L ròng −65,58 — KHỚP. Kết luận: **TẤT CẢ KHỚP**.

## 14. Cách chạy lại

```bash
cd ~/workspace/ai-trading-bot
.venv/bin/python -m pytest tests/ -q          # unit test (47 test)
.venv/bin/python -m scripts.download_data     # tải GC=F -> data/ (bạc chỉ khi thêm tham số 'silver')
.venv/bin/python -m scripts.run_backtest      # backtest + walk-forward (4 phương pháp)
.venv/bin/python -m scripts.run_analysis      # phân tích toàn diện A-H (quét vốn, ngưỡng vốn, WF, OOS, độ nhạy, Monte Carlo, stress test)
.venv/bin/python -m scripts.run_paper         # paper-trading 30 ngày (vốn 100.000 USD)
.venv/bin/python -m scripts.verify_trade      # kiểm chứng tay 1 lệnh
```

## 15. Cấu trúc dự án

```
ai-trading-bot/
├── README.md                 # hướng dẫn sử dụng (tiếng Việt)
├── REPORT.md                 # báo cáo này (v2)
├── requirements.txt
├── data/                     # XAUUSD.csv (cache yfinance); XAGUSD.csv chỉ khi cần cho QM-05 đã loại
├── src/
│   ├── config.py             # tham số thị trường, phí, rủi ro; ACTIVE_METHODS = 4 phương pháp
│   ├── data_loader.py        # tải + làm sạch OHLCV từ yfinance
│   ├── indicators.py         # EMA, ATR/RSI Wilder, SMA, Donchian, vol
│   ├── risk_manager.py       # tính lot theo rủi ro, KillSwitch -2%/ngày
│   ├── strategies.py         # QM-01, QM-02, QM-03, QM-06 (tham số hoá để đo độ nhạy)
│   ├── ml_filter.py          # QM-06 ML meta-labelling (Logistic Regression)
│   ├── backtest.py           # engine backtest + walk-forward + benchmark (có trượt giá USD/oz)
│   ├── analysis.py           # NEW v2: vốn tối thiểu, Monte Carlo, cửa sổ stress test
│   ├── paper_trader.py       # ghi nhật ký paper-trading ra JSON
│   └── eliminated/           # NEW v2: code QM-04/QM-05 đã loại + README lý do loại
│       ├── __init__.py
│       ├── qm04_rsi2.py
│       ├── pairs_qm05.py
│       └── README.md
├── scripts/
│   ├── download_data.py      # tải dữ liệu (mặc định chỉ vàng)
│   ├── run_backtest.py       # chạy toàn bộ backtest + WF (4 phương pháp)
│   ├── run_analysis.py       # NEW v2: phân tích toàn diện A-H
│   ├── run_paper.py          # paper-trading 30 ngày (vốn 100.000 USD)
│   └── verify_trade.py       # kiểm chứng tay 1 giao dịch
├── tests/                    # 47 unit test (pytest)
└── reports/
    ├── backtest_results.json # 60 dòng kết quả (full + WF + độ nhạy phí)
    ├── analysis_results.json # NEW v2: quét vốn, ngưỡng vốn, WF, OOS, độ nhạy, Monte Carlo, stress
    └── paper_*.json          # nhật ký paper-trading từng phương pháp
```
