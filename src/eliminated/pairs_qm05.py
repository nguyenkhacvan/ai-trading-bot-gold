"""QM-05: Giao dịch cặp Vàng/Bạc (XAUUSD vs XAGUSD) — ĐÃ BỊ LOẠI.

Trạng thái: ELIMINATED (xem README.md trong thư mục này để biết lý do và
số liệu). Code được giữ nguyên vẹn ở đây để sau này vẫn xem lại / kiểm
chứng được, nhưng KHÔNG còn nằm trong hệ thống chạy chính: không có trong
`config.ACTIVE_METHODS`, các runner (run_backtest, run_paper) không chạy
nó, và dữ liệu bạc SI=F không còn được tải trong quy trình mặc định.
Muốn chạy lại phải import trực tiếp module này.

Đặc tả TCU: Spread S_t = Y_t - beta * X_t (beta ước lượng OLS trên 60% dữ
liệu đầu); kiểm định Engle-Granger/ADF (p < 0,05); Z-score cửa sổ 60 phiên.
- z > +2: bán Y + mua beta*X; z < -2: ngược lại (nến tiếp theo, shift(1)).
- Chốt khi |z| < 0,5; cắt lỗ khi |z| > 4 hoặc giữ quá 4 x Half-Life.
- Dollar-neutral (điều chỉnh theo beta), tổng rủi ro cặp 0,5-1% vốn;
  trả phí cả hai chân.
- Điều kiện khai tử: ADF p-value ngoài mẫu > 0,10, Half-Life > 60 ngày,
  hoặc spread phá vỡ cấu trúc.

Làm việc trong không gian log-giá: S = log(P_vàng) - beta*log(P_bạc).
P&L của cặp với notional chân vàng N: dP&L ≈ N * dS (chân bạc có
notional beta*N để P&L tỉ lệ đúng với dS).
"""

import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.tsa.stattools import adfuller

from .. import config


def estimate_beta(log_y: pd.Series, log_x: pd.Series) -> dict:
    """OLS logY ~ alpha + beta*logX trên dữ liệu train; ADF + half-life."""
    x = sm.add_constant(log_x)
    model = sm.OLS(log_y, x).fit()
    beta = float(model.params.iloc[1])
    alpha = float(model.params.iloc[0])
    spread = log_y - beta * log_x - alpha
    adf_p = float(adfuller(spread.dropna(), autolag="AIC")[1])
    # Half-life từ AR(1): dS_t = gamma * S_{t-1} + eps
    s = spread.dropna()
    ds = s.diff().dropna()
    s_lag = s.shift(1).dropna()
    common = pd.concat([ds, s_lag], axis=1, join="inner").dropna()
    gamma = float(np.polyfit(common.iloc[:, 1], common.iloc[:, 0], 1)[0])
    if -1 < gamma < 0:
        half_life = -np.log(2) / np.log(1 + gamma)
    else:
        half_life = float("inf")
    return {"beta": beta, "alpha": alpha, "adf_p": adf_p,
            "half_life": half_life, "spread": spread}


def prepare_pairs(gold: pd.DataFrame, silver: pd.DataFrame,
                  train_end: pd.Timestamp | None = None) -> pd.DataFrame:
    """Ghép dữ liệu vàng/bạc theo ngày chung, ước beta + tính z-score.

    Nếu train_end cho trước: beta/ADF/half-life ước trên dữ liệu tới
    train_end (dùng cho walk-forward); ngược lại dùng 60% đầu dữ liệu.
    Z-score tính rolling 60 phiên trên toàn bộ spread (chỉ dùng quá khứ
    tới phiên t nên không rò rỉ).
    """
    df = pd.DataFrame({
        "gold_close": gold["Close"], "gold_open": gold["Open"],
        "gold_high": gold["High"], "gold_low": gold["Low"],
        "sil_close": silver["Close"], "sil_open": silver["Open"],
        "sil_high": silver["High"], "sil_low": silver["Low"],
    }).dropna()
    log_y = np.log(df["gold_close"])
    log_x = np.log(df["sil_close"])
    if train_end is not None:
        mask = df.index <= train_end
        est = estimate_beta(log_y[mask], log_x[mask])
    else:
        n_train = int(len(df) * config.PAIRS_BETA_TRAIN_FRAC)
        est = estimate_beta(log_y.iloc[:n_train], log_x.iloc[:n_train])
    beta, alpha = est["beta"], est["alpha"]
    spread = log_y - beta * log_x - alpha
    df["spread"] = spread
    df["spread_mean60"] = spread.rolling(config.PAIRS_Z_WINDOW).mean()
    df["spread_std60"] = spread.rolling(config.PAIRS_Z_WINDOW).std()
    df["z"] = (spread - df["spread_mean60"]) / df["spread_std60"]
    df["sigma_spread"] = df["spread_std60"]
    df["beta"] = beta
    df.attrs["beta"] = beta
    df.attrs["alpha"] = alpha
    df.attrs["adf_p"] = est["adf_p"]
    df.attrs["half_life"] = est["half_life"]
    return df


