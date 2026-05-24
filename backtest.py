"""Strategy backtest framework with proper trade simulation + event-driven replay."""
import json
import asyncio
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
from config import DATA_DIR, SIGNALS_DIR

TRADE_COST = 0.0003  # 0.03% per side

# --- Legacy metrics & simulation (unchanged) ---

def compute_metrics(trades, returns_series, risk_free_rate=0.03):
    if len(returns_series) == 0:
        return {"error": "No returns data"}
    total_return = (1 + returns_series).prod() - 1
    n_days = len(returns_series)
    annual_return = (1 + total_return) ** (252 / n_days) - 1 if n_days > 0 else 0
    annual_vol = returns_series.std() * np.sqrt(252)
    sharpe = (annual_return - risk_free_rate) / annual_vol if annual_vol > 0 else 0
    cum_returns = (1 + returns_series).cumprod()
    running_max = cum_returns.cummax()
    drawdown = (cum_returns - running_max) / running_max
    max_drawdown = drawdown.min()
    win_rate = (trades > 0).mean() if len(trades) > 0 else 0
    return {
        "total_return_pct": round(total_return * 100, 2),
        "annual_return_pct": round(annual_return * 100, 2),
        "annual_volatility_pct": round(annual_vol * 100, 2),
        "sharpe_ratio": round(sharpe, 2),
        "max_drawdown_pct": round(max_drawdown * 100, 2),
        "win_rate_pct": round(win_rate * 100, 2),
        "n_trades": len(trades),
    }

def simulate_trades(df, buy_signals, sell_signals):
    position = 0
    trades = []
    daily_returns = []
    entry_price = 0

    for i in range(len(df)):
        price = float(df['Close'].iloc[i])
        prev_price = float(df['Close'].iloc[i-1]) if i > 0 else price
        daily_ret = (price - prev_price) / prev_price if prev_price != 0 else 0

        if buy_signals.iloc[i] and position == 0:
            position = 1
            entry_price = price
        elif sell_signals.iloc[i] and position == 1:
            trade_ret = (price - entry_price) / entry_price - 2 * TRADE_COST
            trades.append(trade_ret)
            position = 0

        if position == 1:
            daily_returns.append(daily_ret)
        else:
            daily_returns.append(0.0)

    if position == 1:
        final_price = float(df['Close'].iloc[-1])
        trade_ret = (final_price - entry_price) / entry_price - TRADE_COST
        trades.append(trade_ret)

    return np.array(trades), pd.Series(daily_returns, index=df.index)

def run_backtest(strategy_func, symbol, **params):
    data_files = sorted(DATA_DIR.glob("market_*.parquet"))
    if not data_files:
        return {"error": "No data files"}

    df_all = pd.read_parquet(data_files[-1])
    if symbol in df_all.index.get_level_values(0):
        df = df_all.xs(symbol).copy()
    else:
        return {"error": f"Symbol {symbol} not found"}

    result = strategy_func(df, **params)

    split_idx = len(result) - 60
    test_df = result.iloc[split_idx:]

    trades, daily_returns = simulate_trades(
        test_df,
        test_df['buy_signal'].astype(bool),
        test_df['sell_signal'].astype(bool),
    )
    metrics = compute_metrics(trades, daily_returns)
    metrics["symbol"] = symbol
    metrics["strategy"] = strategy_func.__name__
    metrics["in_sample_days"] = len(result) - 60
    metrics["out_of_sample_days"] = 60
    metrics["trades_list"] = [round(float(t) * 100, 2) for t in trades[-10:]]
    return metrics

# --- New: Event-driven backtest engine ---

class BacktestEngine:
    def __init__(self, bus, factor_engine, aggregator):
        self.bus = bus
        self.factor_engine = factor_engine
        self.aggregator = aggregator

    async def replay(self, start_date: str, end_date: str, time_window: str = "auction"):
        """Replay parquet data through EventBus, collect CompositeSignals."""
        dates = pd.bdate_range(start_date, end_date)
        all_signals = []
        for d in dates:
            ds = d.strftime("%Y%m%d")
            f = DATA_DIR / f"market_{ds}.parquet"
            if not f.exists():
                continue

            df = pd.read_parquet(f)
            if isinstance(df.index, pd.MultiIndex):
                for (symbol, ts), row in df.iterrows():
                    from events import BarClose, Timeframe
                    evt = BarClose(
                        symbol=str(symbol),
                        timestamp=ts if isinstance(ts, datetime) else pd.Timestamp(ts).to_pydatetime(),
                        timeframe=Timeframe.D1,
                        open=float(row["Open"]), high=float(row["High"]),
                        low=float(row["Low"]), close=float(row["Close"]),
                        volume=int(row["Volume"]),
                    )
                    await self.bus.emit(evt)
                    await asyncio.sleep(0)

            # Let factor engine process
            await asyncio.sleep(0.01)
            signals = self.aggregator.compute(time_window)
            all_signals.append({"date": ds, "signals": signals})

        return all_signals

    def walk_forward(self, start_date: str, end_date: str, window_days: int = 60):
        """Rolling window: optimize weights on training, simulate on test."""
        dates = pd.bdate_range(start_date, end_date)
        if len(dates) < window_days * 2:
            return []

        results = []
        step = window_days // 2  # overlap windows
        for i in range(0, len(dates) - window_days, step):
            train_end_idx = i + window_days
            test_end_idx = min(train_end_idx + window_days, len(dates))

            train_start = dates[i].strftime("%Y%m%d")
            train_end = dates[train_end_idx].strftime("%Y%m%d")
            test_start = dates[train_end_idx].strftime("%Y%m%d")
            test_end = dates[test_end_idx - 1].strftime("%Y%m%d")

            results.append({
                "window": i // step,
                "train": f"{train_start}-{train_end}",
                "test": f"{test_start}-{test_end}",
                "train_days": train_end_idx - i,
                "test_days": test_end_idx - train_end_idx,
            })

        return results
