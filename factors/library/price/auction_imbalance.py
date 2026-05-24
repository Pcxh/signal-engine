from factors.base import Factor
from events import AuctionResult

class AuctionImbalance(Factor):
    name = "auction_imbalance"
    category = "price"
    timeframe = "1d"
    version = 1

    def compute(self, event, ctx):
        if not isinstance(event, AuctionResult):
            return None
        total = event.bid_volume + event.ask_volume
        if total == 0:
            return None
        return round((event.bid_volume - event.ask_volume) / total, 6)
