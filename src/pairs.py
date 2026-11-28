"""QM-05: Giao dịch cặp & đồng tích hợp — tổng quát cho cả 3 cặp (v3).

Cặp: XAU-XAG (Vàng/Bạc), USOIL-UKOIL (WTI/Brent), BTC-ETH (BTC/ETH).
Quy ước chân (research-v3 §2.5): Y = mã đầu tiên trong tên cặp, X = mã
thứ hai. Spread trong không gian log-giá: S = log(Y) - beta*log(X) - alpha.
Logic giống hệt bản v2 ở src/eliminated/pairs_qm05.py (đã kiểm chứng trên
Vàng/Bạc) nhưng tham số hoá theo cặp: contract_size / min_lot lấy từ
config.MARKETS của từng mã. Trạng thái giữ/loại THEO TỪNG CẶP:
config.METHOD_MARKET_STATUS["QM-05"] (xem REPORT v3 §2).

Đặc tả TCU: beta OLS trên 60% dữ liệu đầu; ADF p < 0,05 trong mẫu;
vào |z| > 2, chốt |z| < 0,5, cắt |z| > 4 hoặc quá 4 x Half-Life;
dollar-neutral, rủi ro cặp 0,5-1% vốn; phí cả hai chân.
Điều kiện khai tử: ADF p ngoài mẫu > 0,10, Half-Life > 60 ngày, hoặc
spread phá vỡ cấu trúc.
"""

import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.tsa.stattools import adfuller

from . import config
from .eliminated.pairs_qm05 import estimate_beta


def prepare_pairs(y_df: pd.DataFrame, x_df: pd.DataFrame,
                  y_key: str, x_key: str,
                  train_end: pd.Timestamp | None = None) -> pd.DataFrame:
    """Ghép dữ liệu 2 chân theo ngày chung, ước beta + tính z-score.

    Nếu train_end cho trước: beta/ADF/half-life ước trên dữ liệu tới
    train_end (dùng cho kiểm định ngoài mẫu theo từng năm); ngược lại
    dùng 60% đầu dữ liệu. Z-score rolling 60 phiên, chỉ dùng quá khứ.
    Cột giá được đổi tên chung y_*/x_* để engine dùng cho mọi cặp.
    """
    df = pd.DataFrame({
        "y_close": y_df["Close"], "y_open": y_df["Open"],
        "y_high": y_df["High"], "y_low": y_df["Low"],
        "x_close": x_df["Close"], "x_open": x_df["Open"],
        "x_high": x_df["High"], "x_low": x_df["Low"],
    }).dropna()
    log_y = np.log(df["y_close"])
    log_x = np.log(df["x_close"])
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
    df.attrs["y_key"] = y_key
    df.attrs["x_key"] = x_key
    return df


def adf_by_year(pairs: pd.DataFrame, years: list[int]) -> list[dict]:
    """Kiểm định ADF ngoài mẫu theo từng năm (như v2 đã làm cho Vàng/Bạc).

    Với mỗi năm Y: beta ước trên dữ liệu tới hết năm Y-1 (60% đầu của phần
    tới Y-1), rồi kiểm định ADF của spread trong năm Y. Trả về p-value,
    beta và half-life từng năm để đối chiếu điều kiện khai tử.
    """
    out = []
    for year in years:
        train_end = pd.Timestamp(f"{year - 1}-12-31")
        sub = pairs[pairs.index <= train_end]
        if len(sub) < 200:
            continue
        log_y = np.log(sub["y_close"])
        log_x = np.log(sub["x_close"])
        n_train = int(len(sub) * config.PAIRS_BETA_TRAIN_FRAC)
        est = estimate_beta(log_y.iloc[:n_train], log_x.iloc[:n_train])
        # Spread ngoài mẫu trong năm Y với beta đã ước
        oos = pairs[pairs.index.year == year]
        if len(oos) < 30:
            continue
        spread_oos = (np.log(oos["y_close"]) - est["beta"] * np.log(oos["x_close"])
                      - est["alpha"])
        p_oos = float(adfuller(spread_oos.dropna(), autolag="AIC")[1])
        out.append({"year": year, "beta": round(est["beta"], 3),
                    "adf_p_oos": round(p_oos, 3),
                    "half_life_train": (round(est["half_life"], 1)
                                        if np.isfinite(est["half_life"])
                                        else None),
                    "adf_p_train": round(est["adf_p"], 3)})
    return out


