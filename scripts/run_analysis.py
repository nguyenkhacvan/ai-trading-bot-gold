"""Phân tích kiểm chứng v3 — toàn diện, đa thị trường.

Chạy:  .venv/bin/python -m scripts.run_analysis
Kết quả: reports/analysis_results.json (+ in tóm tắt ra màn hình)

Các mục (vốn 100.000 USD trừ khi ghi khác):
  A. Quét vốn: backtest toàn kỳ ở 10.000 / 25.000 / 60.000 / 100.000 USD,
     phí 1x và 2x, từng phương pháp đơn tài sản x từng thị trường.
  B. Ngưỡng vốn tối thiểu từng phương pháp x từng thị trường x từng năm
     (giải tích + kiểm chứng bằng backtest thật).
  C. Walk-forward theo từng năm 2021-2026 ở vốn 100.000 USD.
  D. Out-of-sample thật: năm 2026 giữ riêng (độ nhạy chỉ dùng <= 2025).
  E. Độ nhạy tham số (một tham số đổi một lần, biên độ hẹp) trên dữ liệu
     2021-2025 — báo cáo mức ổn định, KHÔNG chọn tham số tốt nhất.
  F. Độ nhạy trượt giá: vàng 0/5/10 USD/oz (kiểu v2) + tất cả thị trường
     theo bps 0/2/14/28 (14/28 bp ≈ 5/10 USD/oz ở giá vàng ~3.600 USD).
  G. Monte Carlo: 1.000 lần (permutation + bootstrap) trên lệnh thật.
  H. Stress test: cửa sổ giảm sâu nhất đo từ dữ liệu từng thị trường
     (vàng cuối 2026, dầu 2022 + 2026, BTC bear 2021-2022 + 2025-2026).
  I. Swap/spread: 3 kịch bản low/mid/high (src/swap.py) + phí suy ra từ
     spread thật; báo cáo độ nhạy theo kịch bản.
  J. QM-03 tài khoản cent: lot tối thiểu 0,01 oz (trường hợp A) vs 1 oz
     (trường hợp B) — xem research-v3 §8.6.
  K. Vốn tối thiểu danh mục (lưới thô) cho QM-02 rổ + QM-06 RP.
  L. Tương quan lợi suất ngày giữa các phương pháp (đa dạng hoá?).
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import config, data_loader, strategies
from src.analysis import (measure_window, min_capital_by_year, monte_carlo,
                          required_equity, summarize)
from src.backtest import buy_and_hold, run_backtest
from src.ml_filter import expanding_window_probs
from src.portfolio import (align_market_data, equal_weight_benchmark,
                           qm02_basket_weights, qm06_rp_weights,
                           run_portfolio_backtest)
from src.swap import SWAP_SCENARIOS, fee_bps_from_spread

REPORTS = Path(__file__).resolve().parent.parent / "reports"
YEARS = [2021, 2022, 2023, 2024, 2025, 2026]
OOS_YEAR = 2026
SENS_END_YEAR = 2025
MARKETS = ["XAUUSD", "USOIL", "BTCUSD"]
SINGLE_METHODS = ["QM-01", "QM-02", "QM-03", "QM-04", "QM-06"]


def _fee_pair(method: str):
    if method == "QM-03":
        return config.FEE_BPS_QM03_1X, config.FEE_BPS_QM03_2X
    return config.FEE_BPS_1X, config.FEE_BPS_2X


def _prep(method: str, df, ml_prob=None):
    dpy = config.MARKETS[_prep.market]["days_per_year"]
    if method == "QM-01":
        return strategies.qm01_trend_ema(df, days_per_year=dpy)
    if method == "QM-02":
        return strategies.qm02_tsmom(df, days_per_year=dpy)
    if method == "QM-03":
        return strategies.qm03_donchian(df, days_per_year=dpy)
    if method == "QM-04":
        return strategies.qm04_rsi2(df, days_per_year=dpy)
    if method == "QM-06":
        return strategies.qm06_risk_parity_ml(df, ml_prob, days_per_year=dpy)
    raise ValueError(method)


_prep.market = "XAUUSD"


def main():
    data = {m: data_loader.load_or_download(m) for m in MARKETS}
    ml_probs = {m: expanding_window_probs(data[m]["Close"]) for m in MARKETS}
    sigs = {}
    for m in MARKETS:
        _prep.market = m
        sigs[m] = {method: _prep(method, data[m],
                                 ml_probs[m] if method == "QM-06" else None)
                   for method in SINGLE_METHODS}
    out = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "data": {m: {"start": str(data[m].index.min().date()),
                     "end": str(data[m].index.max().date()),
                     "n_bars": len(data[m])} for m in MARKETS},
        "note": ("Mọi phân tích độ nhạy (mục E) chỉ dùng dữ liệu tới 2025; "
                 "năm 2026 là out-of-sample hoàn toàn (mục D)."),
    }

    # ------------------------------------------------ A. Quét vốn toàn kỳ
    print("\n== A. Quét vốn toàn kỳ ==")
    sweep, full_trades = [], {}
    for m in MARKETS:
        cs = config.MARKETS[m]["contract_size"]
        for method, sig in sigs[m].items():
            fee_1x, fee_2x = _fee_pair(method)
            for equity in config.CAPITAL_LEVELS:
                for fee_bps, label in [(fee_1x, "1x"), (fee_2x, "2x")]:
                    r = run_backtest(sig, method, label, fee_bps,
                                     initial_equity=float(equity),
                                     contract_size=cs, market_key=m)
                    sweep.append(summarize(r, label, "full", market=m))
                    if equity == 100_000 and label == "1x":
                        full_trades[(m, method)] = [t.pnl_net for t in r.trades]
            r100 = [s for s in sweep if s["method"] == method
                    and s["market"] == m and s["initial_equity"] == 100000
                    and s["fee"] == "1x"][-1]
            print(f"  {method}@{m} 100k 1x: {r100['n_trades']} lệnh, "
                  f"return {r100['total_return_pct']:.1f}%, "
                  f"Sharpe {r100['sharpe']:.2f}")
    out["capital_sweep"] = sweep

    # --------------------------------------- B. Ngưỡng vốn tối thiểu / năm
    print("\n== B. Ngưỡng vốn tối thiểu từng năm ==")
    min_cap = {}
    for m in MARKETS:
        cs = config.MARKETS[m]["contract_size"]
        for method, sig in sigs[m].items():
            fee_1x, _ = _fee_pair(method)
            rows = min_capital_by_year(sig, method, fee_1x, YEARS,
                                       contract_size=cs)
            min_cap[f"{method}@{m}"] = rows
            print(f"  {method}@{m} 2026: min {rows[-1]['analytic_min_usd']}, "
                  f"median {rows[-1]['analytic_median_usd']}, "
                  f"đã kiểm chứng {rows[-1]['verified_min_usd']}")
    out["min_capital_by_year"] = min_cap

    # --------------------------------- C. Walk-forward ở vốn 100.000 USD
    print("\n== C. Walk-forward 2021-2026 @ 100.000 USD ==")
    wf = []
    for m in MARKETS:
        cs = config.MARKETS[m]["contract_size"]
        for method, sig in sigs[m].items():
            fee_1x, fee_2x = _fee_pair(method)
            for fee_bps, label in [(fee_1x, "1x"), (fee_2x, "2x")]:
                for year in YEARS:
                    window = sig[sig.index.year == year]
                    if len(window) < 20:
                        continue
                    r = run_backtest(window, method, label, fee_bps,
                                     initial_equity=100_000.0,
                                     contract_size=cs, market_key=m)
                    wf.append(summarize(r, label, f"WF-{year}", market=m))
    out["walk_forward_100k"] = wf
    print(f"  {len(wf)} dòng WF")

    # --------------------------------------- D. Out-of-sample: năm 2026
    print("\n== D. Out-of-sample 2026 (cấu hình gốc, vốn 100.000 USD) ==")
    oos = {"in_sample": {}, "oos_2026": {}}
    for m in MARKETS:
        cs = config.MARKETS[m]["contract_size"]
        for method, sig in sigs[m].items():
            fee_1x, fee_2x = _fee_pair(method)
            for fee_bps, label in [(fee_1x, "1x"), (fee_2x, "2x")]:
                r_is = run_backtest(sig[sig.index.year <= SENS_END_YEAR],
                                    method, label, fee_bps,
                                    initial_equity=100_000.0,
                                    contract_size=cs, market_key=m)
                r_oos = run_backtest(sig[sig.index.year == OOS_YEAR],
                                     method, label, fee_bps,
                                     initial_equity=100_000.0,
                                     contract_size=cs, market_key=m)
                key = f"{method}@{m}"
                oos["in_sample"].setdefault(key, []).append(
                    summarize(r_is, label, "in-sample-2021-2025", market=m))
                oos["oos_2026"].setdefault(key, []).append(
                    summarize(r_oos, label, "OOS-2026", market=m))
                print(f"  {key} phí {label}: IS {r_is.n_trades} lệnh, "
                      f"{r_is.total_return*100:.1f}% | OOS {r_oos.n_trades} lệnh, "
                      f"{r_oos.total_return*100:.1f}%")
    out["oos"] = oos

    # --------------------------------------- E. Độ nhạy tham số (<= 2025)
    print("\n== E. Độ nhạy tham số (dữ liệu 2021-2025, vốn 100.000 USD) ==")
    sens = {}
    for m in MARKETS:
        cs = config.MARKETS[m]["contract_size"]
        dpy = config.MARKETS[m]["days_per_year"]
        sens_data = data[m][data[m].index.year <= SENS_END_YEAR]
        _prep.market = m

        def _run_sens(method, sig_fn, variants, fee_bps):
            rows = []
            base = run_backtest(sig_fn(), method, "1x", fee_bps,
                                initial_equity=100_000.0, contract_size=cs,
                                market_key=m)
            rows.append(summarize(base, "1x", "sensitivity-base",
                                  variant="base", market=m))
            for name, kw in variants:
                sig = sig_fn(**kw)
                r = run_backtest(sig, method, "1x", fee_bps,
                                 initial_equity=100_000.0, contract_size=cs,
                                 market_key=m)
                rows.append(summarize(r, "1x", "sensitivity", variant=name,
                                      market=m))
            return rows

        sens[f"QM-01@{m}"] = _run_sens(
            "QM-01",
            lambda **kw: strategies.qm01_trend_ema(
                sens_data, days_per_year=dpy, **kw),
            [("ema_fast=15", {"ema_fast": 15}),
             ("ema_fast=25", {"ema_fast": 25}),
             ("ema_slow=80", {"ema_slow": 80}),
             ("ema_slow=120", {"ema_slow": 120}),
             ("target_vol=10%", {"target_vol": 0.10}),
             ("target_vol=15%", {"target_vol": 0.15}),
             ("sl_mult=2.0", {"sl_mult": 2.0}),
             ("sl_mult=3.0", {"sl_mult": 3.0})],
            config.FEE_BPS_1X)
        sens[f"QM-02@{m}"] = _run_sens(
            "QM-02",
            lambda **kw: strategies.qm02_tsmom(
                sens_data, days_per_year=dpy, **kw),
            [("lookback=90", {"lookback": 90}),
             ("lookback=180", {"lookback": 180})],
            config.FEE_BPS_1X)
        sens[f"QM-03@{m}"] = _run_sens(
            "QM-03",
            lambda **kw: strategies.qm03_donchian(
                sens_data, days_per_year=dpy, **kw),
            [("dc_high=40", {"dc_high": 40}),
             ("dc_high=70", {"dc_high": 70}),
             ("dc_low=15", {"dc_low": 15}),
             ("dc_low=25", {"dc_low": 25}),
             ("sl_mult=1.5", {"sl_mult": 1.5}),
             ("sl_mult=2.5", {"sl_mult": 2.5})],
            config.FEE_BPS_QM03_1X)
        ml_prob_sens = expanding_window_probs(sens_data["Close"])
        sens[f"QM-06@{m}"] = _run_sens(
            "QM-06",
            lambda **kw: strategies.qm06_risk_parity_ml(
                sens_data, ml_prob_sens, days_per_year=dpy, **kw),
            [("ml_threshold=0.50", {"ml_threshold": 0.50}),
             ("ml_threshold=0.60", {"ml_threshold": 0.60})],
            config.FEE_BPS_1X)
        print(f"  xong độ nhạy {m}")
    out["sensitivity_2021_2025"] = sens

    # --------------------------------------- F. Độ nhạy trượt giá
    print("\n== F. Độ nhạy trượt giá (toàn kỳ, vốn 100.000 USD, phí 1x) ==")
    slip = []
    for m in MARKETS:
        cs = config.MARKETS[m]["contract_size"]
        for method, sig in sigs[m].items():
            fee_1x, _ = _fee_pair(method)
            for slip_bps in (0.0, 2.0, 14.0, 28.0):
                r = run_backtest(sig, method, "1x", fee_1x,
                                 initial_equity=100_000.0, contract_size=cs,
                                 market_key=m, slippage_bps=slip_bps)
                slip.append(summarize(r, "1x", "full", market=m,
                                      slippage_bps=slip_bps))
            if m == "XAUUSD":
                for slip_usd in (0.0, 5.0, 10.0):
                    r = run_backtest(sig, method, "1x", fee_1x,
                                     initial_equity=100_000.0,
                                     contract_size=cs, market_key=m,
                                     slippage_usd=slip_usd)
                    slip.append(summarize(r, "1x", "full", market=m,
                                          slippage_usd=slip_usd))
    out["slippage_sensitivity"] = slip
    print(f"  {len(slip)} dòng trượt giá")

    # ------------------------------------------------- G. Monte Carlo
    print("\n== G. Monte Carlo (1.000 lần, lệnh toàn kỳ @ 100k phí 1x) ==")
    mc = {}
    for key, pnls in full_trades.items():
        mc[f"{key[1]}@{key[0]}"] = monte_carlo(pnls, 100_000.0, n_iter=1000,
                                               seed=42)
    out["monte_carlo"] = mc
    print(f"  {len(mc)} phương pháp x thị trường")

    # --------------------------------------- H. Stress test: cửa sổ giảm mạnh
    # đo từ dữ liệu (research-v3 §6.4 — các cửa sổ tra cứu web được đo lại)
    print("\n== H. Stress test: cửa sổ giảm mạnh đo từ dữ liệu ==")
    stress = {"windows": {}, "results": []}
    stress_windows = {
        # (thị trường, nhãn, start, end) — cửa sổ đề xuất, đo lại từ dữ liệu
        ("XAUUSD", "gold-worst-2026"): ("2026-01-01", "2026-11-27"),
        ("XAUUSD", "gold-2026-oct-nov"): ("2026-10-01", "2026-11-27"),
        ("USOIL", "oil-2022-jun-sep"): ("2022-06-01", "2022-09-30"),
        ("USOIL", "oil-2026-may-jul"): ("2026-05-01", "2026-07-31"),
        ("BTCUSD", "btc-bear-2021-2022"): ("2021-11-01", "2022-11-30"),
        ("BTCUSD", "btc-2025-2026"): ("2025-10-01", "2026-07-31"),
    }
    for (m, label), (start, end) in stress_windows.items():
        w = measure_window(data[m], start, end)
        stress["windows"][f"{m}:{label}"] = w
        print(f"  {m} {label}: {w['start']} -> {w['end']}, "
              f"{w['peak_close']} -> {w['trough_low']} "
              f"({w['decline_pct']}%, {w['n_bars']} nến)")
        bh_win = buy_and_hold(data[m].loc[w["start"]:w["end"]])
        stress["results"].append({
            "method": "BUY-HOLD", "fee": "-", "window": label,
            "market": m, "start": w["start"], "end": w["end"],
            "total_return_pct": round(bh_win["total_return"] * 100, 2),
            "max_drawdown_pct": round(bh_win["max_drawdown"] * 100, 2),
            "n_trades": 1})
        cs = config.MARKETS[m]["contract_size"]
        for method, sig in sigs[m].items():
            fee_1x, _ = _fee_pair(method)
            sw = sig.loc[w["start"]:w["end"]]
            if len(sw) < 5:
                continue
            r = run_backtest(sw, method, "1x", fee_1x,
                             initial_equity=100_000.0, contract_size=cs,
                             market_key=m)
            stress["results"].append(
                summarize(r, "1x", label, market=m))
    # Stress danh mục: QM-02 rổ + QM-06 RP trong cửa sổ BTC bear 2021-2022
    al = align_market_data({k: data[k] for k in MARKETS})
    w02 = qm02_basket_weights(al)
    wrp = qm06_rp_weights(al)
    ew = equal_weight_benchmark(al["XAUUSD"].index, MARKETS)
    for tag, w in [("QM-02-basket", w02), ("QM-06-RP-only", wrp),
                   ("EW-1/3", ew)]:
        kw = {"halve_on_dd": True} if tag != "EW-1/3" else {}
        sub_al = {k: al[k].loc["2021-11-08":"2022-11-21"] for k in al}
        sub_w = w.loc["2021-11-08":"2022-11-21"]
        r = run_portfolio_backtest(sub_al, sub_w, tag, fee_bps=8.0,
                                   initial_equity=100_000.0, **kw)
        stress["results"].append({
            "method": tag, "fee": "1x", "window": "btc-bear-2021-2022",
            "market": "BASKET", "start": "2021-11-08", "end": "2022-11-21",
            "total_return_pct": round(r["total_return"] * 100, 2),
            "max_drawdown_pct": round(r["max_drawdown"] * 100, 2),
            "n_trades": r["n_trades"],
            "kill_switch_trips": r["kill_switch_trips"]})
    out["stress_test"] = stress

    # ------------------------------------------------- I. Swap / spread
    print("\n== I. Swap/spread 3 kịch bản (vốn 100.000 USD, phí 1x) ==")
    swap_res = []
    for m in MARKETS:
        cs = config.MARKETS[m]["contract_size"]
        last_price = float(data[m]["Close"].iloc[-1])
        for scenario in ["low", "mid", "high"]:
            spread_fee = fee_bps_from_spread(m, scenario, last_price)
            swap_res.append({"market": m, "scenario": scenario,
                             "spread_usd": SWAP_SCENARIOS[m][scenario]["spread"],
                             "fee_bps_from_spread": round(spread_fee, 2)})
        for method, sig in sigs[m].items():
            fee_1x, _ = _fee_pair(method)
            for scenario in ["low", "mid", "high"]:
                r = run_backtest(sig, method, "1x", fee_1x,
                                 initial_equity=100_000.0, contract_size=cs,
                                 market_key=m, swap_scenario=scenario)
                swap_res.append(summarize(
                    r, "1x", f"swap-{scenario}", market=m))
                print(f"  {method}@{m} swap-{scenario}: {r.n_trades} lệnh, "
                      f"return {r.total_return*100:.2f}%")
    out["swap_sensitivity"] = swap_res

    # ------------------------------------------------- J. QM-03 cent
    print("\n== J. QM-03 tài khoản cent (vàng) ==")
    cent = {}
    gold = data["XAUUSD"]
    sig03 = sigs["XAUUSD"]["QM-03"]
    # Trường hợp A: 0,01 lot cent = 0,01 oz -> min_lot = 0,0001 lot chuẩn
    for label, min_lot, fee_1x in [
            ("standard-1oz", 0.01, config.FEE_BPS_QM03_1X),
            ("cent-0.01oz", 0.0001, config.FEE_BPS_QM03_1X)]:
        r = run_backtest(sig03, "QM-03-cent", "1x", fee_1x,
                         initial_equity=10_000.0, contract_size=100.0,
                         min_lot=min_lot, market_key="XAUUSD")
        cent[label] = summarize(r, "1x", "full", market="XAUUSD",
                                min_lot=min_lot)
        print(f"  {label} @10k: {r.n_trades} lệnh, "
              f"return {r.total_return*100:.2f}%")
    # Vốn tối thiểu giải tích trường hợp A (min/median 2026)
    reqs_a = []
    for i in range(1, len(sig03)):
        prev = sig03.iloc[i - 1]
        if not bool(prev.get("enter", False)):
            continue
        if sig03.index[i].year != 2026:
            continue
        reqs_a.append(required_equity(
            entry=float(sig03.iloc[i]["Open"]),
            sl_dist=float(prev["sl_dist"]),
            risk_pct=float(prev["risk_pct"]),
            vol_factor=float(prev["vol_factor"]),
            contract_size=100.0, min_lot=0.0001))
    reqs_a = [v for v in reqs_a if np.isfinite(v)]
    cent["analytic_2026_case_A"] = {
        "min_usd": round(min(reqs_a), 2) if reqs_a else None,
        "median_usd": round(float(np.median(reqs_a)), 2) if reqs_a else None,
        "n_signals": len(reqs_a)}
    # Trường hợp A với phí cent = 1,5 x phí standard QM-03 (GIẢ ĐỊNH,
    # research-v3 §8.6.3: spread tài khoản cent = spread standard x 1,5)
    fee_cent = config.FEE_BPS_QM03_1X * 1.5  # 15 bp/chiều
    r = run_backtest(sig03, "QM-03-cent", "spread-x1.5", fee_cent,
                     initial_equity=1_000.0, contract_size=100.0,
                     min_lot=0.0001, market_key="XAUUSD")
    cent["cent-0.01oz-fee-x1.5-@1k"] = summarize(
        r, "spread-x1.5", "full", market="XAUUSD", min_lot=0.0001,
        fee_bps_assumed=round(fee_cent, 2))
    print(f"  cent-0.01oz phí x1.5 @1k: {r.n_trades} lệnh, "
          f"return {r.total_return*100:.2f}%")
    out["qm03_cent"] = cent

    # --------------------------------- K. Vốn tối thiểu danh mục (lưới thô)
    print("\n== K. Vốn tối thiểu danh mục (lưới thô) ==")
    port_min = {}
    for tag, w in [("QM-02-basket", w02), ("QM-06-RP-only", wrp)]:
        kw = {"halve_on_dd": True}
        found = None
        for eq in [10_000, 25_000, 50_000, 100_000, 150_000, 200_000, 300_000]:
            r = run_portfolio_backtest(al, w, tag, fee_bps=8.0,
                                       initial_equity=float(eq), **kw)
            if r["n_trades"] >= 1:
                found = eq
                break
        port_min[tag] = {"first_equity_with_trades_usd": found,
                         "note": "lưới thô, chỉ kiểm tra có >= 1 lệnh toàn kỳ"}
        print(f"  {tag}: vốn đầu tiên có lệnh = {found}")
    out["portfolio_min_capital"] = port_min

    # --------------------------------- L. Tương quan giữa phương pháp
    print("\n== L. Tương quan lợi suất ngày giữa các phương pháp ==")
    corr = {}
    for m in MARKETS:
        cs = config.MARKETS[m]["contract_size"]
        curves = {}
        for method, sig in sigs[m].items():
            fee_1x, _ = _fee_pair(method)
            r = run_backtest(sig, method, "1x", fee_1x,
                             initial_equity=100_000.0, contract_size=cs,
                             market_key=m)
            curves[method] = r.equity_curve.pct_change()
        df_corr = pd.DataFrame(curves).corr()
        corr[m] = {a: {b: round(float(df_corr.loc[a, b]), 2)
                       for b in df_corr.columns} for a in df_corr.index}
        print(f"  {m}: corr QM-01/QM-06 = {corr[m]['QM-01']['QM-06']}, "
              f"QM-01/QM-03 = {corr[m]['QM-01']['QM-03']}")
    out["method_correlation"] = corr

    REPORTS.mkdir(parents=True, exist_ok=True)
    with open(REPORTS / "analysis_results.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("\nĐã lưu reports/analysis_results.json")


if __name__ == "__main__":
    main()
