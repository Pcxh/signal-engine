from factors.base import Factor

class TrendFollowing(Factor):
    name = "trend_following"
    category = "price"
    timeframe = "1d"
    version = 1

    def compute(self, event, ctx):
        df = ctx.history(event.symbol, bars=90)
        if len(df) < 60:
            return None
        fast = df['Close'].rolling(20).mean()
        slow = df['Close'].rolling(60).mean()
        diff_pct = (fast.iloc[-1] - slow.iloc[-1]) / slow.iloc[-1]
        return round(diff_pct, 6)
