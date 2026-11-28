"""Engine backtest trung thực cho 1 tài sản (long-only) trên nến ngày.
Nguyên tắc chống look-ahead (theo TCU):
- Tín hiệu tính trên nến ĐÃ ĐÓNG phiên t chỉ được khớp ở giá MỞ CỬA phiên
  t+1. Engine không bao giờ dùng Close[t] để vào/thoát trong phiên t.
- SL kiểm tra bằng Low/High trong phiên (khớp tại đúng giá SL).
- Phí + trượt giá trừ vào vốn ở cả hai chiều.
- Kill switch -2%/ngày: chạm ngưỡng thì đóng vị thế ở phiên mở cửa sau
  và cấm mở lệnh mới trong phiên tiếp theo.
"""

from dataclasses import dataclass, field
import math

import numpy as np
import pandas as pd

from . import config
from .risk_manager import KillSwitch, lots_from_risk
from .swap import swap_per_night


@dataclass
class Trade:
    entry_date: pd.Timestamp
    exit_date: pd.Timestamp
    entry_price: float
    exit_price: float
    lots: float
    units: float
    entry_reason: str
    exit_reason: str
    pnl_gross: float
    fees: float
    pnl_net: float
    hold_days: int


@dataclass
class BacktestResult:
    method: str
    fee_label: str
    start: pd.Timestamp
    end: pd.Timestamp
    initial_equity: float
    final_equity: float
    total_return: float
    cagr: float
    max_drawdown: float
    sharpe: float
    win_rate: float
    profit_factor: float
    n_trades: int
    n_wins: int
    n_losses: int
    avg_win: float
    avg_loss: float
    avg_hold_days: float
    max_consec_losses: int
    exposure_pct: float
    kill_switch_trips: int
    trades: list = field(default_factory=list)
    equity_curve: pd.Series = None


def _metrics(equity_curve: pd.Series, trades: list, initial: float,
             n_bars: int) -> dict:
    """Tính các chỉ số hiệu năng từ equity curve và danh sách lệnh."""
    total_return = equity_curve.iloc[-1] / initial - 1.0
    years = max(len(equity_curve) / 252.0, 1e-9)
    cagr = (equity_curve.iloc[-1] / initial) ** (1.0 / years) - 1.0
    running_max = equity_curve.cummax()
    dd = equity_curve / running_max - 1.0
    max_dd = dd.min()
    daily_ret = equity_curve.pct_change().dropna()
    sharpe = (daily_ret.mean() / daily_ret.std() * np.sqrt(252)
              if daily_ret.std() > 0 else 0.0)
    wins = [t for t in trades if t.pnl_net > 0]
    losses = [t for t in trades if t.pnl_net <= 0]
    n = len(trades)
    win_rate = len(wins) / n if n else 0.0
    gross_win = sum(t.pnl_net for t in wins)
    gross_loss = abs(sum(t.pnl_net for t in losses))
    profit_factor = gross_win / gross_loss if gross_loss > 0 else float("inf")
    avg_win = gross_win / len(wins) if wins else 0.0
    avg_loss = -gross_loss / len(losses) if losses else 0.0
    avg_hold = float(np.mean([t.hold_days for t in trades])) if trades else 0.0
    # Chuỗi thua liên tiếp dài nhất
    max_cl, cur = 0, 0
    for t in trades:
        cur = cur + 1 if t.pnl_net <= 0 else 0
        max_cl = max(max_cl, cur)
    return {
        "total_return": total_return, "cagr": cagr, "max_drawdown": max_dd,
        "sharpe": sharpe, "win_rate": win_rate, "profit_factor": profit_factor,
        "n_trades": n, "n_wins": len(wins), "n_losses": len(losses),
        "avg_win": avg_win, "avg_loss": avg_loss, "avg_hold_days": avg_hold,
        "max_consec_losses": max_cl,
    }


