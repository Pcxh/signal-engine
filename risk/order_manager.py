from datetime import datetime
from event_bus import EventBus
from events import OrderEvent, SystemEvent

class OrderManager:
    def __init__(self, bus: EventBus, qmt_connector=None):
        self.bus = bus
        self.qmt = qmt_connector
        self._orders: list[dict] = []

    async def start(self):
        self.bus.subscribe(OrderEvent, self._on_order)

    async def _on_order(self, order: OrderEvent):
        if self.qmt and self.qmt.is_real():
            try:
                seq = self.qmt._xt_trader.order_stock(
                    order.symbol, order.quantity,
                    order.direction.value.lower()
                )
            except Exception as e:
                await self.bus.emit(SystemEvent("order_failed", str(e), datetime.now()))
                return
        else:
            seq = f"MOCK_{len(self._orders)}_{datetime.now().timestamp()}"

        self._orders.append({
            "seq": seq,
            "symbol": order.symbol,
            "direction": order.direction.value,
            "quantity": order.quantity,
            "price_type": order.price_type,
            "timestamp": order.timestamp.isoformat() if order.timestamp else None,
        })

    def pending(self) -> list[dict]:
        return self._orders
