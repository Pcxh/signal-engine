"""Strategy backtest framework with proper trade simulation."""
import json
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
from config import DATA_DIR, SIGNALS_DIR

TRADE_COST = 0.0003  # 0.03% per side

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
    """Simulate trades strictly following buy/sell signals with costs."""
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

    # Split: train on all but last 60 days, test on last 60
    split_idx = len(result) - 60
    train_df = result.iloc[:split_idx]
    test_df = result.iloc[split_idx:]

    # Simulate on test set
    trades, daily_returns = simulate_trades(
        test_df,
        test_df['buy_signal'].astype(bool),
        test_df['sell_signal'].astype(bool),
    )
    metrics = compute_metrics(trades, daily_returns)
    metrics["symbol"] = symbol
    metrics["strategy"] = strategy_func.__name__
    metrics["in_sample_days"] = len(train_df)
    metrics["out_of_sample_days"] = len(test_df)
    metrics["trades_list"] = [round(float(t) * 100, 2) for t in trades[-10:]]
    return metrics

def main():
    from strategies.trend_following import generate_signals as trend_sig
    from strategies.mean_reversion import generate_signals as mean_rev_sig
    from strategies.momentum import generate_signals as momentum_sig

    results = {}
    for sym in ["510300.SS", "510050.SS", "159915.SZ", "512880.SS"]:
        for name, func in [("trend", trend_sig), ("meanrev", mean_rev_sig), ("momentum", momentum_sig)]:
            key = f"{name}_{sym}"
            print(f"Backtesting {key}...")
            results[key] = run_backtest(func, sym)
            m = results[key]
            if "sharpe_ratio" in m:
                print(f"  Sharpe={m['sharpe_ratio']}, WinRate={m['win_rate_pct']}%, Trades={m['n_trades']}")

    SIGNALS_DIR.mkdir(parents=True, exist_ok=True)
    out = SIGNALS_DIR / f"backtest_{datetime.now().strftime('%Y%m%d')}.json"
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Backtest saved to {out}")

if __name__ == "__main__":
    main()