def run_backtest(sig: pd.DataFrame, method: str, fee_label: str,
                 fee_bps: float, initial_equity: float = config.INITIAL_EQUITY,
                 contract_size: float = 100.0, min_lot: float = 0.01,
                 slippage_bps: float = config.SLIPPAGE_BPS,
                 slippage_usd: float | None = None,
                 swap_scenario: str | None = None,
                 market_key: str = "XAUUSD") -> BacktestResult:
    """Chạy backtest trên DataFrame tín hiệu đã chuẩn bị.

    Yêu cầu các cột: Open/High/Low/Close, enter, exit, sl_dist, vol_factor,
    risk_pct. Cột tuỳ chọn: max_hold_days, halve_on_dd.

    Trượt giá: mặc định dùng `slippage_bps` (2 bp mỗi chiều, theo % giá).
    Nếu truyền `slippage_usd` (USD/oz mỗi chiều) thì dùng giá trị tuyệt đối
    đó thay cho slippage_bps — dùng cho phân tích độ nhạy trượt giá
    0 / 5 / 10 USD/oz.
    Swap: nếu truyền swap_scenario ("low"/"mid"/"high", xem src/swap.py)
    thì mỗi đêm giữ vị thế qua ngày sẽ trừ/cộng swap vào tiền mặt (x3 vào
    ngày quy định của thị trường). Swap tính THÊM vào phí bp của TCU.
    """
    df = sig.dropna(subset=["enter", "exit", "sl_dist", "vol_factor"]).copy()
    df = df[df["sl_dist"] > 0]
    dates = df.index
    cash = initial_equity
    equity = initial_equity
    peak = initial_equity
    position = None  # dict(entry_price, units, lots, sl_price, entry_date, hold_days)
    trades: list[Trade] = []
    curve = []
    ks = KillSwitch()
    ks_trips = 0
    blocked_until_idx = -1
    prev_close_equity = initial_equity
    in_position_days = 0

    fee_rate_bps = fee_bps / 10000.0

    def _fee(units: float, price: float) -> float:
        """Phí một chiều: phí theo bp trên notional + trượt giá.

        Trượt giá mặc định tính theo bp của giá; nếu slippage_usd được
        truyền thì tính theo USD/oz tuyệt đối (mỗi đơn vị 1 USD/oz).
        """
        fee = units * price * fee_rate_bps
        if slippage_usd is not None:
            fee += units * slippage_usd
        else:
            fee += units * price * slippage_bps / 10000.0
        return fee

    for i in range(len(df)):
        row = df.iloc[i]
        date = dates[i]

        # --- đầu phiên: kill switch khóa lệnh mới nếu hôm trước vừa chạm ---
        if i == 0:
            ks.new_day(equity)

        # --- xử lý thoát lệnh đang mở ---
        if position is not None:
            in_position_days += 1
            exit_price, exit_reason = None, None
            # 1) SL chạm trong phiên (kiểm tra Low) — ưu tiên trước tín hiệu
            if row["Low"] <= position["sl_price"]:
                exit_price, exit_reason = position["sl_price"], "stop_loss"
            # 2) Tín hiệu thoát ở phiên trước -> khớp giá mở cửa phiên này
            elif i > 0 and bool(df.iloc[i - 1]["exit"]):
                exit_price, exit_reason = row["Open"], "signal"
            # 3) Time stop QM-04: giữ đủ số phiên -> thoát giá mở cửa
            elif ("max_hold_days" in df.columns
                  and pd.notna(row.get("max_hold_days"))
                  and in_position_days >= int(row["max_hold_days"])):
                exit_price, exit_reason = row["Open"], "time_stop"
            # 4) Kill switch đã chạm hôm trước -> đóng ở giá mở cửa
            elif i <= blocked_until_idx:
                exit_price, exit_reason = row["Open"], "kill_switch"

            if exit_price is not None:
                units = position["units"]
                gross = units * (exit_price - position["entry_price"])
                fee = _fee(units, exit_price)
                cash += units * exit_price - fee
                trades.append(Trade(
                    entry_date=position["entry_date"], exit_date=date,
                    entry_price=position["entry_price"], exit_price=exit_price,
                    lots=position["lots"], units=units,
                    entry_reason=position["entry_reason"], exit_reason=exit_reason,
                    pnl_gross=gross, fees=position["entry_fee"] + fee,
                    pnl_net=gross - position["entry_fee"] - fee,
                    hold_days=in_position_days))
                position = None
                in_position_days = 0

        # --- xử lý vào lệnh mới (chỉ khi đang flat) ---
        if position is None and i > 0 and bool(df.iloc[i - 1]["enter"]):
            if i > blocked_until_idx:
                prev = df.iloc[i - 1]
                entry = row["Open"]
                sl_price = entry - float(prev["sl_dist"])
                risk_pct = float(prev["risk_pct"])
                # Giảm 50% quy mô khi drawdown -10% (QM-02 / QM-06)
                if bool(prev.get("halve_on_dd", False)) and peak > 0:
                    dd_now = equity / peak - 1.0
                    if dd_now <= config.DRAWDOWN_HALVE:
                        risk_pct *= 0.5
                lots = lots_from_risk(equity, risk_pct, entry, sl_price,
                                      contract_size, min_lot)
                # Vol targeting: nhân hệ số vol (<= 1)
                decimals = max(2, -int(math.floor(math.log10(min_lot)))) if min_lot < 1 else 0
                lots = np.floor(lots * float(prev["vol_factor"]) / min_lot) * min_lot
                lots = round(float(lots), decimals)
                notional = lots * contract_size * entry
                # Cáp phơi nhiễm tối đa 100% vốn
                max_notional = equity * config.MAX_EXPOSURE_PCT
                if notional > max_notional:
                    lots = np.floor(max_notional / (contract_size * entry)
                                    / min_lot) * min_lot
                    lots = round(float(lots), decimals)
                    notional = lots * contract_size * entry
                if lots >= min_lot:
                    units = lots * contract_size
                    entry_fee = _fee(units, entry)
                    cash -= notional + entry_fee
                    position = {
                        "entry_price": entry, "units": units, "lots": lots,
                        "sl_price": sl_price, "entry_date": date,
                        "entry_reason": "signal", "entry_fee": entry_fee,
                    }
                    in_position_days = 0

        # --- chốt vốn cuối phiên theo giá đóng ---
        mtm = position["units"] * row["Close"] if position else 0.0
        equity = cash + mtm
        # --- swap qua đêm (nếu bật kịch bản): trừ/cộng vào tiền mặt ---
        if swap_scenario is not None and position is not None:
            sw = swap_per_night(market_key, swap_scenario, +1,
                                position["lots"],
                                position["units"] * row["Close"], date)
            cash += sw
            equity = cash + mtm
        peak = max(peak, equity)
        curve.append(equity)

        # --- kill switch: tính lỗ trong ngày theo vốn chốt phiên ---
        daily_ret = equity / prev_close_equity - 1.0
        if daily_ret <= config.KILL_SWITCH_DAILY:
            ks_trips += 1
            # Đóng vị thế ở phiên mở cửa sau và cấm mở lệnh mới 1 phiên
            blocked_until_idx = i + 1
            ks.new_day(equity)
        prev_close_equity = equity

    # --- chốt vị thế còn mở ở giá đóng cửa cuối cửa sổ ---
    # Nếu không làm vậy, lệnh đang mở sẽ không được đếm vào số lệnh/win rate
    # trong khi vốn MTM của nó vẫn tính vào return (sai lệch báo cáo,
    # đặc biệt ở các cửa sổ walk-forward).
    if position is not None:
        last = df.iloc[-1]
        units = position["units"]
        gross = units * (last["Close"] - position["entry_price"])
        fee = _fee(units, float(last["Close"]))
        cash += units * last["Close"] - fee
        trades.append(Trade(
            entry_date=position["entry_date"], exit_date=dates[-1],
            entry_price=position["entry_price"], exit_price=float(last["Close"]),
            lots=position["lots"], units=units,
            entry_reason=position["entry_reason"], exit_reason="window_end",
            pnl_gross=gross, fees=position["entry_fee"] + fee,
            pnl_net=gross - position["entry_fee"] - fee,
            hold_days=in_position_days))
        position = None
        curve[-1] = cash  # vốn cuối = tiền mặt sau khi chốt (khớp MTM)

    equity_curve = pd.Series(curve, index=dates)
    m = _metrics(equity_curve, trades, initial_equity, len(df))
    exposure = (sum(t.hold_days for t in trades) / max(len(df), 1)
                if trades else 0.0)
    return BacktestResult(
        method=method, fee_label=fee_label, start=dates[0], end=dates[-1],
        initial_equity=initial_equity, final_equity=float(equity_curve.iloc[-1]),
        total_return=m["total_return"], cagr=m["cagr"],
        max_drawdown=m["max_drawdown"], sharpe=m["sharpe"],
        win_rate=m["win_rate"], profit_factor=m["profit_factor"],
        n_trades=m["n_trades"], n_wins=m["n_wins"], n_losses=m["n_losses"],
        avg_win=m["avg_win"], avg_loss=m["avg_loss"],
        avg_hold_days=m["avg_hold_days"],
        max_consec_losses=m["max_consec_losses"], exposure_pct=exposure,
        kill_switch_trips=ks_trips, trades=trades, equity_curve=equity_curve)


def buy_and_hold(df: pd.DataFrame,
                 initial_equity: float = config.INITIAL_EQUITY) -> dict:
    """Benchmark mua-và-giữ: mua ở giá mở cửa phiên đầu, giữ tới đóng cuối."""
    clean = df.dropna(subset=["Close"])
    first_open = clean.iloc[0]["Open"]
    last_close = clean.iloc[-1]["Close"]
    total_return = last_close / first_open - 1.0
    years = max(len(clean) / 252.0, 1e-9)
    cagr = (last_close / first_open) ** (1.0 / years) - 1.0
    curve = clean["Close"] / first_open * initial_equity
    dd = (curve / curve.cummax() - 1.0).min()
    daily_ret = curve.pct_change().dropna()
    sharpe = (daily_ret.mean() / daily_ret.std() * np.sqrt(252)
              if daily_ret.std() > 0 else 0.0)
    return {"total_return": total_return, "cagr": cagr, "max_drawdown": dd,
            "sharpe": sharpe, "start": clean.index[0], "end": clean.index[-1]}
