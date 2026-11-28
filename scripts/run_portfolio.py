"""Chạy QM-02 rổ 3 tài sản + QM-06 Risk Parity 3 tài sản (v3).

Chạy:  .venv/bin/python -m scripts.run_portfolio
Kết quả: in ra màn hình + lưu reports/portfolio_results.json

- QM-02 rổ: trọng số ∝ 1/σ, momentum 126 phiên, chốt cuối tháng;
  benchmark chia đều 1/3; điều kiện khai tử: WF Sharpe < benchmark 1/3
  (sau phí 2x + swap) hoặc vượt chuẩn > 15/20 chuỗi ngẫu nhiên.
- QM-06: Risk Parity (Ledoit-Wolf) + lớp 1 QM-01 hoặc QM-02, có/không ML;
  benchmark Equal Weight + bản không ML (ablation); điều kiện khai tử:
  ML chính xác cao bất thường trên random-walk, hoặc WF kém hơn bản
  không ML.
- Chạy phí 1x/2x, vốn 100.000 USD (và 10.000 USD để đối chiếu), kèm
  kịch bản swap mid (xem src/swap.py) cho QM-02.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import config, data_loader, strategies
from src.ml_filter import expanding_window_probs
from src.portfolio import (align_market_data, equal_weight_benchmark,
                           qm02_basket_weights, qm06_rp_weights,
                           run_portfolio_backtest)

REPORTS = Path(__file__).resolve().parent.parent / "reports"
YEARS = [2021, 2022, 2023, 2024, 2025, 2026]
MARKETS = ["XAUUSD", "USOIL", "BTCUSD"]


def _row(res: dict, fee_label: str, window: str, **extra) -> dict:
    pf = res["profit_factor"]
    row = {
        "method": res["method"], "fee": fee_label, "window": window,
        "start": str(res["start"].date()), "end": str(res["end"].date()),
        "initial_equity": round(float(res["initial_equity"]), 2),
        "final_equity": round(float(res["final_equity"]), 2),
        "total_return_pct": round(float(res["total_return"]) * 100, 2),
        "cagr_pct": round(float(res["cagr"]) * 100, 2),
        "max_drawdown_pct": round(float(res["max_drawdown"]) * 100, 2),
        "sharpe": round(float(res["sharpe"]), 2),
        "win_rate_pct": round(float(res["win_rate"]) * 100, 1),
        "profit_factor": (round(float(pf), 2)
                          if pf is not None and abs(float(pf)) != float("inf")
                          else None),
        "n_trades": int(res["n_trades"]),
        "n_wins": int(res["n_wins"]), "n_losses": int(res["n_losses"]),
        "avg_win_usd": round(float(res["avg_win"]), 2),
        "avg_loss_usd": round(float(res["avg_loss"]), 2),
        "avg_hold_days": round(float(res["avg_hold_days"]), 1),
        "kill_switch_trips": int(res["kill_switch_trips"]),
    }
    row.update(extra)
    return row


def _run_full_wf(aligned, weights, method, results, fee_1x=8.0, fee_2x=16.0,
                 equity=100_000.0, **kw):
    for fee_bps, label in [(fee_1x, "1x"), (fee_2x, "2x")]:
        r = run_portfolio_backtest(aligned, weights, method, fee_bps=fee_bps,
                                   initial_equity=float(equity), **kw)
        results.append(_row(r, label, "full"))
        print(f"  {method} phí {label}: {r['n_trades']} lệnh, "
              f"return {r['total_return']*100:.1f}%, Sharpe {r['sharpe']:.2f}, "
              f"MaxDD {r['max_drawdown']*100:.1f}%, KS {r['kill_switch_trips']}")
        for year in YEARS:
            idx = aligned["XAUUSD"].index
            mask = (idx.year == year)
            if mask.sum() < 20:
                continue
            sub_al = {m: aligned[m][mask] for m in aligned}
            sub_w = weights[mask]
            rw = run_portfolio_backtest(sub_al, sub_w, method,
                                        fee_bps=fee_bps,
                                        initial_equity=float(equity), **kw)
            results.append(_row(rw, label, f"WF-{year}"))
    return results


def _random_walk_test(aligned, n_series=20, seed=7):
    """QM-02 vượt EW trên bao nhiêu / 20 chuỗi ngẫu nhiên? Khai tử nếu > 15.
    Mỗi chuỗi: 3 random-walk với vol ngày khớp vol thật từng tài sản."""
    rng = np.random.default_rng(seed)
    idx = aligned["XAUUSD"].index
    vols = {m: float(aligned[m]["Close"].pct_change().std()) for m in aligned}
    starts = {m: float(aligned[m]["Close"].iloc[0]) for m in aligned}
    wins = 0
    sharpes = []
    for s in range(n_series):
        fake = {}
        for m in aligned:
            steps = rng.normal(0, vols[m], len(idx))
            close = starts[m] * np.exp(np.cumsum(steps))
            fake[m] = pd.DataFrame({"Open": close, "High": close * 1.005,
                                    "Low": close * 0.995, "Close": close},
                                   index=idx)
        w02 = qm02_basket_weights(fake)
        ew = equal_weight_benchmark(idx, list(fake.keys()))
        r02 = run_portfolio_backtest(fake, w02, "QM-02-rw", fee_bps=8.0,
                                     initial_equity=100_000.0, halve_on_dd=True)
        rew = run_portfolio_backtest(fake, ew, "EW-rw", fee_bps=8.0,
                                     initial_equity=100_000.0)
        sharpes.append((round(r02["sharpe"], 2), round(rew["sharpe"], 2)))
        if r02["sharpe"] > rew["sharpe"]:
            wins += 1
    print(f"  Random-walk: QM-02 vượt EW trên {wins}/20 chuỗi "
          f"(khai tử nếu > 15)")
    return {"n_series": n_series, "qm02_beats_ew": wins,
            "sharpe_pairs": sharpes}


def main():
    dfs = {m: data_loader.load_or_download(m) for m in MARKETS}
    al = align_market_data(dfs)
    idx = al["XAUUSD"].index
    print(f"Rổ 3 tài sản: {len(idx)} phiên {idx.min().date()} -> {idx.max().date()}")
    out = {"generated_at": datetime.now(timezone.utc).isoformat(),
           "results": []}
    results = out["results"]

    # --- QM-02 rổ + benchmark 1/3
    print("\n== QM-02 rổ 3 tài sản (TSMOM Inverse-Vol) ==")
    w02 = qm02_basket_weights(al)
    _run_full_wf(al, w02, "QM-02-basket", results, halve_on_dd=True)
    print("== Benchmark chia đều 1/3 ==")
    ew = equal_weight_benchmark(idx, MARKETS)
    _run_full_wf(al, ew, "EW-1/3", results)
    print("== QM-02 rổ + swap mid ==")
    r = run_portfolio_backtest(al, w02, "QM-02-basket-swap-mid", fee_bps=8.0,
                               initial_equity=100_000.0, halve_on_dd=True,
                               swap_scenario="mid")
    results.append(_row(r, "1x+swap-mid", "full"))
    print(f"  QM-02 basket + swap mid: {r['n_trades']} lệnh, "
          f"return {r['total_return']*100:.1f}%, Sharpe {r['sharpe']:.2f}")

    # --- QM-06 Risk Parity: lớp 1 QM-01 / QM-02, có / không ML
    print("\n== QM-06 Risk Parity 3 tài sản ==")
    wrp = qm06_rp_weights(al)
    mask_qm01 = pd.DataFrame({
        m: strategies.qm01_trend_ema(
            al[m], days_per_year=config.MARKETS[m]["days_per_year"])["enter"]
        for m in al})
    mask_qm02 = (w02.ffill() > 0).fillna(False)
    ml = {m: expanding_window_probs(al[m]["Close"]) for m in al}
    for layer, mask in [("QM-01", mask_qm01), ("QM-02", mask_qm02)]:
        for ml_on in [False, True]:
            tag = f"QM-06-RP-L1-{layer}-ML{int(ml_on)}"
            kw = {"layer1_mask": mask, "halve_on_dd": True}
            if ml_on:
                kw["ml_probs"] = ml
            print(f"-- {tag} --")
            _run_full_wf(al, wrp, tag, results, **kw)
    print("== QM-06 RP không lớp 1, không ML (chỉ phân bổ RP) ==")
    _run_full_wf(al, wrp, "QM-06-RP-only", results, halve_on_dd=True)

    # --- Test dữ liệu ngẫu nhiên cho QM-02
    print("\n== Test dữ liệu ngẫu nhiên (QM-02) ==")
    out["random_walk_qm02"] = _random_walk_test(al)

    REPORTS.mkdir(parents=True, exist_ok=True)
    with open(REPORTS / "portfolio_results.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"\nĐã lưu {len(results)} dòng kết quả vào reports/portfolio_results.json")


if __name__ == "__main__":
    main()
