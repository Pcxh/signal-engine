import numpy as np

class RegimeDetector:
    """Detects bull/bear/ranging from index (510300.SS) history."""

    def detect(self, ctx, index_symbol: str = "510300.SS") -> str:
        df = ctx.history(index_symbol, bars=60)
        if len(df) < 60:
            return "unknown"
        ma20 = df['Close'].rolling(20).mean()
        ma60 = df['Close'].rolling(60).mean()
        returns = df['Close'].pct_change().dropna()
        vol = returns.rolling(20).std().iloc[-1]
        trend = (ma20.iloc[-1] - ma60.iloc[-1]) / ma60.iloc[-1]
        if trend > 0.03:
            return "bull"
        elif trend < -0.03:
            return "bear"
        else:
            return "ranging" if vol > returns.std() else "quiet"
