import pytest
import pandas as pd
from datetime import datetime
from factors.data_provider import InMemoryDataProvider
from events import BarClose, Timeframe

@pytest.mark.asyncio
async def test_ingest_and_get_history():
    provider = InMemoryDataProvider(max_bars=200)
    for i in range(100):
        await provider.ingest_bar(BarClose(
            symbol="600519.SS",
            timestamp=datetime.now(),
            timeframe=Timeframe.D1,
            open=100 + i, high=102 + i, low=99 + i,
            close=101 + i, volume=1000000,
        ))

    df = provider.get_history("600519.SS", bars=50)
    assert len(df) == 50
    assert "Close" in df.columns
    assert df["Close"].iloc[-1] == 200  # 101 + 99

@pytest.mark.asyncio
async def test_max_bars_truncation():
    provider = InMemoryDataProvider(max_bars=30)
    for i in range(50):
        await provider.ingest_bar(BarClose(
            symbol="TEST.SS", timestamp=datetime.now(),
            timeframe=Timeframe.D1,
            open=10, high=11, low=9, close=10.5, volume=1000,
        ))
    df = provider.get_history("TEST.SS", bars=100)
    assert len(df) <= 30

@pytest.mark.asyncio
async def test_empty_symbol_returns_empty_df():
    provider = InMemoryDataProvider()
    df = provider.get_history("NONEXIST", bars=60)
    assert len(df) == 0
