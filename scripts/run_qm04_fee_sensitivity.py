"""Bảng độ nhạy phí QM-04 (RSI(2)) — v3.

Chạy:  .venv/bin/python -m scripts.run_qm04_fee_sensitivity
Kết quả: reports/qm04_fee_sensitivity.json

Điều kiện khai tử TCU cho QM-04: lợi nhuận kỳ vọng ròng âm ở phí 15 bp.
Chạy riêng từng thị trường (XAUUSD / USOIL / BTCUSD), phí 5/10/15/20 bp
mỗi chiều, vốn 10.000 và 100.000 USD, toàn kỳ 2021-2026.

Quy ước phí (giống bảng v2 trong src/eliminated/README.md): `fee_bps` là
phí mỗi chiều; engine cộng thêm trượt giá mặc định 2 bp mỗi chiều
(config.SLIPPAGE_BPS). Tức "phí 15 bp" = 15 bp phí + 2 bp trượt mỗi chiều.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import config, data_loader, strategies
from src.analysis import summarize
from src.backtest import run_backtest

REPORTS = Path(__file__).resolve().parent.parent / "reports"
MARKETS = ["XAUUSD", "USOIL", "BTCUSD"]
FEE_BPS_LIST = [5.0, 10.0, 15.0, 20.0]
EQUITIES = [10_000, 100_000]


def main():
    out = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "method": "QM-04",
        "note": ("Phí tính theo mỗi chiều (fee_bps) + trượt giá mặc định 2 bp "
                 "mỗi chiều. Điều kiện khai tử TCU: kỳ vọng ròng âm ở phí "
                 "15 bp. avg_net_per_trade_usd = P/L ròng trung bình/lệnh."),
        "rows": [],
    }
    for market in MARKETS:
        df = data_loader.load_or_download(market)
        dpy = config.MARKETS[market]["days_per_year"]
        cs = config.MARKETS[market]["contract_size"]
        sig = strategies.qm04_rsi2(df, days_per_year=dpy)
        for equity in EQUITIES:
            for fee_bps in FEE_BPS_LIST:
                res = run_backtest(sig, "QM-04", f"{fee_bps:g}bp", fee_bps,
                                   initial_equity=float(equity),
                                   contract_size=cs, market_key=market)
                row = summarize(res, f"{fee_bps:g}bp", "full", market=market)
                n = res.trades
                row["avg_net_per_trade_usd"] = (
                    sum(t.pnl_net for t in n) / len(n) if n else None
                )
                row["fee_bps_per_side"] = fee_bps
                row["slippage_bps_per_side"] = config.SLIPPAGE_BPS
                out["rows"].append(row)
                print(f"  QM-04@{market} eq={equity:.0f} phí {fee_bps:g}bp: "
                      f"{row['n_trades']} lệnh, return {row['total_return_pct']:.2f}%, "
                      f"TB/lệnh {row['avg_net_per_trade_usd']:+.2f} USD")
    (REPORTS / "qm04_fee_sensitivity.json").write_text(
        json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print("Đã ghi reports/qm04_fee_sensitivity.json")


if __name__ == "__main__":
    main()
