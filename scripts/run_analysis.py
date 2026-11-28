"""Phân tích kiểm chứng v2 — toàn diện hơn, tập trung vào các giới hạn.

Chạy:  .venv/bin/python -m scripts.run_analysis
Kết quả: reports/analysis_results.json (+ in tóm tắt ra màn hình)

Chỉ chạy 4 phương pháp đang hoạt động (QM-01, QM-02, QM-03, QM-06).
QM-04/QM-05 đã bị loại, KHÔNG xuất hiện ở đây.

Các mục phân tích:
  A. Quét vốn: backtest toàn kỳ ở 10.000 / 25.000 / 60.000 / 100.000 USD,
     phí 1x và 2x.
  B. Ngưỡng vốn tối thiểu từng phương pháp từng năm (giải tích + kiểm
     chứng bằng backtest thật).
  C. Walk-forward theo từng năm 2021–2026 ở vốn 100.000 USD.
  D. Out-of-sample thật: năm 2026 giữ riêng hoàn toàn (mọi phân tích
     độ nhạy chỉ dùng dữ liệu tới 2025); đánh giá cấu hình gốc trên 2026.
  E. Độ nhạy tham số (một tham số đổi một lần, biên độ hẹp) trên dữ liệu
     2021–2025 — báo cáo mức ổn định, KHÔNG chọn tham số tốt nhất.
  F. Độ nhạy trượt giá: 0 / 5 / 10 USD/oz, toàn kỳ, vốn 100.000 USD.
  G. Monte Carlo: xáo trộn thứ tự lệnh 1.000 lần (permutation +
     bootstrap), báo cáo phân vị thay vì một con số.
  H. Stress test: cửa sổ vàng điều chỉnh mạnh cuối 2026 (đỉnh Close cao
     nhất từ 01/10/2026 tới đáy Low thấp nhất sau đó).
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import config, data_loader, strategies
from src.analysis import (find_correction_window, min_capital_by_year,
                          monte_carlo, summarize)
from src.backtest import buy_and_hold, run_backtest
from src.ml_filter import expanding_window_probs

REPORTS = Path(__file__).resolve().parent.parent / "reports"
YEARS = [2021, 2022, 2023, 2024, 2025, 2026]
OOS_YEAR = 2026
SENS_END_YEAR = 2025  # phân tích độ nhạy chỉ dùng dữ liệu tới 2025


def _fee_pair(method: str):
    if method == "QM-03":
        return config.FEE_BPS_QM03_1X, config.FEE_BPS_QM03_2X
    return config.FEE_BPS_1X, config.FEE_BPS_2X


def main():
    gold = data_loader.load_or_download("XAUUSD")
    print(f"Vàng: {len(gold)} nến {gold.index.min().date()} -> "
          f"{gold.index.max().date()}")
    ml_prob = expanding_window_probs(gold["Close"])

    sigs = {
        "QM-01": strategies.qm01_trend_ema(gold),
        "QM-02": strategies.qm02_tsmom(gold),
        "QM-03": strategies.qm03_donchian(gold),
        "QM-06": strategies.qm06_risk_parity_ml(gold, ml_prob),
    }
    out = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "data": {"symbol": "GC=F", "start": str(gold.index.min().date()),
                 "end": str(gold.index.max().date()), "n_bars": len(gold)},
        "note": ("Mọi phân tích độ nhạy (mục E) chỉ dùng dữ liệu tới 2025; "
                 "năm 2026 là out-of-sample hoàn toàn (mục D)."),
    }

    # ------------------------------------------------ A. Quét vốn toàn kỳ
    print("\n== A. Quét vốn toàn kỳ ==")
    sweep = []
    full_trades = {}
    for method, sig in sigs.items():
        fee_1x, fee_2x = _fee_pair(method)
        for equity in config.CAPITAL_LEVELS:
            for fee_bps, label in [(fee_1x, "1x"), (fee_2x, "2x")]:
                r = run_backtest(sig, method, label, fee_bps,
                                 initial_equity=float(equity))
                sweep.append(summarize(r, label, "full"))
                if equity == 100_000 and label == "1x":
                    full_trades[method] = [t.pnl_net for t in r.trades]
                print(f"  {method} vốn {equity:>7,.0f} phí {label}: "
                      f"{r.n_trades} lệnh, return {r.total_return*100:.1f}%, "
                      f"Sharpe {r.sharpe:.2f}, MaxDD {r.max_drawdown*100:.1f}%")
    out["capital_sweep"] = sweep

    # --------------------------------------- B. Ngưỡng vốn tối thiểu / năm
    print("\n== B. Ngưỡng vốn tối thiểu từng năm ==")
    min_cap = {}
    for method, sig in sigs.items():
        fee_1x, _ = _fee_pair(method)
        rows = min_capital_by_year(sig, method, fee_1x, YEARS)
        min_cap[method] = rows
        for row in rows:
            print(f"  {method} {row['year']}: {row['n_signals']} tín hiệu, "
                  f"min giải tích {row['analytic_min_usd']}, "
                  f"median {row['analytic_median_usd']}, "
                  f"đã kiểm chứng {row['verified_min_usd']}")
    out["min_capital_by_year"] = min_cap

    # --------------------------------- C. Walk-forward ở vốn 100.000 USD
    print("\n== C. Walk-forward 2021-2026 @ 100.000 USD ==")
    wf = []
    for method, sig in sigs.items():
        fee_1x, fee_2x = _fee_pair(method)
        for fee_bps, label in [(fee_1x, "1x"), (fee_2x, "2x")]:
            for year in YEARS:
                window = sig[sig.index.year == year]
                if len(window) < 20:
                    continue
                r = run_backtest(window, method, label, fee_bps,
                                 initial_equity=100_000.0)
                wf.append(summarize(r, label, f"WF-{year}"))
                print(f"  {method} WF-{year} phí {label}: {r.n_trades} lệnh, "
                      f"return {r.total_return*100:.1f}%, "
                      f"Sharpe {r.sharpe:.2f}")
    out["walk_forward_100k"] = wf

    # --------------------------------------- D. Out-of-sample: năm 2026
    print("\n== D. Out-of-sample 2026 (cấu hình gốc, vốn 100.000 USD) ==")
    oos = {"in_sample": {}, "oos_2026": {}}
    for method, sig in sigs.items():
        fee_1x, fee_2x = _fee_pair(method)
        for fee_bps, label in [(fee_1x, "1x"), (fee_2x, "2x")]:
            r_is = run_backtest(sig[sig.index.year <= SENS_END_YEAR],
                                method, label, fee_bps,
                                initial_equity=100_000.0)
            r_oos = run_backtest(sig[sig.index.year == OOS_YEAR],
                                 method, label, fee_bps,
                                 initial_equity=100_000.0)
            oos["in_sample"].setdefault(method, []).append(
                summarize(r_is, label, "in-sample-2021-2025"))
            oos["oos_2026"].setdefault(method, []).append(
                summarize(r_oos, label, "OOS-2026"))
            print(f"  {method} phí {label}: IS 2021-25 {r_is.n_trades} lệnh, "
                  f"return {r_is.total_return*100:.1f}%, Sharpe {r_is.sharpe:.2f} "
                  f"| OOS 2026 {r_oos.n_trades} lệnh, "
                  f"return {r_oos.total_return*100:.1f}%, Sharpe {r_oos.sharpe:.2f}")
    out["oos"] = oos

    # --------------------------------------- E. Độ nhạy tham số (<= 2025)
    print("\n== E. Độ nhạy tham số (dữ liệu 2021-2025, vốn 100.000 USD) ==")
    sens_data = gold[gold.index.year <= SENS_END_YEAR]
    sens = {}

    def _run_sens(method, sig_fn, variants, fee_bps):
        rows = []
        base = run_backtest(sig_fn(), method, "1x", fee_bps,
                            initial_equity=100_000.0)
        rows.append(summarize(base, "1x", "sensitivity-base",
                              variant="base"))
        for name, kw in variants:
            sig = sig_fn(**kw)
            r = run_backtest(sig, method, "1x", fee_bps,
                             initial_equity=100_000.0)
            rows.append(summarize(r, "1x", "sensitivity", variant=name))
            print(f"  {method} {name}: {r.n_trades} lệnh, "
                  f"return {r.total_return*100:.1f}%, Sharpe {r.sharpe:.2f}, "
                  f"MaxDD {r.max_drawdown*100:.1f}%")
        return rows

    sens["QM-01"] = _run_sens(
        "QM-01",
        lambda **kw: strategies.qm01_trend_ema(sens_data, **kw),
        [("ema_fast=15", {"ema_fast": 15}),
         ("ema_fast=25", {"ema_fast": 25}),
         ("ema_slow=80", {"ema_slow": 80}),
         ("ema_slow=120", {"ema_slow": 120}),
         ("target_vol=10%", {"target_vol": 0.10}),
         ("target_vol=15%", {"target_vol": 0.15}),
         ("sl_mult=2.0", {"sl_mult": 2.0}),
         ("sl_mult=3.0", {"sl_mult": 3.0})],
        config.FEE_BPS_1X)
    sens["QM-02"] = _run_sens(
        "QM-02",
        lambda **kw: strategies.qm02_tsmom(sens_data, **kw),
        [("lookback=90", {"lookback": 90}),
         ("lookback=180", {"lookback": 180})],
        config.FEE_BPS_1X)
    sens["QM-03"] = _run_sens(
        "QM-03",
        lambda **kw: strategies.qm03_donchian(sens_data, **kw),
        [("dc_high=40", {"dc_high": 40}),
         ("dc_high=70", {"dc_high": 70}),
         ("dc_low=15", {"dc_low": 15}),
         ("dc_low=25", {"dc_low": 25}),
         ("sl_mult=1.5", {"sl_mult": 1.5}),
         ("sl_mult=2.5", {"sl_mult": 2.5})],
        config.FEE_BPS_QM03_1X)
    ml_prob_sens = expanding_window_probs(sens_data["Close"])
    sens["QM-06"] = _run_sens(
        "QM-06",
        lambda **kw: strategies.qm06_risk_parity_ml(
            sens_data, ml_prob_sens, **kw),
        [("ml_threshold=0.50", {"ml_threshold": 0.50}),
         ("ml_threshold=0.60", {"ml_threshold": 0.60})],
        config.FEE_BPS_1X)
    out["sensitivity_2021_2025"] = sens

    # --------------------------------------- F. Độ nhạy trượt giá
    print("\n== F. Độ nhạy trượt giá (toàn kỳ, vốn 100.000 USD, phí 1x) ==")
    slip = []
    for method, sig in sigs.items():
        fee_1x, _ = _fee_pair(method)
        for slip_usd in (0.0, 5.0, 10.0):
            r = run_backtest(sig, method, "1x", fee_1x,
                             initial_equity=100_000.0,
                             slippage_usd=slip_usd)
            slip.append(summarize(r, "1x", "full",
                                  slippage_usd=slip_usd))
            print(f"  {method} trượt {slip_usd:.0f} USD/oz: {r.n_trades} lệnh, "
                  f"return {r.total_return*100:.1f}%, Sharpe {r.sharpe:.2f}")
    out["slippage_sensitivity"] = slip

    # ------------------------------------------------- G. Monte Carlo
    print("\n== G. Monte Carlo (1.000 lần, lệnh toàn kỳ @ 100k phí 1x) ==")
    mc = {}
    for method, pnls in full_trades.items():
        mc[method] = monte_carlo(pnls, 100_000.0, n_iter=1000, seed=42)
        b = mc[method]["bootstrap"]
        print(f"  {method}: {mc[method]['n_trades']} lệnh, "
              f"bootstrap return p5/p50/p95 = "
              f"{b['final_return']['p5']*100:.1f}% / "
              f"{b['final_return']['p50']*100:.1f}% / "
              f"{b['final_return']['p95']*100:.1f}%, "
              f"P(return<0) = {b['p_return_negative']:.2f}")
    out["monte_carlo"] = mc

    # ------------------------------------------------- H. Stress test
    print("\n== H. Stress test: điều chỉnh cuối 2026 ==")
    window = find_correction_window(gold)
    print(f"  Cửa sổ: {window['start']} -> {window['end']}, "
          f"đỉnh {window['peak_close_usd']:.0f} -> đáy {window['trough_low_usd']:.0f} "
          f"({window['decline_pct']}%, {window['n_bars']} nến)")
    stress = {"window": window, "results": []}
    bh_win = buy_and_hold(gold.loc[window["start"]:window["end"]])
    stress["results"].append({
        "method": "BUY-HOLD", "fee": "-", "window": "stress",
        "start": window["start"], "end": window["end"],
        "total_return_pct": round(bh_win["total_return"] * 100, 2),
        "max_drawdown_pct": round(bh_win["max_drawdown"] * 100, 2),
        "n_trades": 1})
    for method, sig in sigs.items():
        fee_1x, _ = _fee_pair(method)
        w = sig.loc[window["start"]:window["end"]]
        r = run_backtest(w, method, "1x", fee_1x, initial_equity=100_000.0)
        stress["results"].append(summarize(r, "1x", "stress"))
        print(f"  {method}: {r.n_trades} lệnh, return {r.total_return*100:.1f}%, "
              f"MaxDD {r.max_drawdown*100:.1f}%, "
              f"kill switch {r.kill_switch_trips} lần")
    out["stress_test"] = stress

    REPORTS.mkdir(parents=True, exist_ok=True)
    with open(REPORTS / "analysis_results.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("\nĐã lưu reports/analysis_results.json")


if __name__ == "__main__":
    main()
