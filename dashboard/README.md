# Dashboard paper-trading hàng ngày

Trang HTML tĩnh theo dõi paper-trading, sinh từ dữ liệu paper-trading
thật (không cần server, không cần đăng nhập, không gửi dữ liệu ra ngoài).

## Cách dùng

```bash
cd ~/workspace/ai-trading-bot
.venv/bin/python -m scripts.run_paper         # 1. chạy paper-trading 30 ngày
.venv/bin/python -m scripts.make_dashboard    # 2. sinh lại dashboard
```

Mở file `dashboard.html` trong thư mục này bằng trình duyệt
(`file://.../dashboard/dashboard.html`).

## Nội dung trang

1. **Tổng quan 30 ngày**: mỗi phương pháp × thị trường — trạng thái
   (đang giữ/đứng ngoài), vốn hiện tại, return, drawdown, lệnh gần nhất.
2. **Tín hiệu hiện tại**: EMA20/100, momentum 126 phiên, Donchian 55/20,
   RSI(2)/SMA100, P(lãi) ML, z-score cặp WTI/Brent — tính từ dữ liệu mới
   nhất.
3. **Nhật ký lệnh 30 ngày** từng phương pháp.
4. **Cảnh báo**: drawdown vượt −10%, out-of-sample 2026 âm, momentum crash.

## Chạy hàng ngày

Chạy sau `scripts/run_paper.py` (thủ công hoặc cron local trên máy này —
cron chỉ chạy khi máy bật). Mỗi lần chạy `make_dashboard.py` sẽ ghi đè
`dashboard.html` bằng dữ liệu paper mới nhất.

## Lưu ý

- Không lưu mật khẩu, token hay thông tin tài khoản nào vào dashboard;
  mọi số liệu đều là mô phỏng paper-trading.
- Trang là một file duy nhất, CSS inline, không phụ thuộc mạng.
