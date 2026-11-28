"""Sinh dashboard paper-trading hàng ngày — trang HTML tĩnh (v3).

Chạy:  .venv/bin/python -m scripts.run_paper && .venv/bin/python -m scripts.make_dashboard
Kết quả: dashboard/dashboard.html (một file duy nhất, CSS inline, không
phụ thuộc mạng, mở bằng trình duyệt local qua file://).

Nội dung (theo research-v3 §8.5):
1. Tiêu đề + thời gian cập nhật, cửa sổ dữ liệu, vốn demo.
2. Bảng tổng quan: mỗi phương pháp x thị trường — trạng thái (giữ/đứng
   ngoài), vốn hiện tại, return 30 ngày, drawdown, lệnh gần nhất, số lệnh.
3. Chi tiết từng phương pháp: tín hiệu hiện tại (EMA20/100, momentum 126,
   Donchian H55/L20, RSI(2)/SMA100, z-score spread, P(lãi) ML) + nhật ký
   lệnh 30 ngày.
4. Cảnh báo: kill switch, drawdown > -10%, OOS 2026 âm, dữ liệu.
5. Chân trang: chỉ paper-trading, không phải lời khuyên đầu tư.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import config, data_loader, strategies
from src.ml_filter import expanding_window_probs
from src.pairs import prepare_pairs

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"
OUT_DIR = ROOT / "dashboard"


def _load_papers() -> list[dict]:
    papers = []
    if (REPORTS / "paper_summary.json").exists():
        with open(REPORTS / "paper_summary.json", encoding="utf-8") as f:
            summary = json.load(f)
        for key, s in summary.items():
            s = dict(s)
            s.setdefault("key", key)
            papers.append(s)
    return papers


def _current_signals() -> dict:
    """Tín hiệu hiện tại (phiên cuối dữ liệu) cho từng thị trường."""
    out = {}
    for m in ["XAUUSD", "USOIL", "BTCUSD"]:
        df = data_loader.load_or_download(m)
        dpy = config.MARKETS[m]["days_per_year"]
        last = df.iloc[-1]
        sig01 = strategies.qm01_trend_ema(df, days_per_year=dpy).iloc[-1]
        sig02 = strategies.qm02_tsmom(df, days_per_year=dpy).iloc[-1]
        sig03 = strategies.qm03_donchian(df, days_per_year=dpy).iloc[-1]
        sig04 = strategies.qm04_rsi2(df, days_per_year=dpy).iloc[-1]
        ml = expanding_window_probs(df["Close"])
        ml_last = ml.dropna()
        out[m] = {
            "last_date": str(df.index[-1].date()),
            "close": round(float(last["Close"]), 2),
            "ema20": round(float(sig01["ema20"]), 2),
            "ema100": round(float(sig01["ema100"]), 2),
            "trend_up": bool(sig01["ema20"] > sig01["ema100"]),
            "mom126": (round(float(sig02["mom126"]), 3)
                       if pd.notna(sig02["mom126"]) else None),
            "dc_high55": round(float(sig03["dc_high55"]), 2),
            "dc_low20": round(float(sig03["dc_low20"]), 2),
            "rsi2": round(float(sig04["rsi2"]), 1),
            "sma100": round(float(sig04["sma100"]), 2),
            "ml_prob": (round(float(ml_last.iloc[-1]), 3)
                        if len(ml_last) else None),
        }
    # z-score cặp WTI/Brent
    ydf = data_loader.load_or_download("USOIL")
    xdf = data_loader.load_or_download("UKOIL")
    pr = prepare_pairs(ydf, xdf, "USOIL", "UKOIL")
    z = pr["z"].dropna()
    out["USOIL-UKOIL"] = {"z": round(float(z.iloc[-1]), 2),
                          "beta": round(float(pr.attrs["beta"]), 3),
                          "last_date": str(z.index[-1].date())}
    return out


def _status_text(p: dict) -> str:
    if p["n_trades"] == 0 and abs(p["return_pct"]) < 0.005:
        return "Đứng ngoài (tiền mặt)"
    return "Có lệnh trong kỳ"


def main():
    papers = _load_papers()
    signals = _current_signals()
    now = datetime.now(timezone.utc).astimezone()
    gen_at = now.strftime("%d/%m/%Y %H:%M (giờ địa phương)")

    rows = ""
    for p in sorted(papers, key=lambda x: x.get("key", "")):
        dd = 0.0
        if p.get("daily_report"):
            eq = pd.Series([d["equity_usd"] for d in p["daily_report"]])
            dd = float((eq / eq.cummax() - 1).min() * 100)
        last = p["trades"][-1] if p.get("trades") else None
        last_txt = ("—" if last is None else
                    f"{last['entry_date']} → {last['exit_date']}: "
                    f"{last['pnl_net_usd']:,.0f} USD ({last['exit_reason']})")
        rows += (f"<tr><td>{p.get('key', p['method'])}</td>"
                 f"<td>{_status_text(p)}</td>"
                 f"<td>{p['final_equity_usd']:,.0f}</td>"
                 f"<td>{p['return_pct']:+.2f}%</td>"
                 f"<td>{dd:.2f}%</td>"
                 f"<td>{p['n_trades']}</td>"
                 f"<td>{last_txt}</td></tr>\n")

    sig_html = ""
    for m, s in signals.items():
        if m == "USOIL-UKOIL":
            sig_html += (f"<h3>Cặp WTI/Brent (QM-05)</h3><p>z-score spread: "
                         f"<b>{s['z']}</b> (vào khi |z| &gt; 2; beta "
                         f"{s['beta']}); dữ liệu tới {s['last_date']}.</p>")
            continue
        sig_html += f"""<h3>{m} (tới {s['last_date']}, đóng cửa {s['close']})</h3>
