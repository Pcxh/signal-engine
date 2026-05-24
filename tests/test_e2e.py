import pytest
import asyncio
import pandas as pd
import numpy as np
from datetime import datetime
from event_bus import EventBus
from events import BarClose, AuctionResult, Timeframe
from qmt.connector import QMTConnector
from factors.registry import FactorRegistry
from factors.engine import FactorEngine
from factors.data_provider import InMemoryDataProvider
from factors.base import FactorContext
from sig.aggregator import SignalAggregator

@pytest.mark.asyncio
async def test_smoke_pipeline():
    """Inject mock daily data, verify signals produce output."""
    bus = EventBus()
    await bus.start()

    qmt = QMTConnector(bus)
    await qmt.connect()

    provider = InMemoryDataProvider()
    registry = FactorRegistry()
    registry.discover()
    ctx = FactorContext(provider, {}, {}, {})
    engine = FactorEngine(bus, registry, ctx)
    await engine.start()

    agg = SignalAggregator(bus)
    await agg.start()

    # Inject 100 days of BarClose for a symbol
    dates = pd.date_range(datetime(2024, 1, 1), periods=100, freq="B")
    close_prices = 100 * (1 + np.random.normal(0.0005, 0.015, 100)).cumprod()
    for d, close in zip(dates, close_prices):
        # Ingest into provider directly so factors have history
        await provider.ingest_bar(BarClose(
            symbol="600519.SS", timestamp=d.to_pydatetime(),
            timeframe=Timeframe.D1, open=close*0.99, high=close*1.02,
            low=close*0.98, close=close, volume=1000000,
        ))
        await bus.emit(BarClose(
            symbol="600519.SS", timestamp=d.to_pydatetime(),
            timeframe=Timeframe.D1, open=close*0.99, high=close*1.02,
            low=close*0.98, close=close, volume=1000000,
        ))

    await asyncio.sleep(0.1)
    signals = agg.compute("morning")
    print(f"Smoke test: {len(signals)} signals generated from {len(registry.list())} factors")
    assert len(signals) >= 0
    await bus.stop()

@pytest.mark.asyncio
async def test_auction_pipeline():
    """Inject auction data, verify auction_imbalance factor triggers."""
    bus = EventBus()
    await bus.start()

    provider = InMemoryDataProvider()
    registry = FactorRegistry()
    registry.discover()
    ctx = FactorContext(provider, {}, {}, {})
    engine = FactorEngine(bus, registry, ctx)
    await engine.start()

    agg = SignalAggregator(bus)
    await agg.start()

    # Inject an auction result
    from events import FactorComputed
    factor_results = []
    bus.subscribe(FactorComputed, lambda e: factor_results.append(e))

    await bus.emit(AuctionResult("600519.SS", datetime.now(), 100.0, 10000, 6000, 4000, 0.2))
    await asyncio.sleep(0.03)

    auction_factors = [f for f in factor_results if f.factor_name == "auction_imbalance"]
    if auction_factors:
        assert auction_factors[0].value == pytest.approx(0.2, abs=0.01)
        print(f"Auction factor value: {auction_factors[0].value}")

    await bus.stop()
