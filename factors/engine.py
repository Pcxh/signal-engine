from event_bus import EventBus
from events import BarClose, AuctionResult, FactorComputed
from factors.registry import FactorRegistry
from factors.base import FactorContext

class FactorEngine:
    def __init__(self, bus: EventBus, registry: FactorRegistry, context: FactorContext):
        self.bus = bus
        self.registry = registry
        self.context = context

    async def start(self):
        self.bus.subscribe(BarClose, self._on_bar)
        self.bus.subscribe(AuctionResult, self._on_auction)

    async def _on_bar(self, event: BarClose):
        for name in self.registry.list():
            factor = self.registry.get(name)
            if factor.timeframe != event.timeframe and factor.timeframe != "1d":
                continue
            result = factor.compute(event, self.context)
            if result is not None:
                await self.bus.emit(FactorComputed(
                    symbol=event.symbol, factor_name=name,
                    category=factor.category, value=result,
                    timestamp=event.timestamp,
                ))

    async def _on_auction(self, event: AuctionResult):
        for name in self.registry.list():
            factor = self.registry.get(name)
            if factor.timeframe != "1d":
                continue
            result = factor.compute(event, self.context)
            if result is not None:
                await self.bus.emit(FactorComputed(
                    symbol=event.symbol, factor_name=name,
                    category=factor.category, value=result,
                    timestamp=event.timestamp,
                ))
