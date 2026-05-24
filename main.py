import asyncio
import signal
from event_bus import EventBus
from qmt.connector import QMTConnector
from factors.engine import FactorEngine
from factors.registry import FactorRegistry
from factors.data_provider import InMemoryDataProvider
from factors.base import FactorContext
from sig.aggregator import SignalAggregator
from sig.writer import SignalWriter
from risk.manager import RiskManager
from risk.order_gate import OrderGate
from risk.order_manager import OrderManager
from scheduler import Scheduler
from config import QMT_ACCOUNT_TYPE

async def main():
    bus = EventBus()
    await bus.start()

    # Data layer
    qmt = QMTConnector(bus, QMT_ACCOUNT_TYPE)
    await qmt.connect()
    provider = InMemoryDataProvider()
    bus.subscribe("BarClose", provider.ingest_bar)

    # Factor layer
    registry = FactorRegistry()
    registry.discover()
    context = FactorContext(provider, {}, {}, {})
    engine = FactorEngine(bus, registry, context)
    await engine.start()

    # Signal layer
    aggregator = SignalAggregator(bus)
    await aggregator.start()
    writer = SignalWriter(bus)
    await writer.start()

    # Risk layer
    risk = RiskManager(bus)
    await risk.start()
    gate = OrderGate(bus)
    await gate.start()
    order_mgr = OrderManager(bus, qmt)
    await order_mgr.start()

    # Scheduler
    scheduler = Scheduler(bus, aggregator)
    scheduler_task = asyncio.create_task(scheduler.run())

    print("All systems started. Press Ctrl+C to stop.")

    # Graceful shutdown
    stop = asyncio.Event()
    loop = asyncio.get_event_loop()
    try:
        loop.add_signal_handler(signal.SIGINT, lambda: stop.set())
        loop.add_signal_handler(signal.SIGTERM, lambda: stop.set())
    except NotImplementedError:
        pass  # Windows doesn't support add_signal_handler

    try:
        await stop.wait()
    except KeyboardInterrupt:
        pass

    print("Shutting down...")
    await scheduler.stop()
    scheduler_task.cancel()
    await qmt.disconnect()
    await bus.stop()
    print("Done.")

if __name__ == "__main__":
    asyncio.run(main())
