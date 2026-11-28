"""Chạy paper-trading 30 ngày gần nhất (v3: đa thị trường + danh mục + cặp).

Chạy:  .venv/bin/python -m scripts.run_paper
Kết quả: reports/paper_<METHOD>_<MARKET>.json + reports/paper_summary.json

Mô phỏng: lấy 30 ngày lịch gần nhất, chỉ báo warm-up từ toàn bộ lịch sử,
vốn demo 100.000 USD, phí 1x. KHÔNG gửi lệnh thật.
Chỉ chạy phương pháp ĐANG HOẠT ĐỘNG trên từng thị trường/cặp (xem
config.METHOD_MARKET_STATUS): vàng QM-01/02/03/06; dầu QM-01/02/03/04/06;
BTC QM-01/02/03/06; cặp QM-05 WTI/Brent (active-watch); danh mục QM-02 rổ
và QM-06 RP-only / RP-L1-QM-01-noML.
"""

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import config, data_loader, strategies
from src.backtest import run_backtest
from src.ml_filter import expanding_window_probs
from src.pairs import prepare_pairs, run_pairs_backtest
from src.paper_trader import paper_run
from src.portfolio import (align_market_data, qm02_basket_weights,
                           qm06_rp_weights, run_portfolio_backtest)

REPORTS = Path(__file__).resolve().parent.parent / "reports"
WINDOW_DAYS = 30
MARKETS = ["XAUUSD", "USOIL", "BTCUSD"]


def _fee_pair(method: str):
    if method == "QM-03":
        return config.FEE_BPS_QM03_1X, config.FEE_BPS_QM03_2X
    return config.FEE_BPS_1X, config.FEE_BPS_2X


