from factors.base import Factor

class MeanReversion(Factor):
    name = "mean_reversion"
    category = "price"
    timeframe = "1d"
    version = 1

    def compute(self, event, ctx):
        df = ctx.history(event.symbol, bars=60)
        if len(df) < 20:
            return None
        sma = df['Close'].rolling(20).mean()
        std = df['Close'].rolling(20).std()
        last_close = df['Close'].iloc[-1]
        if std.iloc[-1] == 0:
            return None
        z = (last_close - sma.iloc[-1]) / std.iloc[-1]
        return round(-z, 6)  # negative z = oversold (buy signal), positive z = overbought
