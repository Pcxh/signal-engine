from dataclasses import dataclass
from typing import Protocol, Optional
import pandas as pd

class Factor(Protocol):
    name: str
    category: str       # "price" | "flow" | "event" | "fundamental"
    timeframe: str      # "tick" | "1m" | "5m" | "1d"
    version: int

    def compute(self, event, context: "FactorContext") -> Optional[float]:
        """Return z-score or None (not triggered by this event)."""
        ...

@dataclass
class FactorContext:
    """Data access for factors. Decouples factors from data source."""
    _history_provider: object  # injected by engine
    _factor_cache: dict       # {factor_name: {symbol: latest_value}}
    _fundamentals: dict       # {symbol: {pe, roe, ...}}
    _sector_map: dict         # {symbol: sector_name}

    def history(self, symbol: str, bars: int = 60) -> pd.DataFrame:
        return self._history_provider.get_history(symbol, bars)

    def factor(self, name: str, symbol: str) -> Optional[float]:
        return self._factor_cache.get(name, {}).get(symbol)

    def fundamentals(self, symbol: str) -> dict:
        return self._fundamentals.get(symbol, {})

    def sector(self, symbol: str) -> str:
        return self._sector_map.get(symbol, "unknown")
