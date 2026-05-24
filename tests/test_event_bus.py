import pytest
import asyncio
from event_bus import EventBus
from events import MarketTick
from datetime import datetime

@pytest.mark.asyncio
async def test_subscribe_and_emit():
    bus = EventBus()
    await bus.start()
    received = []

    async def handler(event):
        received.append(event)

    bus.subscribe(MarketTick, handler)
    tick = MarketTick(symbol="600519.SS", timestamp=datetime.now(), price=100.0, volume=1000, bid=99.9, ask=100.1)
    await bus.emit(tick)
    await asyncio.sleep(0.01)
    assert len(received) == 1
    assert received[0].symbol == "600519.SS"
    await bus.stop()

@pytest.mark.asyncio
async def test_unsubscribe():
    bus = EventBus()
    await bus.start()
    received = []

    async def handler(event):
        received.append(event)

    bus.subscribe(MarketTick, handler)
    bus.unsubscribe(MarketTick, handler)
    tick = MarketTick(symbol="600519.SS", timestamp=datetime.now(), price=100.0, volume=1000, bid=99.9, ask=100.1)
    await bus.emit(tick)
    await asyncio.sleep(0.01)
    assert len(received) == 0
    await bus.stop()

@pytest.mark.asyncio
async def test_multiple_subscribers():
    bus = EventBus()
    await bus.start()
    results = []

    for i in range(3):
        async def handler(event, i=i):
            results.append(i)
        bus.subscribe(MarketTick, handler)

    tick = MarketTick(symbol="600519.SS", timestamp=datetime.now(), price=100.0, volume=1000, bid=99.9, ask=100.1)
    await bus.emit(tick)
    await asyncio.sleep(0.02)
    assert len(results) == 3
    await bus.stop()

@pytest.mark.asyncio
async def test_wildcard_subscription():
    bus = EventBus()
    await bus.start()
    received = []

    async def catch_all(event):
        received.append(type(event).__name__)

    bus.subscribe_all(catch_all)
    from events import BarClose, Timeframe
    await bus.emit(MarketTick(symbol="X", timestamp=datetime.now(), price=1, volume=1, bid=0.9, ask=1.1))
    await bus.emit(BarClose(symbol="X", timestamp=datetime.now(), timeframe=Timeframe.M1,
                             open=1, high=2, low=0.5, close=1.5, volume=100))
    await asyncio.sleep(0.01)
    assert "MarketTick" in received
    assert "BarClose" in received
    await bus.stop()
