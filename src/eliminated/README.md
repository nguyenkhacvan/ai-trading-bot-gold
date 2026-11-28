# Phương pháp đã bị loại — QM-04 và QM-05 (bản v2, trên vàng)

> **Cập nhật v3 (29/11/2026):** QM-04 và QM-05 **đã được khôi phục có điều
> kiện ở v3 theo từng thị trường/cặp** — xem `src/strategies.py`
> (`get_strategy()` chặn QM-04 theo thị trường) và `src/pairs.py`
> (QM-05 cả 3 cặp), trạng thái trong `src/config.py`
> (`METHOD_MARKET_STATUS`). Kết luận v3: QM-04 chỉ đạt trên dầu
> (rất yếu); QM-05 chỉ cặp WTI/Brent đạt có điều kiện. Thư mục này giữ
> code v2 nguyên vẹn để đối chiếu; các số dưới đây là **chỉ trên vàng,
> bản v2** — không áp dụng cho dầu/BTC hay các cặp khác.

Hai phương pháp này **không còn chạy trong hệ thống chính** (bản v2).
Code được giữ nguyên vẹn ở đây để sau này vẫn xem lại / kiểm chứng
được, nhưng các runner v2 (`scripts/run_backtest.py`,
`scripts/run_paper.py`) chỉ chạy 4 phương pháp còn lại (QM-01, QM-02,
QM-03, QM-06). Muốn chạy lại QM-04 hay QM-05 phải import trực tiếp
module trong thư mục này — cố tình làm vậy để không ai vô tình dùng lại
một phương pháp đã bị khai tử.

## QM-04 — RSI(2) lọc SMA100 (`qm04_rsi2.py`)

**Điều kiện khai tử của TCU:** lợi nhuận kỳ vọng ròng âm ở phí 15 bp.

**Số đo được (backtest 2021–2026, GC=F, vốn 10.000 USD):**

| Phí | Lệnh | Return | P/L ròng trung bình / lệnh |
|---|---|---|---|
| 5 bp | 2 | +0,05% | +2,7 USD |
| 10 bp | 2 | +0,01% | +0,6 USD |
| 15 bp | 2 | −0,03% | −1,5 USD |
| 20 bp | 2 | −0,07% | −3,6 USD |

Ở phí 15 bp lợi nhuận kỳ vọng ròng đã âm → **đạt đúng điều kiện khai tử**.
Ngoài ra khung ngày gần như không phải sân chơi của QM-04: 60 phiên đủ
điều kiện RSI(2) < 10 trong 6 năm nhưng chỉ 4 phiên đủ lot tối thiểu → 2
lệnh. TCU ghi H4 "chỉ khi phí rất thấp".

## QM-05 — Pairs Vàng/Bạc (`pairs_qm05.py`)

**Điều kiện khai tử của TCU:** ADF p-value ngoài mẫu > 0,10, hoặc
Half-Life > 60 ngày.

**Số đo được (backtest 2021–2026, GC=F + SI=F, vốn 10.000 USD):**

| Cửa sổ kiểm chứng | ADF p-value | Beta | Half-life |
|---|---|---|---|
| Toàn kỳ (beta ước trên 60% đầu) | — | 0,640 | 317,5 ngày |
| Ngoài mẫu 2023 | 0,101 | 0,196 | — |
| Ngoài mẫu 2024 | 0,647 | 0,981 | — |
| Ngoài mẫu 2025 | 0,558 | 0,845 | — |
| Ngoài mẫu 2026 | 0,416 | 0,913 | — |

ADF p-value ngoài mẫu đều > 0,10 (thậm chí > 0,4), half-life 317,5 ngày
(gấp 5 lần ngưỡng 60 ngày), beta nhảy 0,196 → 0,981 qua các cửa sổ →
**vàng/bạc không đồng tích hợp trên dữ liệu 2021–2026**. Kết quả giao
dịch toàn kỳ (+1,56% ở phí 1x, 16 lệnh) không có nền tảng thống kê; nếu
spread không hồi quy về trung bình thì đó chỉ là may mắn. → **BỊ LOẠI**.

Ghi chú: dữ liệu bạc SI=F **đã được tải lại trong v3**
(`scripts/download_data.py` tải đủ 6 mã) để chạy QM-05 cả 3 cặp; muốn
chạy lại QM-05 v2 trên cặp Vàng/Bạc vẫn dùng file `data/XAGUSD.csv`.
Ở v3, cặp Vàng/Bạc vẫn bị loại (ADF ngoài mẫu 0,152/0,752/0,462/0,616,
gộp 0,668; half-life 317,5 ngày; beta 0,482) — xem REPORT.md §2.
