import pytest
import asyncio
from datetime import datetime
from event_bus import EventBus
from events import FactorComputed, CompositeSignal
from sig.aggregator import SignalAggregator

@pytest.mark.asyncio
async def test_aggregator_computes_weighted_score():
    bus = EventBus()
    await bus.start()

    agg = SignalAggregator(bus, {"f1": 1.0, "f2": 1.0})
    await agg.start()

    await agg._on_factor(FactorComputed("600519", "f1", "price", 1.0, datetime.now()))
    await agg._on_factor(FactorComputed("600519", "f2", "price", -0.5, datetime.now()))

    results = agg.compute("auction")
    assert len(results) == 1
    assert results[0].score > 0
    assert results[0].symbol == "600519"
    assert "f1" in results[0].factors
    assert "f2" in results[0].factors
    await bus.stop()

@pytest.mark.asyncio
async def test_aggregator_sorts_by_score():
    bus = EventBus()
    await bus.start()

    agg = SignalAggregator(bus)
    await agg.start()

    await agg._on_factor(FactorComputed("A", "f1", "price", 0.2, datetime.now()))
    await agg._on_factor(FactorComputed("B", "f1", "price", 0.8, datetime.now()))
    await agg._on_factor(FactorComputed("C", "f1", "price", -0.3, datetime.now()))

    results = agg.compute("morning")
    assert len(results) == 3
    assert results[0].symbol == "B"
    assert results[1].symbol == "A"
    assert results[2].symbol == "C"
    await bus.stop()

@pytest.mark.asyncio
async def test_aggregator_uses_time_weights():
    bus = EventBus()
    await bus.start()

    agg = SignalAggregator(bus)
    await agg.start()

    # price=1.0, fundamental=0.0 → morning (price_w=0.30, fund_w=0.10) vs afternoon (price_w=0.25, fund_w=0.30)
    await agg._on_factor(FactorComputed("X", "trend", "price", 1.0, datetime.now()))
    await agg._on_factor(FactorComputed("X", "pe", "fundamental", 0.0, datetime.now()))
    morning = agg.compute("morning")[0]

    await agg._on_factor(FactorComputed("X", "trend", "price", 1.0, datetime.now()))
    await agg._on_factor(FactorComputed("X", "pe", "fundamental", 0.0, datetime.now()))
    afternoon = agg.compute("afternoon")[0]

    # Morning: price weight higher → score closer to 1.0. Afternoon: fund weight up → score pulled toward 0.0
    assert morning.score > afternoon.score
    await bus.stop()

@pytest.mark.asyncio
async def test_aggregator_emits_composite_signal():
    bus = EventBus()
    await bus.start()

    agg = SignalAggregator(bus)
    await agg.start()

    received = []
    bus.subscribe(CompositeSignal, lambda e: received.append(e))

    agg.compute("auction")  # empty, clear pending
    await agg._on_factor(FactorComputed("600519", "f1", "price", 0.5, datetime.now()))
    signals = agg.compute("auction")

    assert len(signals) == 1
    assert signals[0].confidence > 0
    await bus.stop()
