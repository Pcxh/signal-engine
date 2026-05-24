import asyncio
from datetime import datetime, time
from event_bus import EventBus
from events import CompositeSignal

A_SHARE_SCHEDULE = {
    time(9, 25):  "auction",
    time(9, 35):  "opening",
    time(10, 30): "morning_check",
    time(11, 30): "lunch",
    time(13, 0):  "afternoon_start",
    time(14, 30): "pre_close_check",
    time(14, 57): "closing",
    time(15, 0):  "eod",
    time(16, 0):  "fundamental_update",
}

class Scheduler:
    def __init__(self, bus: EventBus, aggregator, clock=None):
        self.bus = bus
        self.aggregator = aggregator
        self._clock = clock or datetime  # injectable for testing
        self._active = False
        self._last_fired: dict[str, datetime] = {}

    async def run(self):
        self._active = True
        while self._active:
            now = self._clock.now()
            next_time = self._next_event(now)
            if next_time is None:
                await asyncio.sleep(30)
                continue
            wait = (datetime.combine(now.date(), next_time) - now).total_seconds()
            if wait > 0:
                await asyncio.sleep(min(wait, 60))
                continue
            window = A_SHARE_SCHEDULE[next_time]
            if window not in self._last_fired or self._last_fired[window].date() < now.date():
                await self._fire_window(window)
                self._last_fired[window] = now
            await asyncio.sleep(1)

    def _next_event(self, now):
        future = [t for t in A_SHARE_SCHEDULE if t > now.time()]
        return min(future) if future else None

    async def _fire_window(self, window):
        if window in ("auction", "opening", "closing"):
            signals = self.aggregator.compute(window)
            for s in signals[:5]:
                await self.bus.emit(s)

    async def stop(self):
        self._active = False
