import pytest
import asyncio
from datetime import datetime
from event_bus import EventBus
from events import BarClose, FactorComputed, Timeframe
from factors.engine import FactorEngine
from factors.base import FactorContext, Factor
from factors.data_provider import InMemoryDataProvider

class MockMomentumFactor:
    name = "mock_momentum"
    category = "price"
    timeframe = "1d"
    version = 1

    def compute(self, event, ctx):
        if not isinstance(event, BarClose):
            return None
        return 0.05  # always slightly bullish

@pytest.mark.asyncio
async def test_engine_emits_factor_computed():
    bus = EventBus()
    await bus.start()

    provider = InMemoryDataProvider()
    # pretend we have a registry with our mock factor
    from factors.registry import FactorRegistry
    registry = FactorRegistry()
    registry._factors["mock_momentum"] = MockMomentumFactor()

    ctx = FactorContext(provider, {}, {}, {})
    engine = FactorEngine(bus, registry, ctx)
    await engine.start()

    results = []
    async def capture(event):
        results.append(event)
    bus.subscribe(FactorComputed, capture)

    await bus.emit(BarClose(
        symbol="600519.SS", timestamp=datetime.now(),
        timeframe=Timeframe.D1,
        open=100, high=102, low=99, close=101, volume=1000000,
    ))
    await asyncio.sleep(0.02)

    assert len(results) == 1
    assert results[0].factor_name == "mock_momentum"
    assert results[0].value == 0.05
    await bus.stop()
