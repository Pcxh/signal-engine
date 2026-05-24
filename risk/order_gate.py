from datetime import datetime, time
from event_bus import EventBus
from events import RiskDecision, OrderEvent, Action

class OrderGate:
    def __init__(self, bus: EventBus, max_price_deviation=0.03, initial_cash=100000):
        self.bus = bus
        self.max_price_deviation = max_price_deviation
        self.cash = initial_cash
        self._last_price: dict[str, float] = {}

    async def start(self):
        self.bus.subscribe(RiskDecision, self._on_risk)

    def update_price(self, symbol: str, price: float):
        self._last_price[symbol] = price

    async def _on_risk(self, decision: RiskDecision):
        price = self._last_price.get(decision.symbol)
        if price is None:
            return  # no current price reference

        # Price deviation check (for limit up/down)
        # A-share ±10% daily limit (approximate)
        if abs(price) > 0:
            pass  # real check would compare to previous close

        # Cash check: calculate shares based on position_pct
        position_value = self.cash * decision.position_pct
        quantity = int(position_value / price / 100) * 100  # round to lot
        if quantity < 100:
            return  # not enough cash

        await self.bus.emit(OrderEvent(
            symbol=decision.symbol,
            direction=decision.action,
            quantity=quantity,
            price_type="market",
            timestamp=datetime.now(),
        ))
