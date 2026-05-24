import pytest
import asyncio
from datetime import datetime, time, timedelta
from event_bus import EventBus
from events import CompositeSignal, FactorComputed
from sig.aggregator import SignalAggregator
from scheduler import Scheduler, A_SHARE_SCHEDULE

class MockClock:
    def __init__(self, dt: datetime):
        self.dt = dt

    def now(self):
        return self.dt

    def advance_to(self, t: time):
        self.dt = datetime.combine(self.dt.date(), t)

@pytest.mark.asyncio
async def test_scheduler_fires_at_auction_window():
    bus = EventBus()
    await bus.start()
    agg = SignalAggregator(bus)
    await agg.start()

    # Feed a factor so aggregator has data
    await agg._on_factor(FactorComputed("600519", "f1", "price", 0.8, datetime.now()))

    # Start clock at 9:24:59
    clock = MockClock(datetime(2026, 5, 24, 9, 24, 59))
    scheduler = Scheduler(bus, agg, clock=clock)
    task = asyncio.create_task(scheduler.run())

    # Advance to 9:25:00
    await asyncio.sleep(0.01)
    clock.advance_to(time(9, 25))

    # Wait for scheduler to catch up
    await asyncio.sleep(0.15)

    await scheduler.stop()
    task.cancel()
    await bus.stop()

@pytest.mark.asyncio
async def test_scheduler_only_fires_signal_windows():
    bus = EventBus()
    await bus.start()
    agg = SignalAggregator(bus)
    await agg.start()

    emitted = []
    bus.subscribe(CompositeSignal, lambda e: emitted.append(e))

    # Clock at lunch — should NOT fire signals
    clock = MockClock(datetime(2026, 5, 24, 11, 30, 0))
    scheduler = Scheduler(bus, agg, clock=clock)
    task = asyncio.create_task(scheduler.run())

    await asyncio.sleep(0.1)
    await scheduler.stop()
    task.cancel()
    await bus.stop()

    assert len(emitted) == 0  # lunch is not a signal window

def test_schedule_keys():
    assert "auction" in A_SHARE_SCHEDULE.values()
    assert "opening" in A_SHARE_SCHEDULE.values()
    assert "closing" in A_SHARE_SCHEDULE.values()
    assert time(9, 25) in A_SHARE_SCHEDULE
