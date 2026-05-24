import pytest
import asyncio
from event_bus import EventBus
from qmt.connector import QMTConnector
from events import SystemEvent

@pytest.mark.asyncio
async def test_connector_starts_in_mock_mode():
    bus = EventBus()
    await bus.start()
    events = []

    async def capture(event):
        events.append(event)

    bus.subscribe(SystemEvent, capture)

    conn = QMTConnector(bus)
    await conn.connect()
    await asyncio.sleep(0.01)
    assert conn.active is True
    assert conn._xt_trader is None  # mock mode
    assert len(events) >= 1
    assert events[0].event_type == "connected"
    await bus.stop()

@pytest.mark.asyncio
async def test_connector_disconnect():
    bus = EventBus()
    await bus.start()
    conn = QMTConnector(bus)
    await conn.connect()
    await conn.disconnect()
    assert conn.active is False
    await bus.stop()

@pytest.mark.asyncio
async def test_is_real_returns_false_in_mock():
    bus = EventBus()
    await bus.start()
    conn = QMTConnector(bus)
    await conn.connect()
    assert conn.is_real() is False
    await conn.disconnect()
    await bus.stop()
