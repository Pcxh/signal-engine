import asyncio
from collections import defaultdict
from typing import Callable, Awaitable, Type

Handler = Callable[[object], Awaitable[None]]

class EventBus:
    def __init__(self):
        self._subscribers: dict[Type, list[Handler]] = defaultdict(list)
        self._catch_all: list[Handler] = []
        self._queue: asyncio.Queue = asyncio.Queue()
        self._running = False
        self._task: asyncio.Task | None = None

    def subscribe(self, event_type: Type, handler: Handler):
        self._subscribers[event_type].append(handler)

    def unsubscribe(self, event_type: Type, handler: Handler):
        if handler in self._subscribers[event_type]:
            self._subscribers[event_type].remove(handler)

    def subscribe_all(self, handler: Handler):
        self._catch_all.append(handler)

    async def emit(self, event):
        await self._queue.put(event)

    async def start(self):
        self._running = True
        self._task = asyncio.create_task(self._dispatch_loop())

    async def stop(self):
        self._running = False
        if self._task:
            self._task.cancel()

    async def _dispatch_loop(self):
        while self._running:
            try:
                event = await asyncio.wait_for(self._queue.get(), timeout=0.1)
            except asyncio.TimeoutError:
                continue
            event_type = type(event)
            handlers = list(self._subscribers.get(event_type, []))
            handlers.extend(self._catch_all)
            for handler in handlers:
                try:
                    await handler(event)
                except Exception as e:
                    print(f"Handler {handler.__name__} error: {e}")
            for base in event_type.__mro__[1:]:
                if base is object:
                    break
                for handler in self._subscribers.get(base, []):
                    try:
                        await handler(event)
                    except Exception:
                        pass
