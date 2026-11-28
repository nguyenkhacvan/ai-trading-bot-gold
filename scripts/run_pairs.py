"""Chạy QM-05 trên cả 3 cặp (v3).

Chạy:  .venv/bin/python -m scripts.run_pairs
Kết quả: in ra màn hình + lưu reports/pairs_results.json

Mỗi cặp: kiểm định đồng tích hợp (beta/ADF/half-life trên 60% đầu),
ADF ngoài mẫu theo từng năm + gộp 2023-2026, backtest phí 1x/2x ở vốn
10.000 và 100.000 USD. Điều kiện khai tử TCU: ADF p ngoài mẫu > 0,10
hoặc half-life > 60 ngày -> loại cặp đó.
Quy ước chân: Y = mã đầu trong tên cặp, X = mã thứ hai.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.tsa.stattools import adfuller

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import config, data_loader
from src.analysis import summarize
from src.eliminated.pairs_qm05 import estimate_beta
from src.pairs import adf_by_year, prepare_pairs, run_pairs_backtest

REPORTS = Path(__file__).resolve().parent.parent / "reports"
YEARS = [2023, 2024, 2025, 2026]


def main():
    keys = ["XAUUSD", "XAGUSD", "USOIL", "UKOIL", "BTCUSD", "ETHUSD"]
    data = {k: data_loader.load_or_download(k) for k in keys}
    out = {"generated_at": datetime.now(timezone.utc).isoformat(),
           "pairs": {}}

    for pair, (yk, xk) in config.PAIRS.items():
        print(f"\n===== Cặp {pair} ({yk}/{xk}) =====")
        pr = prepare_pairs(data[yk], data[xk], yk, xk)
        beta, hl, adf_p = pr.attrs["beta"], pr.attrs["half_life"], pr.attrs["adf_p"]
        print(f"  Toàn kỳ: n={len(pr)}, beta={beta:.3f}, ADF train p={adf_p:.4f}, "
              f"half-life={hl:.1f} ngày")
        yearly = adf_by_year(pr, YEARS)
        for row in yearly:
            print(f"  OOS {row['year']}: beta={row['beta']}, "
                  f"ADF p={row['adf_p_oos']}, half-life(train)={row['half_life_train']}")
        # ADF gộp ngoài mẫu 2023-2026 (beta ước trên 60% dữ liệu tới 2022)
        train = pr[pr.index <= "2022-12-31"]
        n_train = int(len(train) * config.PAIRS_BETA_TRAIN_FRAC)
        est = estimate_beta(np.log(train["y_close"].iloc[:n_train]),
                            np.log(train["x_close"].iloc[:n_train]))
        oos = pr[pr.index >= "2023-01-01"]
        spread_oos = (np.log(oos["y_close"]) - est["beta"] * np.log(oos["x_close"])
                      - est["alpha"])
        pooled_p = float(adfuller(spread_oos.dropna(), autolag="AIC")[1])
        print(f"  ADF gộp OOS 2023-2026: p={pooled_p:.4f} "
              f"(beta train={est['beta']:.3f})")

        bt = []
        for equity in [10_000, 100_000]:
            for fee_bps, label in [(config.FEE_BPS_1X, "1x"),
                                   (config.FEE_BPS_2X, "2x")]:
                r = run_pairs_backtest(pr, fee_bps, initial_equity=float(equity),
                                       pair_name=f"QM-05-{pair}")
                row = summarize(r, label, "full", pair=pair)
                row["initial_equity"] = float(equity)
                bt.append(row)
                print(f"  vốn {equity:>7,.0f} phí {label}: {r['n_trades']} lệnh, "
                      f"return {r['total_return']*100:.2f}%, win {r['win_rate']*100:.0f}%, "
                      f"MaxDD {r['max_drawdown']*100:.2f}%")
        out["pairs"][pair] = {
            "y": yk, "x": xk, "n_bars": len(pr),
            "beta": round(float(beta), 3),
            "adf_p_train": round(float(adf_p), 4),
            "half_life_days": round(float(hl), 1) if np.isfinite(hl) else None,
            "adf_oos_by_year": yearly,
            "adf_pooled_oos_2023_2026": round(pooled_p, 4),
            "backtests": bt,
        }

    REPORTS.mkdir(parents=True, exist_ok=True)
    with open(REPORTS / "pairs_results.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("\nĐã lưu reports/pairs_results.json")


if __name__ == "__main__":
    main()
