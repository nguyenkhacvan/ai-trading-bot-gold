"""Chạy backtest v3: phương pháp đơn tài sản trên cả 3 thị trường.

Chạy:  .venv/bin/python -m scripts.run_backtest
Kết quả: in ra màn hình + lưu reports/backtest_results.json

Phạm vi v3 (xem REPORT v3):
- QM-01, QM-02 (bản 1 tài sản — giữ lại để đối chiếu với bản rổ),
  QM-03, QM-06 (bản 1 tài sản + ML) trên từng thị trường XAUUSD / USOIL /
  BTCUSD (dữ liệu cache data/, tải mới nhất tới 27-28/11/2026).
- QM-04 trên cả 3 thị trường (khôi phục ở v3; trạng thái giữ/loại theo
  từng thị trường xem REPORT v3 §2).
- QM-05 (cặp) KHÔNG chạy ở đây — xem scripts/run_pairs.py.
- QM-02/QM-06 bản rổ 3 tài sản KHÔNG chạy ở đây — xem
  scripts/run_portfolio.py.
- Phí 1x và 2x (QM-03: 10/20 bp; còn lại: 8/16 bp) + trượt giá 2 bp.
- Benchmark: mua-và-giữ từng thị trường cùng kỳ.
- Walk-forward theo từng năm 2021-2026.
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
MARKETS = ["XAUUSD", "USOIL", "BTCUSD"]


def _fee_pair(method: str):
    if method == "QM-03":
        return config.FEE_BPS_QM03_1X, config.FEE_BPS_QM03_2X
    return config.FEE_BPS_1X, config.FEE_BPS_2X


def run_single_asset(df, market, method, prep_fn, fee_1x, fee_2x, results,
                     **prep_kw):
    """Backtest 1 phương pháp trên 1 thị trường: toàn kỳ + WF, phí 1x/2x."""
    dpy = config.MARKETS[market]["days_per_year"]
    cs = config.MARKETS[market]["contract_size"]
    sig = prep_fn(df, days_per_year=dpy, **prep_kw)
    for fee_bps, label in [(fee_1x, "1x"), (fee_2x, "2x")]:
        full = run_backtest(sig, method, label, fee_bps,
                            contract_size=cs, market_key=market)
        results.append(summarize(full, label, "full", market=market))
        print(f"  {method}@{market} phí {label}: {full.n_trades} lệnh, "
              f"return {full.total_return*100:.1f}%, Sharpe {full.sharpe:.2f}, "
              f"MaxDD {full.max_drawdown*100:.1f}%")
        for year in TEST_YEARS:
            window = sig[sig.index.year == year]
            if len(window) < 20:
                continue
            wf = run_backtest(window, method, label, fee_bps,
                              contract_size=cs, market_key=market)
            results.append(summarize(wf, label, f"WF-{year}", market=market))
    return sig


def main():
    data = {m: data_loader.load_or_download(m) for m in MARKETS}
    results = []
    for market, df in data.items():
        bh = buy_and_hold(df)
        print(f"{market}: {len(df)} nến {df.index.min().date()} -> "
              f"{df.index.max().date()} | B&H return {bh['total_return']*100:.1f}%, "
              f"MaxDD {bh['max_drawdown']*100:.1f}%, Sharpe {bh['sharpe']:.2f}")
        results.append({"method": "BUY-HOLD", "fee": "-", "window": "full",
                        "market": market,
                        "start": str(bh["start"].date()),
                        "end": str(bh["end"].date()),
                        "initial_equity": config.INITIAL_EQUITY,
                        "final_equity": round(10000 * (1 + bh["total_return"]), 2),
                        "total_return_pct": round(bh["total_return"] * 100, 2),
                        "cagr_pct": round(bh["cagr"] * 100, 2),
                        "max_drawdown_pct": round(bh["max_drawdown"] * 100, 2),
                        "sharpe": round(bh["sharpe"], 2), "win_rate_pct": None,
                        "profit_factor": None, "n_trades": 1, "n_wins": None,
                        "n_losses": None, "avg_win_usd": None,
                        "avg_loss_usd": None, "avg_hold_days": None,
                        "kill_switch_trips": 0})

    for market, df in data.items():
        print(f"\n===== {market} =====")
        print("== QM-01: EMA 20/100 + Vol Targeting ==")
        run_single_asset(df, market, "QM-01", strategies.qm01_trend_ema,
                         config.FEE_BPS_1X, config.FEE_BPS_2X, results)
        print("== QM-02: TSMOM (bản 1 tài sản, để đối chiếu với bản rổ) ==")
        run_single_asset(df, market, "QM-02", strategies.qm02_tsmom,
                         config.FEE_BPS_1X, config.FEE_BPS_2X, results)
        print("== QM-03: Donchian 55/20 ==")
        run_single_asset(df, market, "QM-03", strategies.qm03_donchian,
                         config.FEE_BPS_QM03_1X, config.FEE_BPS_QM03_2X, results)
        print("== QM-04: RSI(2) lọc SMA100 (khôi phục v3) ==")
        run_single_asset(df, market, "QM-04", strategies.qm04_rsi2,
                         config.FEE_BPS_1X, config.FEE_BPS_2X, results)
        print("== QM-06: Risk Parity + ML (bản 1 tài sản) ==")
        ml_prob = expanding_window_probs(df["Close"])
        print(f"  ML prob: {ml_prob.notna().sum()} phiên có dự báo")
        sig06 = strategies.qm06_risk_parity_ml(
            df, ml_prob,
            days_per_year=config.MARKETS[market]["days_per_year"])
        cs = config.MARKETS[market]["contract_size"]
        for fee_bps, label in [(config.FEE_BPS_1X, "1x"),
                               (config.FEE_BPS_2X, "2x")]:
            r = run_backtest(sig06, "QM-06", label, fee_bps,
                             contract_size=cs, market_key=market)
            results.append(summarize(r, label, "full", market=market))
            print(f"  QM-06 (có ML) phí {label}: {r.n_trades} lệnh, "
                  f"return {r.total_return*100:.1f}%, Sharpe {r.sharpe:.2f}, "
                  f"MaxDD {r.max_drawdown*100:.1f}%")
            for year in TEST_YEARS:
                window = sig06[sig06.index.year == year]
                if len(window) < 20:
                    continue
                wf = run_backtest(window, "QM-06", label, fee_bps,
                                  contract_size=cs, market_key=market)
                results.append(summarize(wf, label, f"WF-{year}",
                                         market=market))
        sig06_nom = strategies.qm06_risk_parity_ml(
            df, None,
            days_per_year=config.MARKETS[market]["days_per_year"])
        for fee_bps, label in [(config.FEE_BPS_1X, "1x"),
                               (config.FEE_BPS_2X, "2x")]:
            r = run_backtest(sig06_nom, "QM-06-noML", label, fee_bps,
                             contract_size=cs, market_key=market)
            results.append(summarize(r, label, "full", market=market))
            print(f"  QM-06 (không ML) phí {label}: {r.n_trades} lệnh, "
                  f"return {r.total_return*100:.1f}%, Sharpe {r.sharpe:.2f}")

    REPORTS.mkdir(parents=True, exist_ok=True)
    with open(REPORTS / "backtest_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"\nĐã lưu {len(results)} dòng kết quả vào reports/backtest_results.json")


if __name__ == "__main__":
    main()
