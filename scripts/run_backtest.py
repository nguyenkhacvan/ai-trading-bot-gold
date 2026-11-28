"""Chạy backtest đầy đủ cho 4 phương pháp đang chạy trên vàng XAUUSD.

Chạy:  .venv/bin/python -m scripts.run_backtest
Kết quả: in ra màn hình + lưu reports/backtest_results.json

Khung kiểm chứng (theo TCU):
- Backtest toàn bộ dữ liệu (tham số lấy từ đặc tả TCU, KHÔNG tối ưu trên
  dữ liệu) + walk-forward theo từng năm kiểm chứng (2021–2026).
- Phí 1x và 2x (QM-03: 10/20 bp; các phương pháp khác: 8/16 bp) + trượt
  giá 2 bp mỗi chiều.
- Benchmark: mua-và-giữ vàng cùng kỳ.
- QM-04/QM-05 đã bị loại, KHÔNG chạy ở đây (xem src/eliminated/README.md).
"""

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import config, data_loader, strategies
from src.analysis import summarize
from src.backtest import buy_and_hold, run_backtest
from src.ml_filter import expanding_window_probs

REPORTS = Path(__file__).resolve().parent.parent / "reports"
TEST_YEARS = [2021, 2022, 2023, 2024, 2025, 2026]


def run_single_asset(gold, method, prep_fn, fee_1x, fee_2x, results, **prep_kw):
    """Backtest 1 phương pháp: toàn kỳ + walk-forward, phí 1x và 2x."""
    sig = prep_fn(gold, **prep_kw)
    for fee_bps, label in [(fee_1x, "1x"), (fee_2x, "2x")]:
        full = run_backtest(sig, method, label, fee_bps)
        results.append(summarize(full, label, "full"))
        print(f"  {method} phí {label}: {full.n_trades} lệnh, "
              f"return {full.total_return*100:.1f}%, Sharpe {full.sharpe:.2f}, "
              f"MaxDD {full.max_drawdown*100:.1f}%")
        for year in TEST_YEARS:
            window = sig[sig.index.year == year]
            if len(window) < 20:
                continue
            wf = run_backtest(window, method, label, fee_bps)
            results.append(summarize(wf, label, f"WF-{year}"))
            print(f"    WF-{year}: {wf.n_trades} lệnh, "
                  f"return {wf.total_return*100:.1f}%, Sharpe {wf.sharpe:.2f}, "
                  f"MaxDD {wf.max_drawdown*100:.1f}%")
    return sig


def main():
    gold = data_loader.load_or_download("XAUUSD")
    print(f"Vàng: {len(gold)} nến {gold.index.min().date()} -> {gold.index.max().date()}")
    bh = buy_and_hold(gold)
    print(f"Benchmark mua-và-giữ vàng: return {bh['total_return']*100:.1f}%, "
          f"CAGR {bh['cagr']*100:.1f}%, MaxDD {bh['max_drawdown']*100:.1f}%, "
          f"Sharpe {bh['sharpe']:.2f}")

    results = []
    results.append({"method": "BUY-HOLD", "fee": "-", "window": "full",
                    "start": str(bh["start"].date()), "end": str(bh["end"].date()),
                    "initial_equity": config.INITIAL_EQUITY,
                    "final_equity": round(10000 * (1 + bh["total_return"]), 2),
                    "total_return_pct": round(bh["total_return"] * 100, 2),
                    "cagr_pct": round(bh["cagr"] * 100, 2),
                    "max_drawdown_pct": round(bh["max_drawdown"] * 100, 2),
                    "sharpe": round(bh["sharpe"], 2), "win_rate_pct": None,
                    "profit_factor": None, "n_trades": 1, "n_wins": None,
                    "n_losses": None, "avg_win_usd": None, "avg_loss_usd": None,
                    "avg_hold_days": None, "kill_switch_trips": 0})

    print("\n== QM-01: EMA 20/100 + Vol Targeting ==")
    sig01 = run_single_asset(gold, "QM-01", strategies.qm01_trend_ema,
                             config.FEE_BPS_1X, config.FEE_BPS_2X, results)

    print("\n== QM-01 @ rủi ro 0,5% (phí 1x, toàn kỳ) ==")
    sig01_low = sig01.copy()
    sig01_low["risk_pct"] = config.RISK_PCT_LOW
    r = run_backtest(sig01_low, "QM-01-0.5pct", "1x", config.FEE_BPS_1X)
    results.append(summarize(r, "1x", "full-0.5pct"))
    print(f"  QM-01 0,5%: {r.n_trades} lệnh, return {r.total_return*100:.1f}%, "
          f"Sharpe {r.sharpe:.2f}, MaxDD {r.max_drawdown*100:.1f}%")

    print("\n== QM-02: TSMOM Inverse-Vol (bản 1 tài sản) ==")
    run_single_asset(gold, "QM-02", strategies.qm02_tsmom,
                     config.FEE_BPS_1X, config.FEE_BPS_2X, results)

    print("\n== QM-03: Donchian 55/20 ==")
    run_single_asset(gold, "QM-03", strategies.qm03_donchian,
                     config.FEE_BPS_QM03_1X, config.FEE_BPS_QM03_2X, results)

    print("\n== QM-06: Risk Parity + ML Meta-Labelling ==")
    ml_prob = expanding_window_probs(gold["Close"])
    print(f"  ML prob: {ml_prob.notna().sum()} phiên có dự báo "
          f"({ml_prob.index.min().date()} -> {ml_prob.index.max().date()})")
    sig06 = strategies.qm06_risk_parity_ml(gold, ml_prob)
    for fee_bps, label in [(config.FEE_BPS_1X, "1x"), (config.FEE_BPS_2X, "2x")]:
        r = run_backtest(sig06, "QM-06", label, fee_bps)
        results.append(summarize(r, label, "full"))
        print(f"  QM-06 (có ML) phí {label}: {r.n_trades} lệnh, "
              f"return {r.total_return*100:.1f}%, Sharpe {r.sharpe:.2f}, "
              f"MaxDD {r.max_drawdown*100:.1f}%")
        for year in TEST_YEARS:
            window = sig06[sig06.index.year == year]
            if len(window) < 20:
                continue
            wf = run_backtest(window, "QM-06", label, fee_bps)
            results.append(summarize(wf, label, f"WF-{year}"))
    # Ablation: QM-06 không ML (= QM-01 + halve_on_dd)
    sig06_nom = strategies.qm06_risk_parity_ml(gold, None)
    for fee_bps, label in [(config.FEE_BPS_1X, "1x"), (config.FEE_BPS_2X, "2x")]:
        r = run_backtest(sig06_nom, "QM-06-noML", label, fee_bps)
        results.append(summarize(r, label, "full"))
        print(f"  QM-06 (không ML) phí {label}: {r.n_trades} lệnh, "
              f"return {r.total_return*100:.1f}%, Sharpe {r.sharpe:.2f}")

    REPORTS.mkdir(parents=True, exist_ok=True)
    with open(REPORTS / "backtest_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"\nĐã lưu {len(results)} dòng kết quả vào reports/backtest_results.json")


if __name__ == "__main__":
    main()
