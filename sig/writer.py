import json
from event_bus import EventBus
from events import CompositeSignal
from config import DATA_DIR

class SignalWriter:
    def __init__(self, bus: EventBus):
        self.bus = bus

    async def start(self):
        self.bus.subscribe(CompositeSignal, self._on_signal)

    async def _on_signal(self, signal: CompositeSignal):
        out = DATA_DIR / "signals" / f"{signal.timestamp.strftime('%Y%m%d')}.jsonl"
        out.parent.mkdir(parents=True, exist_ok=True)
        with open(out, "a", encoding="utf-8") as f:
            f.write(json.dumps({
                "symbol": signal.symbol, "score": signal.score,
                "confidence": signal.confidence, "time_window": signal.time_window,
                "factors": signal.factors, "timestamp": signal.timestamp.isoformat(),
            }, ensure_ascii=False) + "\n")