def run_pairs_backtest(pairs: pd.DataFrame, fee_bps: float,
                       initial_equity: float = config.INITIAL_EQUITY,
                       slippage_bps: float = config.SLIPPAGE_BPS,
                       beta: float | None = None,
                       half_life: float | None = None,
                       adf_p: float | None = None,
                       risk_pct: float | None = None,
                       pair_name: str = "QM-05") -> dict:
    """Engine pairs: vào/ra ở giá mở cửa phiên sau tín hiệu.

    Giống hệt engine v2 (src/eliminated/pairs_qm05.py) nhưng dùng tên cột
    chung y_*/x_* và contract_size/min_lot của từng mã trong cặp.
    risk_pct mặc định = config.PAIRS_RISK_PCT (0,75%/cặp).
    """
    df = pairs.dropna(subset=["z", "sigma_spread"]).copy()
    fee_rate = (fee_bps + slippage_bps) / 10000.0
    beta = float(beta if beta is not None else pairs.attrs.get("beta", np.nan))
    half_life = float(half_life if half_life is not None
                      else pairs.attrs.get("half_life", np.inf))
    adf_p = float(adf_p if adf_p is not None else pairs.attrs.get("adf_p", np.nan))
    max_hold = int(4 * half_life) if np.isfinite(half_life) else 10**9
    risk_pct = config.PAIRS_RISK_PCT if risk_pct is None else risk_pct
    y_key = pairs.attrs.get("y_key", "XAUUSD")
    x_key = pairs.attrs.get("x_key", "XAGUSD")
    cs_y = config.MARKETS[y_key]["contract_size"]
    cs_x = config.MARKETS[x_key]["contract_size"]
    step_y = cs_y * config.MARKETS[y_key]["min_lot"]
    step_x = cs_x * config.MARKETS[x_key]["min_lot"]

    cash = initial_equity
    equity = initial_equity
    peak = initial_equity
    trades = []
    curve = []
    pos = None
    ks_trips = 0
    blocked_until = -1
    prev_equity = initial_equity

    def mtm_value(row, p):
        g = p["y_units"] * row["y_close"] * p["y_dir"]
        s = p["x_units"] * row["x_close"] * p["x_dir"]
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
                g_pnl = pos["y_units"] * (row["y_open"] - pos["y_entry"]) * pos["y_dir"]
                s_pnl = pos["x_units"] * (row["x_open"] - pos["x_entry"]) * pos["x_dir"]
                gross = g_pnl + s_pnl
                fee = (abs(pos["y_units"]) * row["y_open"]
                       + abs(pos["x_units"]) * row["x_open"]) * fee_rate
                cash += pos["y_units"] * row["y_open"] * pos["y_dir"] \
                    + pos["x_units"] * row["x_open"] * pos["x_dir"] - fee
                trades.append({
                    "entry_date": pos["entry_date"], "exit_date": date,
                    "direction": pos["direction"], "z_entry": pos["z_entry"],
                    "y_units": pos["y_units"], "x_units": pos["x_units"],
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
                    direction = -1  # bán Y, mua X
                elif z_prev < -config.PAIRS_Z_ENTRY:
                    direction = +1  # mua Y, bán X
                if direction != 0:
                    risk_usd = equity * risk_pct
                    n_y = risk_usd / (2 * sigma)  # notional chân Y (USD)
                    n_x = beta * n_y
                    y_units = np.floor(n_y / row["y_open"] / step_y) * step_y
                    x_units = np.floor(n_x / row["x_open"] / step_x) * step_x
                    if y_units >= step_y and x_units >= step_x:
                        g_not = y_units * row["y_open"]
                        s_not = x_units * row["x_open"]
                        entry_fee = (g_not + s_not) * fee_rate
                        cash += -direction * g_not + direction * s_not - entry_fee
                        pos = {
                            "direction": direction, "y_dir": direction,
                            "x_dir": -direction,
                            "y_units": y_units, "x_units": x_units,
                            "y_entry": row["y_open"], "x_entry": row["x_open"],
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

    if pos is not None:
        last = df.iloc[-1]
        g_pnl = pos["y_units"] * (last["y_close"] - pos["y_entry"]) * pos["y_dir"]
        s_pnl = pos["x_units"] * (last["x_close"] - pos["x_entry"]) * pos["x_dir"]
        gross = g_pnl + s_pnl
        fee = (abs(pos["y_units"]) * last["y_close"]
               + abs(pos["x_units"]) * last["x_close"]) * fee_rate
        cash += pos["y_units"] * last["y_close"] * pos["y_dir"] \
            + pos["x_units"] * last["x_close"] * pos["x_dir"] - fee
        trades.append({
            "entry_date": pos["entry_date"], "exit_date": df.index[-1],
            "direction": pos["direction"], "z_entry": pos["z_entry"],
            "y_units": pos["y_units"], "x_units": pos["x_units"],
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
        "method": pair_name, "start": df.index[0], "end": df.index[-1],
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
