from factors.base import Factor

class Momentum(Factor):
    name = "momentum"
    category = "price"
    timeframe = "1d"
    version = 1

    def compute(self, event, ctx):
        df = ctx.history(event.symbol, bars=80)
        if len(df) < 60:
            return None
        returns = df['Close'].pct_change()
        mom_60d = (df['Close'].iloc[-1] / df['Close'].iloc[-60] - 1) if len(df) >= 60 else 0
        mom_20d = (df['Close'].iloc[-1] / df['Close'].iloc[-20] - 1) if len(df) >= 20 else 0
        acceleration = mom_20d - mom_60d
        return round(acceleration, 6)
