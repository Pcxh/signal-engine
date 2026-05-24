import pytest
import asyncio
from datetime import datetime
from event_bus import EventBus
from events import BarClose, Timeframe
from factors.engine import FactorEngine
from factors.registry import FactorRegistry
from factors.data_provider import InMemoryDataProvider
from factors.base import FactorContext
from sig.aggregator import SignalAggregator
from backtest import BacktestEngine, compute_metrics
import numpy as np
import pandas as pd

def test_compute_metrics_basic():
    trades = np.array([0.05, -0.02, 0.03])
    returns = pd.Series([0.01, -0.005, 0.008, 0.002, -0.003])
    metrics = compute_metrics(trades, returns)
    assert metrics["n_trades"] == 3
    assert isinstance(metrics["sharpe_ratio"], float)
    assert isinstance(metrics["win_rate_pct"], float)

def test_compute_metrics_no_trades():
    trades = np.array([])
    returns = pd.Series(dtype=float)
    metrics = compute_metrics(trades, returns)
    assert "error" in metrics

def test_backtest_walk_forward_structure():
    bus = EventBus()
    registry = FactorRegistry()
    registry.discover()
    provider = InMemoryDataProvider()
    ctx = FactorContext(provider, {}, {}, {})
    engine = FactorEngine(bus, registry, ctx)
    agg = SignalAggregator(bus)
    bt = BacktestEngine(bus, engine, agg)
    result = bt.walk_forward("2026-01-01", "2026-05-01", window_days=30)
    assert isinstance(result, list)

@pytest.mark.asyncio
async def test_backtest_replay_with_data():
    bus = EventBus()
    await bus.start()
    registry = FactorRegistry()
    registry.discover()
    provider = InMemoryDataProvider()
    ctx = FactorContext(provider, {}, {}, {})
    engine = FactorEngine(bus, registry, ctx)
    await engine.start()
    agg = SignalAggregator(bus)
    await agg.start()

    bt = BacktestEngine(bus, engine, agg)
    results = await bt.replay("20260524", "20260524", "auction")
    assert isinstance(results, list)
    await bus.stop()
