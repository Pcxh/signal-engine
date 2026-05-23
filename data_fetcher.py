import time
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from config import A_SHARE_POOL, ETF_POOL, DATA_DIR

def fetch_with_retry(sym, retries=3, delay=5):
    for attempt in range(retries):
        try:
            ticker = yf.Ticker(sym)
            df = ticker.history(period="1y")
            if not df.empty:
                print(f"  {sym}: {len(df)} rows")
                return df
        except Exception as e:
            print(f"  {sym}: attempt {attempt+1} failed - {e}")
        if attempt < retries - 1:
            time.sleep(delay)
    return None

def generate_synthetic_data(sym, days=252):
    """Generate synthetic OHLCV data for testing when API is unavailable"""
    np.random.seed(hash(sym) % 2**31)
    price = 50.0 + abs(hash(sym)) % 200
    dates = pd.date_range(end=datetime.now(), periods=days, freq="B")
    returns = np.random.normal(0.0003, 0.015, days)
    prices = price * (1 + returns).cumprod()

    df = pd.DataFrame({
        "Open": prices * (1 + np.random.normal(0, 0.005, days)),
        "High": prices * (1 + abs(np.random.normal(0, 0.01, days))),
        "Low": prices * (1 - abs(np.random.normal(0, 0.01, days))),
        "Close": prices,
        "Volume": np.random.randint(1000000, 50000000, days),
    }, index=dates)
    print(f"  {sym}: {len(df)} rows (synthetic)")
    return df

def fetch_daily(symbols, use_synthetic_fallback=True):
    dfs = {}
    for sym in symbols:
        df = fetch_with_retry(sym)
        if df is None and use_synthetic_fallback:
            df = generate_synthetic_data(sym)
        if df is not None:
            dfs[sym] = df
        time.sleep(1)
    return dfs

def save_data(dfs):
    if not dfs:
        print("No data to save")
        return None
    today = datetime.now().strftime("%Y%m%d")
    out = DATA_DIR / f"market_{today}.parquet"
    combined = pd.concat(dfs.values(), keys=dfs.keys(), names=["symbol"])
    combined.to_parquet(out)
    print(f"Saved {len(dfs)} symbols to {out}")
    return out

def main():
    print("Fetching A-share + ETF data...")
    all_symbols = A_SHARE_POOL + ETF_POOL
    all_data = fetch_daily(all_symbols)
    save_data(all_data)

if __name__ == "__main__":
    main()
