import json
import pandas as pd
import numpy as np
from datetime import datetime
from config import DATA_DIR, SIGNALS_DIR

def compute_metrics(returns, risk_free_rate=0.03):
    if len(returns) == 0:
        return {"error": "No returns data"}

    total_return = (1 + returns).prod() - 1
    annual_return = (1 + total_return) ** (252 / len(returns)) - 1
    annual_vol = returns.std() * np.sqrt(252)
    sharpe = (annual_return - risk_free_rate) / annual_vol if annual_vol > 0 else 0

    cum_returns = (1 + returns).cumprod()
    running_max = cum_returns.cummax()
    drawdown = (cum_returns - running_max) / running_max
    max_drawdown = drawdown.min()
    win_rate = (returns > 0).mean()

    return {
        "total_return": round(total_return * 100, 2),
        "annual_return": round(annual_return * 100, 2),
        "annual_volatility": round(annual_vol * 100, 2),
        "sharpe_ratio": round(sharpe, 2),
        "max_drawdown": round(max_drawdown * 100, 2),
        "win_rate": round(win_rate * 100, 2),
        "n_trades": len(returns),
    }

def run_backtest(strategy_func, symbol="510300.SS", **params):
    data_files = sorted(DATA_DIR.glob("market_*.parquet"))
    if not data_files:
        return {"error": "No data files"}

    df = pd.read_parquet(data_files[-1])
    try:
        df = df.xs(symbol)
    except KeyError:
        return {"error": f"Symbol {symbol} not found"}

    result = strategy_func(df, **params)
    result['returns'] = result['Close'].pct_change()
    returns = result['returns'].dropna()

    metrics = compute_metrics(returns)
    metrics["symbol"] = symbol
    metrics["strategy"] = strategy_func.__name__
    return metrics

def main():
    from strategies.trend_following import generate_signals as trend_sig
    from strategies.mean_reversion import generate_signals as mean_rev_sig

    results = {}
    symbols = ["510300.SS", "510050.SS", "000858.SZ"]

    for sym in symbols:
        r = run_backtest(trend_sig, sym)
        results[f"trend_{sym}"] = r
        if "error" not in r:
            print(f"trend_{sym}: Sharpe={r['sharpe_ratio']}, MaxDD={r['max_drawdown']}%")

        r = run_backtest(mean_rev_sig, sym)
        results[f"meanrev_{sym}"] = r
        if "error" not in r:
            print(f"meanrev_{sym}: Sharpe={r['sharpe_ratio']}, MaxDD={r['max_drawdown']}%")

    SIGNALS_DIR.mkdir(parents=True, exist_ok=True)
    out = SIGNALS_DIR / f"backtest_{datetime.now().strftime('%Y%m%d')}.json"
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Backtest saved: {out}")

if __name__ == "__main__":
    main()