def run_pairs_backtest(pairs: pd.DataFrame, fee_bps: float,
                       initial_equity: float = config.INITIAL_EQUITY,
                       slippage_bps: float = config.SLIPPAGE_BPS,
                       beta: float | None = None,
                       half_life: float | None = None,
                       adf_p: float | None = None) -> dict:
    """Engine riêng cho pairs: vào/ra ở giá mở cửa phiên sau tín hiệu.

    beta/half_life/adf_p lấy từ prepare_pairs (đọc từ df.attrs ở phía gọi
    hàm, không dựa vào attrs sau khi slice — attrs dễ mất khi dropna).
    """
    df = pairs.dropna(subset=["z", "sigma_spread"]).copy()
    fee_rate = (fee_bps + slippage_bps) / 10000.0
    beta = float(beta if beta is not None else pairs.attrs.get("beta", np.nan))
    half_life = float(half_life if half_life is not None
                      else pairs.attrs.get("half_life", np.inf))
    adf_p = float(adf_p if adf_p is not None else pairs.attrs.get("adf_p", np.nan))
    max_hold = int(4 * half_life) if np.isfinite(half_life) else 10**9
    risk_pct = config.PAIRS_RISK_PCT
    cs_gold = config.MARKETS["XAUUSD"]["contract_size"]   # 100 oz/lot
    cs_sil = config.MARKETS["XAGUSD"]["contract_size"]    # 5000 oz/lot
    step_gold = cs_gold * config.MARKETS["XAUUSD"]["min_lot"]  # 1 oz
    step_sil = cs_sil * config.MARKETS["XAGUSD"]["min_lot"]    # 50 oz

    cash = initial_equity
    equity = initial_equity
    peak = initial_equity
    trades = []
    curve = []
    pos = None  # dict(direction, gold_units, sil_units, entry_date, hold_days)
    ks_trips = 0
    blocked_until = -1
    prev_equity = initial_equity

    def mtm_value(row, p):
        g = p["gold_units"] * row["gold_close"] * p["gold_dir"]
        s = p["sil_units"] * row["sil_close"] * p["sil_dir"]
        return g + s

    for i in range(len(df)):
        row = df.iloc[i]
        date = df.index[i]

        if pos is not None:
            pos["hold_days"] += 1
            exit_reason = None
            if i > 0:
                z_prev = df.iloc[i - 1]["z"]
                if abs(z_prev) < config.PAIRS_Z_EXIT:
                    exit_reason = "z_revert"
                elif abs(z_prev) > config.PAIRS_Z_STOP:
                    exit_reason = "z_stop"
                elif pos["hold_days"] > max_hold:
                    exit_reason = "half_life_timeout"
            if i <= blocked_until:
                exit_reason = "kill_switch"
            if exit_reason is not None:
                # Thoát cả hai chân ở giá mở cửa phiên này
                g_pnl = pos["gold_units"] * (row["gold_open"] - pos["gold_entry"]) * pos["gold_dir"]
                s_pnl = pos["sil_units"] * (row["sil_open"] - pos["sil_entry"]) * pos["sil_dir"]
                gross = g_pnl + s_pnl
                fee = (abs(pos["gold_units"]) * row["gold_open"]
                       + abs(pos["sil_units"]) * row["sil_open"]) * fee_rate
                cash += pos["gold_units"] * row["gold_open"] * pos["gold_dir"] \
                    + pos["sil_units"] * row["sil_open"] * pos["sil_dir"] - fee
                trades.append({
                    "entry_date": pos["entry_date"], "exit_date": date,
                    "direction": pos["direction"], "z_entry": pos["z_entry"],
                    "gold_units": pos["gold_units"], "sil_units": pos["sil_units"],
                    "pnl_gross": gross, "fees": pos["entry_fee"] + fee,
                    "pnl_net": gross - pos["entry_fee"] - fee,
                    "exit_reason": exit_reason, "hold_days": pos["hold_days"],
                })
                pos = None

        if pos is None and i > 0 and i > blocked_until:
            z_prev = df.iloc[i - 1]["z"]
            sigma = df.iloc[i - 1]["sigma_spread"]
            if pd.notna(z_prev) and pd.notna(sigma) and sigma > 0:
                direction = 0
                if z_prev > config.PAIRS_Z_ENTRY:
                    direction = -1  # bán vàng, mua bạc
                elif z_prev < -config.PAIRS_Z_ENTRY:
                    direction = +1  # mua vàng, bán bạc
                if direction != 0:
                    # Cỡ vị thế: rủi ro khi spread chạy từ |z|=2 tới |z|=4
                    risk_usd = equity * risk_pct
                    n_gold = risk_usd / (2 * sigma)  # notional chân vàng (USD)
                    n_sil = beta * n_gold
                    gold_units = np.floor(n_gold / row["gold_open"] / step_gold) * step_gold
                    sil_units = np.floor(n_sil / row["sil_open"] / step_sil) * step_sil
                    if gold_units >= step_gold and sil_units >= step_sil:
                        g_not = gold_units * row["gold_open"]
                        s_not = sil_units * row["sil_open"]
                        entry_fee = (g_not + s_not) * fee_rate
                        cash += -direction * g_not + direction * s_not - entry_fee
                        # gold_dir=+1 nghĩa là long vàng; sil_dir ngược lại
                        pos = {
                            "direction": direction, "gold_dir": direction,
                            "sil_dir": -direction,
                            "gold_units": gold_units, "sil_units": sil_units,
                            "gold_entry": row["gold_open"], "sil_entry": row["sil_open"],
                            "entry_date": date, "z_entry": z_prev,
                            "hold_days": 0, "entry_fee": entry_fee,
                        }

        equity = cash + (mtm_value(row, pos) if pos else 0.0)
        peak = max(peak, equity)
        curve.append(equity)
        daily_ret = equity / prev_equity - 1.0
        if daily_ret <= config.KILL_SWITCH_DAILY:
            ks_trips += 1
            blocked_until = i + 1
        prev_equity = equity

    # Chốt vị thế còn mở ở giá đóng cửa cuối cửa sổ (xem backtest.py).
    if pos is not None:
        last = df.iloc[-1]
        g_pnl = pos["gold_units"] * (last["gold_close"] - pos["gold_entry"]) * pos["gold_dir"]
        s_pnl = pos["sil_units"] * (last["sil_close"] - pos["sil_entry"]) * pos["sil_dir"]
        gross = g_pnl + s_pnl
        fee = (abs(pos["gold_units"]) * last["gold_close"]
               + abs(pos["sil_units"]) * last["sil_close"]) * fee_rate
        cash += pos["gold_units"] * last["gold_close"] * pos["gold_dir"] \
            + pos["sil_units"] * last["sil_close"] * pos["sil_dir"] - fee
        trades.append({
            "entry_date": pos["entry_date"], "exit_date": df.index[-1],
            "direction": pos["direction"], "z_entry": pos["z_entry"],
            "gold_units": pos["gold_units"], "sil_units": pos["sil_units"],
            "pnl_gross": gross, "fees": pos["entry_fee"] + fee,
            "pnl_net": gross - pos["entry_fee"] - fee,
            "exit_reason": "window_end", "hold_days": pos["hold_days"],
        })
        pos = None
        curve[-1] = cash

    curve_s = pd.Series(curve, index=df.index)
    wins = [t for t in trades if t["pnl_net"] > 0]
    losses = [t for t in trades if t["pnl_net"] <= 0]
    n = len(trades)
    gw = sum(t["pnl_net"] for t in wins)
    gl = abs(sum(t["pnl_net"] for t in losses))
    daily_ret = curve_s.pct_change().dropna()
    sharpe = (daily_ret.mean() / daily_ret.std() * np.sqrt(252)
              if daily_ret.std() > 0 else 0.0)
    years = max(len(curve_s) / 252.0, 1e-9)
    return {
        "method": "QM-05", "start": df.index[0], "end": df.index[-1],
        "initial_equity": initial_equity,
        "final_equity": float(curve_s.iloc[-1]),
        "total_return": float(curve_s.iloc[-1] / initial_equity - 1.0),
        "cagr": float((curve_s.iloc[-1] / initial_equity) ** (1.0 / years) - 1.0),
        "max_drawdown": float((curve_s / curve_s.cummax() - 1.0).min()),
        "sharpe": float(sharpe),
        "win_rate": len(wins) / n if n else 0.0,
        "profit_factor": gw / gl if gl > 0 else float("inf"),
        "n_trades": n, "n_wins": len(wins), "n_losses": len(losses),
        "avg_win": gw / len(wins) if wins else 0.0,
        "avg_loss": -gl / len(losses) if losses else 0.0,
        "avg_hold_days": float(np.mean([t["hold_days"] for t in trades])) if trades else 0.0,
        "kill_switch_trips": ks_trips,
        "beta": beta, "adf_p": adf_p,
        "half_life": half_life,
        "trades": trades, "equity_curve": curve_s,
    }
