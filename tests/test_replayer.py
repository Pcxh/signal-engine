import pytest
import asyncio
from event_bus import EventBus
from events import BarClose, SystemEvent
from qmt.replayer import DataReplayer

@pytest.mark.asyncio
async def test_replayer_emits_bar_events():
    bus = EventBus()
    await bus.start()
    bar_events = []

    async def capture_bar(event):
        if isinstance(event, BarClose):
            bar_events.append(event)

    bus.subscribe(BarClose, capture_bar)

    replayer = DataReplayer(bus, speed=0)
    await replayer.replay_day("20260524")
    await asyncio.sleep(0.05)
    assert len(bar_events) > 0
    for evt in bar_events:
        assert evt.symbol
        assert evt.close > 0
    await bus.stop()