def main():
    data = {m: data_loader.load_or_download(m) for m in MARKETS}
    summaries = {}

    def run_one(method, sig, fee_bps, market):
        df = data[market]
        cutoff = df.index.max() - pd.Timedelta(days=WINDOW_DAYS)
        window = sig[sig.index >= cutoff]
        cs = config.MARKETS[market]["contract_size"]
        res = run_backtest(window, method, "1x", fee_bps,
                           initial_equity=config.PAPER_EQUITY,
                           contract_size=cs, market_key=market)
        key = f"{method}@{market}"
        summaries[key] = paper_run(res, method, REPORTS, tag=market,
                                   market=market)
        print(f"  {key}: {summaries[key]['n_trades']} lệnh, "
              f"return {summaries[key]['return_pct']:.2f}%")

    for market in MARKETS:
        df = data[market]
        dpy = config.MARKETS[market]["days_per_year"]
        print(f"== Paper {market} "
              f"({(df.index.max() - pd.Timedelta(days=WINDOW_DAYS)).date()} -> "
              f"{df.index.max().date()}) ==")
        run_one("QM-01", strategies.qm01_trend_ema(df, days_per_year=dpy),
                config.FEE_BPS_1X, market)
        run_one("QM-02", strategies.qm02_tsmom(df, days_per_year=dpy),
                config.FEE_BPS_1X, market)
        run_one("QM-03", strategies.qm03_donchian(df, days_per_year=dpy),
                config.FEE_BPS_QM03_1X, market)
        if config.METHOD_MARKET_STATUS["QM-04"].get(market) == "active":
            run_one("QM-04", strategies.qm04_rsi2(df, days_per_year=dpy),
                    config.FEE_BPS_1X, market)
        ml_prob = expanding_window_probs(df["Close"])
        sig06 = strategies.qm06_risk_parity_ml(df, ml_prob, days_per_year=dpy)
        run_one("QM-06", sig06, config.FEE_BPS_1X, market)

    # --- QM-05 cặp WTI/Brent (active-watch), 30 ngày gần nhất
    print("== Paper QM-05 cặp USOIL-UKOIL ==")
    yk, xk = config.PAIRS["USOIL-UKOIL"]
    ydf = data_loader.load_or_download(yk)
    xdf = data_loader.load_or_download(xk)
    pr = prepare_pairs(ydf, xdf, yk, xk)
    cutoff = pr.index.max() - pd.Timedelta(days=WINDOW_DAYS)
    window = pr[pr.index >= cutoff]
    res = run_pairs_backtest(window, config.FEE_BPS_1X,
                             initial_equity=config.PAPER_EQUITY,
                             beta=float(pr.attrs["beta"]),
                             half_life=float(pr.attrs["half_life"]),
                             adf_p=float(pr.attrs["adf_p"]),
                             pair_name="QM-05-USOIL-UKOIL")
    trades = [{
        "entry_date": str(t["entry_date"].date()),
        "exit_date": str(t["exit_date"].date()),
        "direction": t["direction"], "z_entry": round(float(t["z_entry"]), 2),
        "y_units": float(t["y_units"]), "x_units": float(t["x_units"]),
        "pnl_net_usd": round(float(t["pnl_net"]), 2),
        "exit_reason": t["exit_reason"], "hold_days": int(t["hold_days"]),
    } for t in res["trades"]]
    curve = res["equity_curve"]
    summaries["QM-05@USOIL-UKOIL"] = {
        "method": "QM-05", "market": "USOIL-UKOIL",
        "window_start": str(curve.index[0].date()),
        "window_end": str(curve.index[-1].date()),
        "n_days": len(curve),
        "initial_equity_usd": round(float(curve.iloc[0]), 2),
        "final_equity_usd": round(float(curve.iloc[-1]), 2),
        "return_pct": round((float(curve.iloc[-1]) / float(curve.iloc[0]) - 1) * 100, 2),
        "n_trades": len(trades), "trades": trades,
        "beta": round(float(pr.attrs["beta"]), 3),
        "adf_p": round(float(pr.attrs["adf_p"]), 4),
        "half_life_days": round(float(pr.attrs["half_life"]), 1),
    }
    with open(REPORTS / "paper_QM-05_USOIL-UKOIL.json", "w", encoding="utf-8") as f:
        json.dump(summaries["QM-05@USOIL-UKOIL"], f, ensure_ascii=False, indent=2)
    print(f"  QM-05@USOIL-UKOIL: {len(trades)} lệnh, "
          f"return {summaries['QM-05@USOIL-UKOIL']['return_pct']:.2f}%")

    # --- Danh mục 3 tài sản, 30 ngày gần nhất
    print("== Paper danh mục 3 tài sản ==")
    al = align_market_data(data)
    idx = al["XAUUSD"].index
    cutoff = idx.max() - pd.Timedelta(days=WINDOW_DAYS)
    mask = idx >= cutoff
    w02 = qm02_basket_weights(al)
    wrp = qm06_rp_weights(al)
    mask_qm01 = pd.DataFrame({
        m: strategies.qm01_trend_ema(
            al[m], days_per_year=config.MARKETS[m]["days_per_year"])["enter"]
        for m in al})
    for tag, w, kw in [
            ("QM-02-basket", w02, {"halve_on_dd": True}),
            ("QM-06-RP-only", wrp, {"halve_on_dd": True}),
            ("QM-06-RP-L1-QM-01-noML", wrp,
             {"layer1_mask": mask_qm01, "halve_on_dd": True})]:
        sub_al = {m: al[m][mask] for m in al}
        sub_w = w[mask]
        res = run_portfolio_backtest(sub_al, sub_w, tag, fee_bps=8.0,
                                     initial_equity=config.PAPER_EQUITY, **kw)
        summaries[f"{tag}@BASKET"] = paper_run(
            res, tag, REPORTS, tag="BASKET", market="BASKET")
        print(f"  {tag}@BASKET: {summaries[f'{tag}@BASKET']['n_trades']} lệnh, "
              f"return {summaries[f'{tag}@BASKET']['return_pct']:.2f}%")

    with open(REPORTS / "paper_summary.json", "w", encoding="utf-8") as f:
        json.dump(summaries, f, ensure_ascii=False, indent=2)
    print(f"Đã lưu {len(summaries)} file paper vào reports/")


if __name__ == "__main__":
    main()
