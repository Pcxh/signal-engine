from datetime import datetime
from event_bus import EventBus
from events import AuctionResult, SystemEvent

class QMTConnector:
    def __init__(self, bus: EventBus, account_type: str = "SIMULATE"):
        self.bus = bus
        self.account_type = account_type
        self.active = False
        self._xt_trader = None

    async def connect(self):
        if self._try_connect_real():
            self.active = True
            await self.bus.emit(SystemEvent("connected", "QMT real connected", datetime.now()))
        else:
            print("QMT not available, using mock mode")
            self.active = True
            await self.bus.emit(SystemEvent("connected", "QMT mock mode", datetime.now()))

    def _try_connect_real(self) -> bool:
        try:
            from xtquant import xtdata
            xtdata.connect()
            return True
        except ImportError:
            return False
        except Exception:
            return False

    async def subscribe_tick(self, symbols: list[str]):
        if self._xt_trader:
            self._xt_trader.subscribe_quote(symbols, period='tick')

    async def get_auction_data(self, symbols: list[str]) -> list[AuctionResult]:
        return []

    def is_real(self) -> bool:
        return self._xt_trader is not None

    async def disconnect(self):
        self.active = False
        await self.bus.emit(SystemEvent("disconnected", "user shutdown", datetime.now()))
