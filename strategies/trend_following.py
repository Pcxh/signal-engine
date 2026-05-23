import pandas as pd
import numpy as np

def generate_signals(df, fast_period=20, slow_period=60):
    df = df.copy()
    df['ma_fast'] = df['Close'].rolling(fast_period).mean()
    df['ma_slow'] = df['Close'].rolling(slow_period).mean()

    df['signal'] = 0
    df.loc[df['ma_fast'] > df['ma_slow'], 'signal'] = 1
    df.loc[df['ma_fast'] < df['ma_slow'], 'signal'] = -1

    df['position'] = df['signal'].diff()
    df['buy_signal'] = (df['position'] == 2).astype(int)
    df['sell_signal'] = (df['position'] == -2).astype(int)

    return df
