import pytest
import asyncio
import pandas as pd
from datetime import datetime
from event_bus import EventBus
from events import BarClose, AuctionResult, FactorComputed, Timeframe
from factors.engine import FactorEngine
from factors.registry import FactorRegistry
from factors.data_provider import InMemoryDataProvider
from factors.base import FactorContext

def build_context_with_history(symbol, periods=100):
    provider = InMemoryDataProvider(max_bars=200)
    import numpy as np
    prices = 100 * (1 + np.random.normal(0.0005, 0.015, periods)).cumprod()
    for i in range(periods):
        provider._data[symbol].append({
            "Open": prices[i] * 0.99,
            "High": prices[i] * 1.02,
            "Low": prices[i] * 0.98,
            "Close": prices[i],
            "Volume": 1000000,
        })
    return FactorContext(provider, {}, {}, {})

def test_trend_following_factor():
    from factors.library.price.trend_following import TrendFollowing
    factor = TrendFollowing()
    assert factor.name == "trend_following"
    assert factor.category == "price"
    assert factor.version == 1

    ctx = build_context_with_history("600519.SS", 100)
    event = BarClose("600519.SS", datetime.now(), Timeframe.D1, 100, 102, 99, 101, 1000000)
    result = factor.compute(event, ctx)
    assert result is not None
    assert isinstance(result, float)

def test_mean_reversion_factor():
    from factors.library.price.mean_reversion import MeanReversion
    factor = MeanReversion()
    assert factor.name == "mean_reversion"

    ctx = build_context_with_history("600519.SS", 100)
    event = BarClose("600519.SS", datetime.now(), Timeframe.D1, 100, 102, 99, 101, 1000000)
    result = factor.compute(event, ctx)
    assert result is not None
    assert isinstance(result, float)

def test_momentum_factor():
    from factors.library.price.momentum import Momentum
    factor = Momentum()
    assert factor.name == "momentum"

    ctx = build_context_with_history("600519.SS", 100)
    event = BarClose("600519.SS", datetime.now(), Timeframe.D1, 100, 102, 99, 101, 1000000)
    result = factor.compute(event, ctx)
    assert result is not None
    assert isinstance(result, float)

def test_auction_imbalance_factor():
    from factors.library.price.auction_imbalance import AuctionImbalance
    factor = AuctionImbalance()
    assert factor.name == "auction_imbalance"

    ctx = FactorContext(None, {}, {}, {})
    auction = AuctionResult("600519.SS", datetime.now(), 100.0, 10000, 6000, 4000, 0.2)
    result = factor.compute(auction, ctx)
    assert result == pytest.approx(0.2, abs=0.01)

def test_auction_imbalance_ignores_barclose():
    from factors.library.price.auction_imbalance import AuctionImbalance
    factor = AuctionImbalance()
    ctx = FactorContext(None, {}, {}, {})
    event = BarClose("600519.SS", datetime.now(), Timeframe.D1, 100, 102, 99, 101, 1000000)
    result = factor.compute(event, ctx)
    assert result is None

def test_auction_imbalance_zero_volume():
    from factors.library.price.auction_imbalance import AuctionImbalance
    factor = AuctionImbalance()
    ctx = FactorContext(None, {}, {}, {})
    auction = AuctionResult("600519.SS", datetime.now(), 100.0, 0, 0, 0, 0.0)
    result = factor.compute(auction, ctx)
    assert result is None

def test_registry_discovers_factors():
    registry = FactorRegistry()
    registry.discover()
    names = registry.list()
    assert "trend_following" in names
    assert "mean_reversion" in names
    assert "momentum" in names
    assert "auction_imbalance" in names
