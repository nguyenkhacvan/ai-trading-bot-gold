"""Danh mục 3 tài sản (v3): QM-02 rổ TSMOM Inverse-Vol + QM-06 Risk Parity.

Nguồn đặc tả: research-v3 §2.2 (QM-02), §2.6 (QM-06), §4.1-§4.2.

Quy ước lịch (research-v3 §4.5): ngày làm việc chung T2-T6 (lịch vàng/dầu);
lợi suất cuối tuần BTC dồn vào thứ Hai (BTC được reindex về lịch chung nên
tự động gộp); ngày chốt cuối tháng QM-02 = ngày giao dịch cuối cùng của
thị trường truyền thống trong tháng.

Engine danh mục (run_portfolio_backtest):
- Trọng số quyết định tại phiên đóng cửa t được áp dụng ở giá MỞ CỬA
  phiên t+1 (shift(1) nội bộ — caller truyền trọng số theo ngày quyết
  định, engine tự shift).
- Mỗi tài sản làm tròn xuống 0,01 lot theo contract_size riêng; tổng phơi
  nhiễm tối đa 100% vốn; phí tính trên phần notional GIAO DỊCH (chênh lệch
  đơn vị), không tính trên toàn bộ vị thế khi tái cân bằng nhẹ.
- Kill switch -2%/ngày: đóng toàn bộ ở phiên mở cửa sau, CẤM VÀO LẠI
  tới ngày quyết định (tái cân bằng) tiếp theo; giảm 50% quy mô khi
  drawdown -10% (QM-02/QM-06). (Trước v3.1: chỉ cấm 1 phiên rồi vào lại
  ngay — lỗi thiết kế, xem run_portfolio_backtest.)
- Swap (tuỳ chọn, theo kịch bản src/swap.py): trừ/cộng vào tiền mặt mỗi
  đêm giữ vị thế, x3 vào ngày quy định.
- Lệnh được ghi theo từng tài sản: vào khi đơn vị 0 -> dương, ra khi về 0,
  chốt từng phần khi giảm đơn vị (ghi P/L thực hiện tương ứng).
"""

import numpy as np
import pandas as pd

from . import config
from .swap import swap_per_night


