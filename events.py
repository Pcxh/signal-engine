from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional

class Timeframe(str, Enum):
    TICK = "tick"
    M1 = "1m"
    M5 = "5m"
    D1 = "1d"

class Action(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"

@dataclass
class MarketTick:
    symbol: str
    timestamp: datetime
    price: float
    volume: int
    bid: float
    ask: float

@dataclass
class AuctionResult:
    symbol: str
    timestamp: datetime
    open_price: float
    auction_volume: int
    bid_volume: int
    ask_volume: int
    imbalance_ratio: float  # (bid - ask) / (bid + ask)

@dataclass
class BarClose:
    symbol: str
    timestamp: datetime
    timeframe: Timeframe
    open: float
    high: float
    low: float
    close: float
    volume: int

@dataclass
class FactorComputed:
    symbol: str
    factor_name: str
    category: str
    value: float  # z-score standardized
    timestamp: datetime
    metadata: dict = field(default_factory=dict)

@dataclass
class CompositeSignal:
    symbol: str
    score: float  # [-1, +1]
    confidence: float  # [0, 1]
    time_window: str
    factors: dict  # {factor_name: z_score}
    timestamp: datetime

@dataclass
class RiskDecision:
    symbol: str
    action: Action
    position_pct: float
    stop_loss: Optional[float]
    reason: str
    timestamp: datetime
    originating_signal: CompositeSignal

@dataclass
class OrderEvent:
    symbol: str
    direction: Action  # BUY or SELL
    quantity: int  # shares, must be multiple of 100 for A-share
    price_type: str  # "market" or "limit"
    limit_price: Optional[float] = None
    timestamp: Optional[datetime] = None

@dataclass
class SystemEvent:
    event_type: str  # "connected", "disconnected", "shutdown"
    message: str
    timestamp: datetime
