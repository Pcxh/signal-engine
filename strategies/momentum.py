"""Momentum rotation strategy: compare recent performance to rank assets."""
import numpy as np

def generate_signals(df, lookback=60, top_n=1):
    df = df.copy()
    df['momentum'] = df['Close'].pct_change(lookback)
    df['ma_momentum'] = df['momentum'].rolling(20).mean()
    df['momentum_diff'] = df['momentum'] - df['ma_momentum']

    df['buy_signal'] = ((df['momentum'] > 0) & (df['momentum_diff'] > 0)).astype(int)
    df['sell_signal'] = ((df['momentum'] < 0)).astype(int)

    return df
