"""Chạy paper-trading 30 ngày gần nhất cho 4 phương pháp đang chạy.

Chạy:  .venv/bin/python -m scripts.run_paper
Kết quả: reports/paper_<METHOD>.json (nhật ký lệnh + báo cáo ngày).

Mô phỏng: lấy 30 ngày lịch gần nhất, chỉ báo warm-up từ toàn bộ lịch sử,
vốn demo 100.000 USD (đủ lớn để vào được lệnh vàng ở giá 2026 — xem
REPORT.md mục ngưỡng vốn), phí 1x. KHÔNG gửi lệnh thật.
QM-04/QM-05 đã bị loại, KHÔNG chạy ở đây (xem src/eliminated/README.md).
"""

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import config, data_loader, strategies
from src.backtest import run_backtest
from src.ml_filter import expanding_window_probs
from src.paper_trader import paper_run

REPORTS = Path(__file__).resolve().parent.parent / "reports"
WINDOW_DAYS = 30


def main():
    gold = data_loader.load_or_download("XAUUSD")
    cutoff = gold.index.max() - pd.Timedelta(days=WINDOW_DAYS)
    print(f"Cửa sổ paper: {cutoff.date()} -> {gold.index.max().date()}, "
          f"vốn {config.PAPER_EQUITY:,.0f} USD")

    summaries = {}

    def run_one(method, sig, fee_bps):
        window = sig[sig.index >= cutoff]
        res = run_backtest(window, method, "1x", fee_bps,
                           initial_equity=config.PAPER_EQUITY)
        summaries[method] = paper_run(res, method, REPORTS)
        print(f"  {method}: {len(summaries[method]['trades'])} lệnh, "
              f"return {summaries[method]['return_pct']:.2f}%")

    print("== Paper QM-01 ==")
    run_one("QM-01", strategies.qm01_trend_ema(gold), config.FEE_BPS_1X)
    print("== Paper QM-02 ==")
    run_one("QM-02", strategies.qm02_tsmom(gold), config.FEE_BPS_1X)
    print("== Paper QM-03 ==")
    run_one("QM-03", strategies.qm03_donchian(gold), config.FEE_BPS_QM03_1X)

    print("== Paper QM-06 ==")
    ml_prob = expanding_window_probs(gold["Close"])
    sig06 = strategies.qm06_risk_parity_ml(gold, ml_prob)
    run_one("QM-06", sig06, config.FEE_BPS_1X)

    with open(REPORTS / "paper_summary.json", "w", encoding="utf-8") as f:
        json.dump(summaries, f, ensure_ascii=False, indent=2)
    print("Đã lưu reports/paper_*.json")


if __name__ == "__main__":
    main()
