from datetime import datetime
from event_bus import EventBus
from events import CompositeSignal, RiskDecision, Action

class RiskManager:
    def __init__(self, bus: EventBus, max_position_pct=0.20, max_consecutive_losses=3):
        self.bus = bus
        self.max_position_pct = max_position_pct
        self.max_consecutive_losses = max_consecutive_losses
        self._track: dict[str, dict] = {}

    async def start(self):
        self.bus.subscribe(CompositeSignal, self._on_signal)

    async def _on_signal(self, signal: CompositeSignal):
        for fname in signal.factors:
            key = f"{signal.symbol}_{fname}"
            tr = self._track.get(key, {"consecutive_losses": 0, "active": True})
            if not tr["active"]:
                return
            if tr["consecutive_losses"] >= self.max_consecutive_losses:
                return

        if signal.score > 0.2:
            action = Action.BUY
        elif signal.score < -0.2:
            action = Action.SELL
        else:
            return

        await self.bus.emit(RiskDecision(
            symbol=signal.symbol, action=action,
            position_pct=self.max_position_pct,
            stop_loss=0.08, reason="composite_signal",
            timestamp=datetime.now(),
            originating_signal=signal,
        ))

    def update_outcome(self, symbol: str, strategy: str, pnl: float):
        key = f"{symbol}_{strategy}"
        if key not in self._track:
            self._track[key] = {"consecutive_losses": 0, "active": True}
        self._track[key].setdefault("total_trades", 0)
        self._track[key]["total_trades"] += 1
        if pnl > 0:
            self._track[key]["consecutive_losses"] = 0
        else:
            self._track[key]["consecutive_losses"] += 1
        if self._track[key]["consecutive_losses"] >= self.max_consecutive_losses:
            self._track[key]["active"] = False
