from datetime import datetime
from event_bus import EventBus
from events import FactorComputed, CompositeSignal
from config import TIME_WEIGHTS

class SignalAggregator:
    def __init__(self, bus: EventBus, factor_weights: dict = None):
        self.bus = bus
        self.factor_weights = factor_weights or {}
        self._pending: dict[str, dict] = {}  # {symbol: {name: FactorComputed}}

    async def start(self):
        self.bus.subscribe(FactorComputed, self._on_factor)

    async def _on_factor(self, event: FactorComputed):
        sym = event.symbol
        if sym not in self._pending:
            self._pending[sym] = {}
        self._pending[sym][event.factor_name] = event

    def compute(self, time_window: str) -> list[CompositeSignal]:
        weights = TIME_WEIGHTS.get(time_window, TIME_WEIGHTS["morning"])
        results = []
        for sym, factor_events in self._pending.items():
            score_sum = 0.0
            weight_sum = 0.0
            factor_details = {}
            for name, fe in factor_events.items():
                bw = self.factor_weights.get(name, 1.0)
                tw = weights.get(fe.category, 0.1)
                w = bw * tw
                score_sum += fe.value * w
                weight_sum += abs(w)
                factor_details[name] = fe.value
            if weight_sum == 0:
                continue
            score = score_sum / weight_sum
            scores = [abs(fe.value) for fe in factor_events.values()]
            confidence = sum(scores) / len(scores) if scores else 0
            results.append(CompositeSignal(
                symbol=sym, score=round(score, 4),
                confidence=round(confidence, 4),
                time_window=time_window,
                factors=factor_details,
                timestamp=datetime.now(),
            ))
        results.sort(key=lambda x: x.score, reverse=True)
        self._pending.clear()
        return results
