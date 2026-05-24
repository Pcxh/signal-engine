import asyncio
import pandas as pd
from datetime import datetime
from event_bus import EventBus
from events import BarClose, SystemEvent, Timeframe
from config import DATA_DIR

class DataReplayer:
    def __init__(self, bus: EventBus, speed: float = 1.0):
        self.bus = bus
        self.speed = speed  # 1.0 = real-time, 0 = instant

    async def replay_day(self, date: str):
        """Replay one day from market_*.parquet for all symbols."""
        f = DATA_DIR / f"market_{date}.parquet"
        if not f.exists():
            raise FileNotFoundError(f"No data for {date}: {f}")

        df = pd.read_parquet(f)
        if isinstance(df.index, pd.MultiIndex):
            for (symbol, ts), row in df.iterrows():
                await self.bus.emit(BarClose(
                    symbol=str(symbol),
                    timestamp=ts if isinstance(ts, datetime) else pd.Timestamp(ts).to_pydatetime(),
                    timeframe=Timeframe.D1,
                    open=float(row["Open"]),
                    high=float(row["High"]),
                    low=float(row["Low"]),
                    close=float(row["Close"]),
                    volume=int(row["Volume"]),
                ))
                if self.speed > 0:
                    await asyncio.sleep(min(0.001 / self.speed, 0.1))

        await self.bus.emit(SystemEvent(
            "replay_complete", f"Day {date} done", datetime.now()
        ))
