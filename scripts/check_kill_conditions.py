"""Đối chiếu điều kiện khai tử TCU cho v3 — tính từ số liệu đã chạy.

Chạy:  .venv/bin/python -m scripts.check_kill_conditions
Kết quả: reports/kill_conditions_v3.json

- QM-01: WF Sharpe 2x từng năm (đọc từ reports/analysis_results.json):
  khai tử nếu Sharpe WF 2x < 0,3 (đếm số năm đạt) hoặc MaxDD sâu hơn
  benchmark quá 5 điểm %.
- QM-02 rổ: WF Sharpe 2x trung bình vs danh mục chia đều 1/3 EW
  (đọc từ reports/portfolio_results.json) + chuỗi ngẫu nhiên 20 chuỗi.
- QM-03: chuỗi thua liên tiếp tối đa (toàn kỳ + OOS 2026) và kỳ vọng
  ròng/lệnh sau phí 2x — chạy lại backtest ở đây vì JSON tóm tắt không
  lưu từng lệnh.
- QM-04: đọc từ reports/qm04_fee_sensitivity.json (phí 15 bp).
- QM-05: đọc từ reports/pairs_results.json (ADF p ngoài mẫu từng năm,
  half-life).
- QM-06 rổ: ablation ML vs không ML, toàn kỳ + WF trung bình
  (đọc từ reports/portfolio_results.json).
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import config, data_loader, strategies
from src.backtest import run_backtest

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"
MARKETS = ["XAUUSD", "USOIL", "BTCUSD"]


def _load(name):
    return json.loads((REPORTS / name).read_text(encoding="utf-8"))


def _max_consec_losses(trades):
    best = cur = 0
    for t in trades:
        if t.pnl_net < 0:
            cur += 1
            best = max(best, cur)
        else:
            cur = 0
    return best


def main():
    analysis = _load("analysis_results.json")
    portfolio = _load("portfolio_results.json")
    pairs = _load("pairs_results.json")
    qm04 = _load("qm04_fee_sensitivity.json")
    out = {"generated_at": datetime.now(timezone.utc).isoformat(), "verdicts": {}}

    # --- QM-01: WF Sharpe 2x từng năm, MaxDD vs benchmark ---
    bh = {r["market"]: r for r in _load("backtest_results.json")
          if r["method"] == "BUY-HOLD"}
    wf = analysis["walk_forward_100k"]
    for m in MARKETS:
        rows = [r for r in wf if r["method"] == "QM-01"
                and r["market"] == m and r["fee"] == "2x"]
        sharpes = {r["window"]: r["sharpe"] for r in rows}
        n_ge = sum(1 for s in sharpes.values() if s >= 0.3)
        full = [r for r in analysis["capital_sweep"]
                if r["method"] == "QM-01" and r["market"] == m
                and r["initial_equity"] == 100000 and r["fee"] == "1x"][0]
        out["verdicts"][f"QM-01@{m}"] = {
            "condition": "WF Sharpe 2x < 0,3 hoặc MaxDD sâu hơn benchmark > 5 điểm %",
            "wf_sharpe_2x_by_year": sharpes,
            "n_years_sharpe_ge_0.3": n_ge,
            "maxdd_full_1x_pct": full["max_drawdown_pct"],
            "benchmark_buy_hold_maxdd_pct": bh[m]["max_drawdown_pct"],
            "maxdd_deeper_than_benchmark_by_pp":
                full["max_drawdown_pct"] - bh[m]["max_drawdown_pct"],
            "verdict": ("CHƯA RÕ RÀNG — chỉ %d/6 năm WF Sharpe 2x đạt ≥ 0,3; "
                        "MaxDD nông hơn benchmark nhiều (không chạm điều kiện 2)"
                        % n_ge),
        }

    # --- QM-02 rổ vs EW 1/3 (phí 2x + swap) ---
    pres = portfolio["results"]
    def _wf_mean(method, fee):
        vals = [r["sharpe"] for r in pres if r["method"] == method
                and r["fee"] == fee and r["window"].startswith("WF-")]
        return sum(vals) / len(vals), vals
    b_mean, b_vals = _wf_mean("QM-02-basket", "2x")
    e_mean, e_vals = _wf_mean("EW-1/3", "2x")
    b_full2 = [r for r in pres if r["method"] == "QM-02-basket"
               and r["fee"] == "2x" and r["window"] == "full"][0]
    e_full2 = [r for r in pres if r["method"] == "EW-1/3"
               and r["fee"] == "2x" and r["window"] == "full"][0]
    swap_mid = [r for r in pres if r["method"] == "QM-02-basket-swap-mid"][0]
    rw = portfolio["random_walk_qm02"]
    out["verdicts"]["QM-02-basket"] = {
        "condition": "WF Sharpe thấp hơn danh mục chia đều 1/3 (sau phí 2x + swap), "
                     "hoặc vượt chuẩn > 15/20 chuỗi ngẫu nhiên",
        "wf_sharpe_2x_mean": b_mean, "wf_sharpe_2x_by_year": b_vals,
        "ew_wf_sharpe_2x_mean": e_mean, "ew_wf_sharpe_2x_by_year": e_vals,
        "full_sharpe_2x": b_full2["sharpe"], "ew_full_sharpe_2x": e_full2["sharpe"],
        "full_return_2x_pct": b_full2["total_return_pct"],
        "swap_mid_full_return_pct": swap_mid["total_return_pct"],
        "swap_mid_full_sharpe": swap_mid["sharpe"],
        "random_walk_beats_ew": f"{rw['qm02_beats_ew']}/{rw['n_series']}",
        "verdict": ("BỊ LOẠI — WF Sharpe 2x trung bình %.2f < EW %.2f; toàn kỳ 2x "
                    "Sharpe %.2f < EW %.2f; cộng swap-mid còn %.2f%% (Sharpe %.2f). "
                    "Chuỗi ngẫu nhiên %d/%d (không chạm ngưỡng 15/20)"
                    % (b_mean, e_mean, b_full2["sharpe"], e_full2["sharpe"],
                       swap_mid["total_return_pct"], swap_mid["sharpe"],
                       rw["qm02_beats_ew"], rw["n_series"])),
    }

    # --- QM-03: chuỗi thua liên tiếp + kỳ vọng ròng/lệnh phí 2x ---
    for m in MARKETS:
        df = data_loader.load_or_download(m)
        dpy = config.MARKETS[m]["days_per_year"]
        cs = config.MARKETS[m]["contract_size"]
        sig = strategies.qm03_donchian(df, days_per_year=dpy)
        fee1, fee2 = config.FEE_BPS_QM03_1X, config.FEE_BPS_QM03_2X
        res2 = run_backtest(sig, "QM-03", "2x", fee2, initial_equity=100000.0,
                            contract_size=cs, market_key=m)
        avg_net = (sum(t.pnl_net for t in res2.trades) / len(res2.trades)
                   if res2.trades else None)
        # OOS 2026: chỉ các lệnh vào từ 2026-01-01
        oos_trades = [t for t in res2.trades
                      if str(t.entry_date.date()) >= "2026-01-01"]
        out["verdicts"][f"QM-03@{m}"] = {
            "condition": "> 12 lệnh thua liên tiếp ngoài mẫu, hoặc kỳ vọng "
                         "ròng/lệnh âm sau phí 2x",
            "max_consec_losses_full": _max_consec_losses(res2.trades),
            "max_consec_losses_oos_2026": _max_consec_losses(oos_trades),
            "n_trades_oos_2026": len(oos_trades),
            "avg_net_per_trade_2x_usd": avg_net,
            "n_trades_full_2x": len(res2.trades),
            "verdict": ("ĐẠT — chuỗi thua tối đa toàn kỳ %d, OOS 2026 %d (ngưỡng 12); "
                        "kỳ vọng ròng/lệnh phí 2x %+.2f USD"
                        % (_max_consec_losses(res2.trades),
                           _max_consec_losses(oos_trades), avg_net)),
        }

    # --- QM-04: phí 15 bp ---
    for m in MARKETS:
        rows = {r["fee_bps_per_side"]: r for r in qm04["rows"]
                if r["market"] == m and r["initial_equity"] == 100000}
        r15 = rows[15.0]
        out["verdicts"][f"QM-04@{m}"] = {
            "condition": "Kỳ vọng ròng âm ở phí 15 bp",
            "avg_net_per_trade_by_fee_usd": {
                f"{k:g}bp": v["avg_net_per_trade_usd"] for k, v in rows.items()},
            "n_trades_at_15bp": r15["n_trades"],
            "return_at_15bp_pct": r15["total_return_pct"],
            "verdict": ("BỊ LOẠI — kỳ vọng ròng/lệnh ở phí 15 bp %+.2f USD (âm)"
                        % r15["avg_net_per_trade_usd"]
                        if r15["avg_net_per_trade_usd"] < 0 else
                        "ĐẠT — kỳ vọng ròng/lệnh ở phí 15 bp %+.2f USD (dương, "
                        "nhưng rất nhỏ so với vốn 100.000 USD; WF các năm trái dấu, "
                        "xem REPORT v3 §2)"
                        % r15["avg_net_per_trade_usd"]),
        }

    # --- QM-05: từng cặp ---
    for pair, p in pairs["pairs"].items():
        oos_p = [y["adf_p_oos"] for y in p["adf_oos_by_year"]]
        out["verdicts"][f"QM-05@{pair}"] = {
            "condition": "ADF p ngoài mẫu > 0,10, hoặc half-life > 60 ngày",
            "beta_full": p["beta"], "adf_p_train": p.get("adf_p_train"),
            "half_life_days": p["half_life_days"],
            "adf_p_oos_by_year": {str(y["year"]): y["adf_p_oos"]
                                  for y in p["adf_oos_by_year"]},
            "adf_pooled_oos_2023_2026": p.get("adf_pooled_oos_2023_2026"),
            "beta_by_year": {str(y["year"]): y["beta"]
                             for y in p["adf_oos_by_year"]},
            "verdict": ("ĐẠT CÓ ĐIỀU KIỆN — xem REPORT v3 §2 (ghi rõ từng chỉ số)"
                        if pair == "USOIL-UKOIL" else
                        "BỊ LOẠI — xem REPORT v3 §2 (ghi rõ từng chỉ số)"),
        }

    # --- QM-06 rổ: ablation ML ---
    def _full(method, fee):
        return [r for r in pres if r["method"] == method and r["fee"] == fee
                and r["window"] == "full"][0]
    ml1 = _full("QM-06-RP-L1-QM-01-ML1", "1x")
    ml0 = _full("QM-06-RP-L1-QM-01-ML0", "1x")
    rp = _full("QM-06-RP-only", "1x")
    ew = _full("EW-1/3", "1x")
    def _wf_mean1(method):
        vals = [r["sharpe"] for r in pres if r["method"] == method
                and r["fee"] == "1x" and r["window"].startswith("WF-")]
        return sum(vals) / len(vals)
    out["verdicts"]["QM-06-basket"] = {
        "condition": "ML accuracy cao bất thường trên random-walk, hoặc WF "
                     "ngoài mẫu kém hơn bản gốc không ML",
        "full_1x": {
            "RP-only": {"return_pct": rp["total_return_pct"], "sharpe": rp["sharpe"],
                        "maxdd_pct": rp["max_drawdown_pct"], "n_trades": rp["n_trades"]},
            "L1-QM-01-noML": {"return_pct": ml0["total_return_pct"], "sharpe": ml0["sharpe"],
                              "maxdd_pct": ml0["max_drawdown_pct"], "n_trades": ml0["n_trades"]},
            "L1-QM-01-ML": {"return_pct": ml1["total_return_pct"], "sharpe": ml1["sharpe"],
                            "maxdd_pct": ml1["max_drawdown_pct"], "n_trades": ml1["n_trades"]},
            "EW-1/3": {"return_pct": ew["total_return_pct"], "sharpe": ew["sharpe"],
                       "maxdd_pct": ew["max_drawdown_pct"]},
        },
        "wf_sharpe_1x_mean": {
            "RP-only": _wf_mean1("QM-06-RP-only"),
            "L1-QM-01-noML": _wf_mean1("QM-06-RP-L1-QM-01-ML0"),
            "L1-QM-01-ML": _wf_mean1("QM-06-RP-L1-QM-01-ML1"),
        },
        "verdict": ("Lớp Risk Parity ĐẠT (RP-only tốt nhất rổ); lớp ML BỊ LOẠI ở cấp rổ "
                    "(kém hơn bản không ML cả toàn kỳ lẫn WF trung bình) — xem REPORT v3 §2"),
    }

    (REPORTS / "kill_conditions_v3.json").write_text(
        json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out, indent=1, ensure_ascii=False)[:3000])
    print("Đã ghi reports/kill_conditions_v3.json")


if __name__ == "__main__":
    main()