<ul>
<li>QM-01: EMA20 {s['ema20']} vs EMA100 {s['ema100']} → {'XU HƯỚNG TĂNG' if s['trend_up'] else 'xu hướng giảm / đứng ngoài'}</li>
<li>QM-02: momentum 126 phiên {s['mom126']}</li>
<li>QM-03: Donchian H55 {s['dc_high55']} / L20 {s['dc_low20']} (vào khi Close &gt; H55)</li>
<li>QM-04: RSI(2) {s['rsi2']} (vào khi &lt; 10 và Close &gt; SMA100 {s['sma100']})</li>
<li>QM-06 ML: P(lãi) {s['ml_prob']} (ngưỡng 0,55)</li>
</ul>"""

    trades_html = ""
    for p in sorted(papers, key=lambda x: x.get("key", "")):
        if not p.get("trades"):
            continue
        trs = "".join(
            f"<tr><td>{t['entry_date']}</td><td>{t['exit_date']}</td>"
            f"<td>{t.get('market', '')}</td>"
            f"<td>{t.get('entry_price', '')}</td><td>{t.get('exit_price', '')}</td>"
            f"<td>{t['pnl_net_usd']:,.0f}</td><td>{t['exit_reason']}</td>"
            f"<td>{t['hold_days']}</td></tr>"
            for t in p["trades"])
        trades_html += (f"<h3>{p.get('key', p['method'])}</h3>"
                        f"<table><tr><th>Vào</th><th>Ra</th><th>Mã</th>"
                        f"<th>Giá vào</th><th>Giá ra</th><th>P/L ròng (USD)</th>"
                        f"<th>Lý do ra</th><th>Giữ (ngày)</th></tr>{trs}</table>")

    # Cảnh báo
    warnings = []
    for p in papers:
        if p.get("daily_report"):
            eq = pd.Series([d["equity_usd"] for d in p["daily_report"]])
            dd = float((eq / eq.cummax() - 1).min() * 100)
            if dd <= -10:
                warnings.append(f"{p.get('key', p['method'])}: drawdown "
                                f"{dd:.1f}% trong 30 ngày (vượt ngưỡng -10%).")
    warnings.append("Out-of-sample 2026: hầu hết phương pháp đơn tài sản âm "
                    "hoặc gần 0 (xem REPORT.md v3 §6) — hệ thống là công cụ "
                    "quản trị rủi ro, không phải máy sinh lợi nhuận.")
    warnings.append("Cửa sổ paper 28/10–27/11/2026 là đợt giảm đồng loạt "
                    "(vàng -10,2%, dầu -19,2%, BTC -26,3%): danh mục rổ "
                    "QM-02 mất -19,5% vì momentum crash sau kỳ chốt cuối "
                    "tháng — đúng điểm yếu TCU đã cảnh báo.")
    warn_html = "<ul>" + "".join(f"<li>{w}</li>" for w in warnings) + "</ul>"

    html = f"""<!DOCTYPE html>
<html lang="vi"><head><meta charset="utf-8">
<title>Dashboard paper-trading — AI Trading Bot v3</title>
<style>body{{font-family:system-ui,sans-serif;max-width:1000px;margin:24px auto;padding:0 16px;color:#222}}
table{{border-collapse:collapse;width:100%;margin:12px 0}}th,td{{border:1px solid #ccc;padding:6px 8px;text-align:left;font-size:14px}}
th{{background:#f0f0f0}}h1{{font-size:22px}}h2{{border-bottom:2px solid #444;padding-bottom:4px}}
.warn{{background:#fff3cd;border:1px solid #e0a800;padding:12px;border-radius:6px}}
footer{{color:#666;font-size:13px;margin-top:24px}}</style></head>
<body>
<h1>Dashboard paper-trading — AI Trading Bot (v3)</h1>
<p>Cập nhật: {gen_at} · Vốn demo: 100.000 USD · Phí 1x · Dữ liệu tới 27–28/11/2026</p>
<h2>1. Tổng quan 30 ngày gần nhất</h2>
<table><tr><th>Phương pháp × Thị trường</th><th>Trạng thái</th>
<th>Vốn hiện tại (USD)</th><th>Return 30 ngày</th><th>Drawdown</th>
<th>Số lệnh</th><th>Lệnh gần nhất</th></tr>
{rows}</table>
<h2>2. Tín hiệu hiện tại</h2>
{sig_html}
<h2>3. Nhật ký lệnh 30 ngày</h2>
{trades_html or '<p>Không có lệnh nào trong 30 ngày.</p>'}
<h2>4. Cảnh báo</h2>
<div class="warn">{warn_html}</div>
<footer>Chỉ paper-trading (mô phỏng). Không phải lời khuyên đầu tư; kết quả
quá khứ không đảm bảo tương lai. Báo cáo đầy đủ: REPORT.md (bản v3) trong
cùng repo. Dashboard sinh bởi scripts/make_dashboard.py — chạy lại sau mỗi
lần chạy scripts/run_paper.py.</footer>
</body></html>"""

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "dashboard.html").write_text(html, encoding="utf-8")
    print(f"Đã sinh {OUT_DIR / 'dashboard.html'} "
          f"({len(papers)} phương pháp x thị trường)")


if __name__ == "__main__":
    main()