# ------------------------------------------------------------------ căn chỉnh
def align_market_data(dfs: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Ghép dữ liệu các thị trường về lịch chung (ngày làm việc T2-T6).

    Lịch chung = giao của XAUUSD và USOIL (cả hai đều T2-T6, chênh nhau vài
    ngày lễ). BTC/ETH có nến cuối tuần nên reindex về lịch chung: lợi suất
    cuối tuần dồn vào thứ Hai theo đúng quy tắc TCU.
    """
    base = dfs["XAUUSD"].index.intersection(dfs["USOIL"].index)
    out = {}
    for key, df in dfs.items():
        out[key] = df.reindex(base)
    return out


def month_end_dates(index: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Ngày giao dịch cuối cùng của thị trường truyền thống trong mỗi tháng."""
    s = pd.Series(index, index=index)
    return s.groupby([s.index.year, s.index.month]).max().values


# ------------------------------------------------------------- QM-02: rổ TSMOM
def qm02_basket_weights(aligned: dict[str, pd.DataFrame],
                        lookback: int | None = None,
                        vol_window: int | None = None) -> pd.DataFrame:
    """Trọng số rổ QM-02 theo ngày quyết định (CHỈ có giá trị vào ngày
    quyết định cuối tháng, các ngày khác là NaN — engine tự ffill và chỉ
    giao dịch vào ngày quyết định).

    Mỗi cuối tháng: mom_i = P_t/P_{t-126} - 1; sigma_i = vol năm hoá 30
    phiên (BTC dùng 365 ngày, còn lại 252). w_i ∝ 1[mom_i > 0]/sigma_i,
    chuẩn hoá tổng = 1 (0 nếu không mã nào dương — giữ 100% tiền mặt).
    """
    lookback = config.TSMOM_LOOKBACK if lookback is None else lookback
    vol_window = config.VOL_WINDOW if vol_window is None else vol_window
    markets = list(aligned.keys())
    index = aligned[markets[0]].index
    weights = pd.DataFrame(np.nan, index=index, columns=markets)
    for d in month_end_dates(index):
        w = {}
        for m in markets:
            close = aligned[m]["Close"]
            pos = index.get_loc(d)
            if pos < lookback:
                continue
            mom = close.iloc[pos] / close.iloc[pos - lookback] - 1
            rets = close.iloc[pos - vol_window + 1:pos + 1].pct_change().dropna()
            dpy = config.MARKETS[m]["days_per_year"]
            sigma = float(rets.std() * np.sqrt(dpy)) if len(rets) > 5 else np.nan
            if mom > 0 and np.isfinite(sigma) and sigma > 0:
                w[m] = 1.0 / sigma
        total = sum(w.values())
        # Ghi CẢ HÀNG (mã nào không có momentum dương thì 0) để ffill
        # không giữ lại trọng số tháng trước của mã đó.
        row = {m: (w[m] / total if m in w else 0.0) for m in markets}
        weights.loc[d] = row
    return weights


def equal_weight_benchmark(index: pd.DatetimeIndex,
                           markets: list[str]) -> pd.DataFrame:
    """Benchmark QM-02/QM-06: chia đều 1/3 mỗi mã, tái cân bằng cuối tháng.

    Chỉ có giá trị vào ngày quyết định cuối tháng, các ngày khác NaN
    (engine tự ffill và chỉ giao dịch vào ngày quyết định).
    """
    w = pd.DataFrame(np.nan, index=index, columns=markets)
    for d in month_end_dates(index):
        w.loc[d] = 1.0 / len(markets)
    return w


# ------------------------------------------------- Risk Parity + Ledoit-Wolf
def ledoit_wolf_shrinkage(returns: pd.DataFrame) -> np.ndarray:
    """Ma trận hiệp phương sai co cụm Ledoit-Wolf (shrinkage về mục tiêu
    đường chéo có phương sai trung bình). Triển khai theo công thức LW 2004
    cho trường hợp n (số quan sát) >> p (số tài sản)."""
    x = returns.dropna().values
    n, p = x.shape
    x = x - x.mean(axis=0)
    sample = (x.T @ x) / n
    # Mục tiêu: ma trận đường chéo với phương sai trung bình
    avg_var = np.trace(sample) / p
    target = np.eye(p) * avg_var
    # Ước lượng cường độ shrinkage (công thức LW rút gọn)
    num, den = 0.0, 0.0
    for i in range(p):
        for j in range(p):
            num += float(np.mean((x[:, i] * x[:, j] - sample[i, j]) ** 2))
            den += (sample[i, j] - target[i, j]) ** 2
    delta = float(np.clip(num / den / n, 0.0, 1.0)) if den > 0 else 0.0
    return delta * target + (1 - delta) * sample


def risk_parity_weights(cov: np.ndarray, tol: float = 1e-8,
                        max_iter: int = 1000) -> np.ndarray:
    """Trọng số Risk Parity bằng lặp toạ độ vòng (Spinu 2013).

    Mỗi tài sản đóng góp đúng 1/n tổng rủi ro: w_i * (Σw)_i = σ_p²/n.
    Cập nhật từng toạ độ: a_i w_i² + b_i w_i - σ_p²/n = 0 với
    a_i = Σ_ii, b_i = (Σw)_i - w_i Σ_ii. Lặp tới khi thay đổi tối đa < tol.
    Trả về trọng số tổng = 1, mọi thành phần > 0.
    """
    cov = np.asarray(cov, dtype=float)
    n = cov.shape[0]
    w = np.ones(n) / n
    for _ in range(max_iter):
        sig2 = float(w @ cov @ w)
        target = sig2 / n
        w_old = w.copy()
        for i in range(n):
            a = cov[i, i]
            b = float(cov[i] @ w - w[i] * a)
            if a <= 0:
                continue
            disc = b * b + 4 * a * target
            w[i] = (-b + np.sqrt(max(disc, 0.0))) / (2 * a)
        s = w.sum()
        if s > 0:
            w = w / s
        if np.max(np.abs(w - w_old)) < tol:
            break
    return w


def qm06_rp_weights(aligned: dict[str, pd.DataFrame],
                    rebalance: str = "monthly",
                    min_history_days: int = 504) -> pd.DataFrame:
    """Trọng số Risk Parity theo ngày quyết định (chưa shift).

    Tái cân bằng hàng tháng (mặc định) hoặc hàng quý; hiệp phương sai ước
    từ lợi suất ngày tới ngày quyết định (tối thiểu 2 năm = 504 phiên; nếu
    chưa đủ thì dùng toàn bộ lịch sử có được). Dùng Ledoit-Wolf.
    """
    markets = list(aligned.keys())
    index = aligned[markets[0]].index
    if rebalance == "quarterly":
        dates = [d for d in month_end_dates(index)
                 if pd.Timestamp(d).month in (3, 6, 9, 12)]
    else:
        dates = list(month_end_dates(index))
    weights = pd.DataFrame(np.nan, index=index, columns=markets)
    rets = pd.DataFrame({m: aligned[m]["Close"].pct_change()
                         for m in markets})
    for d in dates:
        pos = index.get_loc(d)
        hist = rets.iloc[max(0, pos - 756 + 1):pos + 1]
        if len(hist.dropna()) < min_history_days:
            hist = rets.iloc[:pos + 1]
        if len(hist.dropna()) < 60:
            continue
        cov = ledoit_wolf_shrinkage(hist)
        w = risk_parity_weights(cov)
        weights.loc[d] = w
    return weights


# ------------------------------------------------------------------ engine
def _portfolio_metrics(equity_curve: pd.Series, trades: list,
                       initial: float) -> dict:
    total_return = float(equity_curve.iloc[-1] / initial - 1.0)
    years = max(len(equity_curve) / 252.0, 1e-9)
    cagr = float((equity_curve.iloc[-1] / initial) ** (1.0 / years) - 1.0)
    dd = equity_curve / equity_curve.cummax() - 1.0
    daily_ret = equity_curve.pct_change().dropna()
    sharpe = float(daily_ret.mean() / daily_ret.std() * np.sqrt(252)
                   if daily_ret.std() > 0 else 0.0)
    wins = [t for t in trades if t["pnl_net"] > 0]
    losses = [t for t in trades if t["pnl_net"] <= 0]
    n = len(trades)
    gw = sum(t["pnl_net"] for t in wins)
    gl = abs(sum(t["pnl_net"] for t in losses))
    max_cl, cur = 0, 0
    for t in trades:
        cur = cur + 1 if t["pnl_net"] <= 0 else 0
        max_cl = max(max_cl, cur)
    return {
        "total_return": total_return, "cagr": cagr,
        "max_drawdown": float(dd.min()), "sharpe": sharpe,
        "win_rate": len(wins) / n if n else 0.0,
        "profit_factor": gw / gl if gl > 0 else float("inf"),
        "n_trades": n, "n_wins": len(wins), "n_losses": len(losses),
        "avg_win": gw / len(wins) if wins else 0.0,
        "avg_loss": -gl / len(losses) if losses else 0.0,
        "avg_hold_days": float(np.mean([t["hold_days"] for t in trades])) if trades else 0.0,
        "max_consec_losses": max_cl,
    }


def run_portfolio_backtest(aligned: dict[str, pd.DataFrame],
                           weights: pd.DataFrame,
                           method: str,
                           fee_bps: dict[str, float] | float = 8.0,
                           initial_equity: float = config.INITIAL_EQUITY,
                           slippage_bps: float = config.SLIPPAGE_BPS,
                           swap_scenario: str | None = None,
                           layer1_mask: pd.DataFrame | None = None,
                           ml_probs: dict[str, pd.Series] | None = None,
                           ml_threshold: float | None = None,
                           halve_on_dd: bool = False) -> dict:
    """Engine danh mục đa tài sản (long-only).

    weights: trọng số mục tiêu theo ngày QUYẾT ĐỊNH (đóng cửa); engine tự
    shift(1) — áp dụng ở giá mở cửa phiên sau. layer1_mask (bool, cùng
    index/cột): tài sản nào False thì trọng số về 0 tại ngày đó. ml_probs:
    dict mã -> Series P(lãi); tài sản nào P <= ngưỡng thì trọng số về 0.
    Khi lọc bớt tài sản, trọng số còn lại được chuẩn hoá lại về tổng cũ
    (giữ nguyên tổng phơi nhiễm mục tiêu, phần bị lọc giữ tiền mặt? —
    KHÔNG: chuẩn hoá lại nghĩa là dồn sang tài sản còn lại. Xem ghi chú
    dưới). Lựa chọn của dự án: chuẩn hoá lại về tổng trọng số trước lọc
    (giống QM-02 gốc: chuẩn hoá tổng = 1 trên các mã còn mom dương).
    """
    markets = list(weights.columns)
    index = weights.index
    if isinstance(fee_bps, (int, float)):
        fee_bps = {m: float(fee_bps) for m in markets}
    ml_threshold = (config.ML_PROB_THRESHOLD if ml_threshold is None
                    else ml_threshold)

    # Trọng số mục tiêu mỗi ngày = ffill từ ngày quyết định gần nhất.
    # Ngày quyết định (có giá trị trong `weights`) được shift(1): giao
    # dịch ở giá mở cửa phiên sau ngày quyết định. Engine chỉ giao dịch
    # vào (a) ngày sau một ngày quyết định (tái cân bằng định kỳ — kể cả
    # khi trọng số không đổi, để khôi phục tỉ trọng đã trôi theo giá; đây
    # cũng là ngày duy nhất được vào lại sau kill switch), hoặc (b) ngày
    # trọng số hiệu dụng thay đổi (lớp 1 / ML bật-tắt một tài sản, halve
    # bật/tắt). Kill switch KHÔNG cho vào lại ở (b): sau khi đóng vị thế,
    # cờ ks_blocked chặn toàn bộ khối giao dịch tới ngày quyết định tiếp
    # theo, kể cả khi trọng số hiệu dụng đổi.
    target = weights.ffill().fillna(0.0)
    decided = weights.notna().any(axis=1)
    exec_target = target.shift(1).fillna(0.0)
    exec_decided = decided.shift(1).fillna(False)
    exec_w = exec_target.copy()
    if layer1_mask is not None:
        mask_exec = layer1_mask.shift(1).fillna(False)
        exec_w = exec_w.where(mask_exec, 0.0)
    if ml_probs is not None:
        ml_exec = pd.DataFrame({
            m: ml_probs[m].reindex(index).shift(1) for m in markets})
        ml_ok = (ml_exec > ml_threshold).fillna(False)
        exec_w = exec_w.where(ml_ok, 0.0)
    # Chuẩn hoá lại theo tổng trọng số gốc của ngày quyết định (trước lọc)
    row_total = exec_target.sum(axis=1)
    exec_sum = exec_w.sum(axis=1)
    scale = (row_total / exec_sum.replace(0, np.nan)).fillna(0.0)
    exec_w = exec_w.mul(scale, axis=0).fillna(0.0)
    # Cáp tổng phơi nhiễm 100%
    over = exec_w.sum(axis=1)
    exec_w = exec_w.div(over.where(over > 1.0, 1.0), axis=0)

    cash = float(initial_equity)
    equity = float(initial_equity)
    peak = float(initial_equity)
    positions = {m: None for m in markets}  # dict(units, avg_entry, entry_date, entry_fee, lots)
    trades: list[dict] = []
    curve = []
    ks_trips = 0
    blocked_until_idx = -1
    prev_close_equity = float(initial_equity)
    prev_eff_w = None  # trọng số hiệu dụng phiên trước (để chỉ giao dịch
    # khi trọng số mục tiêu THAY ĐỔI — tái cân bằng theo tháng, không giao
    # dịch mỗi ngày chỉ vì vốn MTM nhích lên/xuống)
    ks_blocked = False  # True sau khi kill switch đóng toàn bộ vị thế:
    # CẤM VÀO LẠI cho tới ngày quyết định (tái cân bằng) tiếp theo, kể cả
    # khi trọng số hiệu dụng đổi do lớp 1/ML. Trước đây cờ ks_closed cho
    # vào lại ngay sau 1 phiên bị cấm — lỗi thiết kế (REPORT v3 §12):
    # trong đợt giảm, rổ vào–bị đóng–vào lại liên tục (paper 30 ngày:
    # QM-02 rổ −19,50%).

    for i, date in enumerate(index):
        # --- trọng số hiệu dụng hôm nay (sau halve khi drawdown -10%) ---
        eff_w = exec_w.iloc[i].copy()
        if halve_on_dd and peak > 0 and equity / peak - 1.0 <= config.DRAWDOWN_HALVE:
            eff_w = eff_w * 0.5
        weights_changed = (prev_eff_w is None
                           or not np.allclose(eff_w.values,
                                              prev_eff_w.values, atol=1e-9))
        # --- ngày quyết định gỡ cờ chặn kill switch: kỳ tái cân bằng đó
        # được giao dịch bình thường (vào lại sau kill switch chỉ ở đây)
        if bool(exec_decided.iloc[i]):
            ks_blocked = False
        # --- vào/ra ở giá mở cửa: ngày sau quyết định hoặc trọng số đổi,
        # và KHÔNG bị chặn bởi kill switch ---
        if (i > blocked_until_idx and not ks_blocked
                and (bool(exec_decided.iloc[i]) or weights_changed)):
            for m in markets:
                row = aligned[m].iloc[i]
                target_notional = float(eff_w[m]) * equity
                cs = config.MARKETS[m]["contract_size"]
                min_lot = config.MARKETS[m]["min_lot"]
                step = cs * min_lot
                target_units = np.floor(target_notional / row["Open"] / step) * step if row["Open"] > 0 else 0.0
                cur = positions[m]
                cur_units = cur["units"] if cur else 0.0
                delta = target_units - cur_units
                if abs(delta) < step / 2:
                    continue
                fee_rate = (fee_bps[m] + slippage_bps) / 10000.0
                fee = abs(delta) * row["Open"] * fee_rate
                if delta > 0:  # mua thêm / mở mới
                    cash -= delta * row["Open"] + fee
                    if cur is None:
                        positions[m] = {"units": float(delta),
                                        "avg_entry": float(row["Open"]),
                                        "entry_date": date, "entry_fee": fee,
                                        "lots": float(delta / cs)}
                    else:
                        tot = cur["units"] + delta
                        cur["avg_entry"] = (cur["avg_entry"] * cur["units"]
                                            + row["Open"] * delta) / tot
                        cur["units"] = float(tot)
                        cur["entry_fee"] += fee
                        cur["lots"] = float(tot / cs)
                else:  # bán bớt / đóng
                    sell = -delta
                    cash += sell * row["Open"] - fee
                    pnl_gross = sell * (row["Open"] - cur["avg_entry"])
                    entry_fee_part = cur["entry_fee"] * (sell / cur["units"])
                    trades.append({
                        "market": m, "entry_date": cur["entry_date"],
                        "exit_date": date,
                        "entry_price": cur["avg_entry"],
                        "exit_price": float(row["Open"]),
                        "units": float(sell),
                        "lots": float(sell / cs),
                        "pnl_gross": float(pnl_gross),
                        "fees": float(entry_fee_part + fee),
                        "pnl_net": float(pnl_gross - entry_fee_part - fee),
                        "exit_reason": ("rebalance" if target_units > 0 else "signal"),
                        "hold_days": int((date - cur["entry_date"]).days),
                    })
                    cur["units"] -= sell
                    cur["entry_fee"] -= entry_fee_part
                    if cur["units"] <= step / 2:
                        positions[m] = None
        # --- kill switch đã chạm hôm trước: đóng toàn bộ ở giá mở cửa
        if 0 <= blocked_until_idx == i:
            for m in markets:
                cur = positions[m]
                if cur is None:
                    continue
                row = aligned[m].iloc[i]
                fee_rate = (fee_bps[m] + slippage_bps) / 10000.0
                fee = cur["units"] * row["Open"] * fee_rate
                cash += cur["units"] * row["Open"] - fee
                pnl_gross = cur["units"] * (row["Open"] - cur["avg_entry"])
                trades.append({
                    "market": m, "entry_date": cur["entry_date"],
                    "exit_date": date, "entry_price": cur["avg_entry"],
                    "exit_price": float(row["Open"]), "units": float(cur["units"]),
                    "lots": float(cur["units"] / config.MARKETS[m]["contract_size"]),
                    "pnl_gross": float(pnl_gross),
                    "fees": float(cur["entry_fee"] + fee),
                    "pnl_net": float(pnl_gross - cur["entry_fee"] - fee),
                    "exit_reason": "kill_switch",
                    "hold_days": int((date - cur["entry_date"]).days),
                })
                positions[m] = None
            # Chặn vào lại tới ngày quyết định (tái cân bằng) tiếp theo.
            ks_blocked = True

        # --- chốt vốn cuối phiên + swap qua đêm
        mtm = 0.0
        for m in markets:
            cur = positions[m]
            if cur is not None:
                mtm += cur["units"] * aligned[m].iloc[i]["Close"]
        equity = cash + mtm
        if swap_scenario is not None:
            for m in markets:
                cur = positions[m]
                if cur is None:
                    continue
                cs = config.MARKETS[m]["contract_size"]
                lots = cur["units"] / cs
                notional = cur["units"] * aligned[m].iloc[i]["Close"]
                sw = swap_per_night(m, swap_scenario, +1, lots, notional, date)
                cash += sw
            equity = cash + mtm
        peak = max(peak, equity)
        curve.append(equity)
        daily_ret = equity / prev_close_equity - 1.0
        if daily_ret <= config.KILL_SWITCH_DAILY:
            ks_trips += 1
            blocked_until_idx = i + 1
        prev_close_equity = equity
        prev_eff_w = eff_w

    # --- chốt vị thế còn mở ở giá đóng cửa cuối cửa sổ
    last_date = index[-1]
    for m in markets:
        cur = positions[m]
        if cur is None:
            continue
        last_close = float(aligned[m].iloc[-1]["Close"])
        fee_rate = (fee_bps[m] + slippage_bps) / 10000.0
        fee = cur["units"] * last_close * fee_rate
        cash += cur["units"] * last_close - fee
        pnl_gross = cur["units"] * (last_close - cur["avg_entry"])
        trades.append({
            "market": m, "entry_date": cur["entry_date"],
            "exit_date": last_date, "entry_price": cur["avg_entry"],
            "exit_price": last_close, "units": float(cur["units"]),
            "lots": float(cur["units"] / config.MARKETS[m]["contract_size"]),
            "pnl_gross": float(pnl_gross),
            "fees": float(cur["entry_fee"] + fee),
            "pnl_net": float(pnl_gross - cur["entry_fee"] - fee),
            "exit_reason": "window_end",
            "hold_days": int((last_date - cur["entry_date"]).days),
        })
        positions[m] = None
    curve[-1] = cash

    equity_curve = pd.Series(curve, index=index)
    metrics = _portfolio_metrics(equity_curve, trades, float(initial_equity))
    return {
        "method": method, "start": index[0], "end": index[-1],
        "initial_equity": float(initial_equity),
        "final_equity": float(equity_curve.iloc[-1]),
        "kill_switch_trips": ks_trips,
        "trades": trades, "equity_curve": equity_curve, **metrics,
    }
