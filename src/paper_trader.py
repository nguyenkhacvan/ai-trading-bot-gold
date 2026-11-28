"""Paper-trading: mô phỏng chạy tiếp trên dữ liệu mới nhất.

Chế độ này KHÔNG gửi lệnh thật — nó chỉ chạy lại engine backtest trên
cửa sổ 30 ngày gần nhất (với chỉ báo đã warm-up từ toàn bộ lịch sử) và
ghi nhật ký lệnh ra JSON + báo cáo ngày. Dùng để xem hệ thống sẽ làm gì
"hôm nay" nếu chạy live trên tài khoản demo.
"""

import json
from pathlib import Path

import pandas as pd

from . import config


def paper_run(result, method: str, out_dir: Path, tag: str | None = None,
              market: str | None = None) -> dict:
    """Ghi nhật ký lệnh + báo cáo ngày từ một BacktestResult (hoặc dict QM-05).

    tag: hậu tố tên file (ví dụ "XAUUSD" -> paper_QM-01_XAUUSD.json).
    Trả về dict tóm tắt để in ra màn hình / đưa vào REPORT.md.
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    trades = result.trades if hasattr(result, "trades") else result["trades"]
    curve = (result.equity_curve if hasattr(result, "equity_curve")
             else result["equity_curve"])
    final_equity = float(curve.iloc[-1])
    initial = float(curve.iloc[0])

    trade_log = []
    for t in trades:
        if isinstance(t, dict):
            trade_log.append({
                "entry_date": str(t["entry_date"].date()),
                "exit_date": str(t["exit_date"].date()),
                "direction": t.get("direction", "long"),
                "market": t.get("market"),
                "entry_price": round(float(t.get("entry_price", 0) or 0), 2),
                "exit_price": round(float(t.get("exit_price", 0) or 0), 2),
                "pnl_net_usd": round(float(t["pnl_net"]), 2),
                "exit_reason": t.get("exit_reason", ""),
                "hold_days": int(t["hold_days"]),
            })
        else:
            trade_log.append({
                "entry_date": str(t.entry_date.date()),
                "exit_date": str(t.exit_date.date()),
                "direction": "long",
                "entry_price": round(t.entry_price, 2),
                "exit_price": round(t.exit_price, 2),
                "lots": t.lots,
                "pnl_net_usd": round(t.pnl_net, 2),
                "exit_reason": t.exit_reason,
                "hold_days": t.hold_days,
            })

    daily = pd.DataFrame({
        "date": curve.index.strftime("%Y-%m-%d"),
        "equity_usd": curve.round(2).values,
        "daily_return_pct": (curve.pct_change().fillna(0) * 100).round(3).values,
    })
    summary = {
        "method": method,
        "market": market,
        "window_start": str(curve.index[0].date()),
        "window_end": str(curve.index[-1].date()),
        "n_days": len(curve),
        "initial_equity_usd": round(initial, 2),
        "final_equity_usd": round(final_equity, 2),
        "return_pct": round((final_equity / initial - 1) * 100, 2),
        "n_trades": len(trade_log),
        "trades": trade_log,
        "daily_report": daily.to_dict(orient="records"),
    }
    fname = f"paper_{method}_{tag}.json" if tag else f"paper_{method}.json"
    with open(out_dir / fname, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    return summary
