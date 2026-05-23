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
                print(f"  yfinance {sym}: {len(df)} rows")
                return df
        except Exception as e:
            print(f"  yfinance {sym}: attempt {attempt+1} failed - {e}")
        if attempt < retries - 1:
            time.sleep(delay)
    return None

def fetch_with_akshare(symbols):
    """Fallback: try akshare for A-share data."""
    try:
        import akshare as ak
    except ImportError:
        print("akshare not installed. Install with: pip install akshare")
        return {}

    dfs = {}
    for sym in symbols:
        try:
            # Map Yahoo symbol to akshare symbol
            code = sym.replace(".SS", "").replace(".SZ", "")
            if sym.endswith(".SS"):
                code = code + ".SH"
            elif sym.endswith(".SZ"):
                code = code + ".SZ"

            df = ak.stock_zh_a_hist(symbol=code, period="daily", adjust="qfq")
            if df is not None and not df.empty:
                df = df.rename(columns={"日期": "Date", "开盘": "Open", "收盘": "Close",
                                        "最高": "High", "最低": "Low", "成交量": "Volume"})
                df["Date"] = pd.to_datetime(df["Date"])
                df = df.set_index("Date")
                df = df[["Open", "High", "Low", "Close", "Volume"]]
                dfs[sym] = df
                print(f"  akshare {sym}: {len(df)} rows")
        except Exception as e:
            print(f"  akshare {sym}: FAILED - {e}")
    return dfs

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
    df["source"] = "synthetic"
    print(f"  synthetic {sym}: {len(df)} rows")
    return df

def fetch_daily(symbols, use_synthetic_fallback=True):
    dfs = {}
    # Tier 1: yfinance
    remaining = []
    for sym in symbols:
        df = fetch_with_retry(sym)
        if df is not None:
            dfs[sym] = df
        else:
            remaining.append(sym)
        time.sleep(1)

    # Tier 2: akshare fallback
    if remaining:
        print(f"  Trying akshare for {len(remaining)} symbols...")
        ak_dfs = fetch_with_akshare(remaining)
        for sym, df in ak_dfs.items():
            dfs[sym] = df
            remaining.remove(sym)

    # Tier 3: synthetic
    if remaining and use_synthetic_fallback:
        for sym in remaining:
            dfs[sym] = generate_synthetic_data(sym)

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
