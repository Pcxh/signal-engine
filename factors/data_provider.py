import pandas as pd
from collections import defaultdict
from events import BarClose

class InMemoryDataProvider:
    """Keeps rolling OHLCV history in memory for FactorContext.history()."""
    def __init__(self, max_bars: int = 200):
        self.max_bars = max_bars
        self._data: dict[str, list[dict]] = defaultdict(list)

    async def ingest_bar(self, event: BarClose):
        row = {
            "Open": event.open, "High": event.high,
            "Low": event.low, "Close": event.close,
            "Volume": event.volume,
        }
        self._data[event.symbol].append(row)
        if len(self._data[event.symbol]) > self.max_bars:
            self._data[event.symbol] = self._data[event.symbol][-self.max_bars:]

    def get_history(self, symbol: str, bars: int = 60) -> pd.DataFrame:
        rows = self._data.get(symbol, [])
        if not rows:
            return pd.DataFrame(columns=["Open", "High", "Low", "Close", "Volume"])
        df = pd.DataFrame(rows)
        return df.tail(bars)
