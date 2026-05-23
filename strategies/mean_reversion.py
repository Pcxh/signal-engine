import pandas as pd
import numpy as np

def generate_signals(df, period=20, num_std=2.0):
    df = df.copy()
    df['sma'] = df['Close'].rolling(period).mean()
    df['std'] = df['Close'].rolling(period).std()
    df['upper'] = df['sma'] + num_std * df['std']
    df['lower'] = df['sma'] - num_std * df['std']

    df['buy_signal'] = (df['Close'] <= df['lower']).astype(int)
    df['sell_signal'] = (df['Close'] >= df['upper']).astype(int)

    return df
