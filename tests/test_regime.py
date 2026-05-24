import pytest
import numpy as np
import pandas as pd
from datetime import datetime
from factors.data_provider import InMemoryDataProvider
from factors.base import FactorContext
from sig.regime import RegimeDetector

def build_bull_context():
    provider = InMemoryDataProvider(max_bars=100)
    # Steady uptrend: close climbs from 100 to 150 over 80 bars
    closes = np.linspace(100, 150, 80)
    for i in range(80):
        provider._data["510300.SS"].append({
            "Open": closes[i] * 0.99,
            "High": closes[i] * 1.02,
            "Low": closes[i] * 0.98,
            "Close": closes[i],
            "Volume": 1000000,
        })
    return FactorContext(provider, {}, {}, {})

def build_bear_context():
    provider = InMemoryDataProvider(max_bars=100)
    closes = np.linspace(150, 100, 80)
    for i in range(80):
        provider._data["510300.SS"].append({
            "Open": closes[i] * 0.99,
            "High": closes[i] * 1.02,
            "Low": closes[i] * 0.98,
            "Close": closes[i],
            "Volume": 1000000,
        })
    return FactorContext(provider, {}, {}, {})

def build_ranging_context():
    provider = InMemoryDataProvider(max_bars=100)
    np.random.seed(42)
    closes = 100 + np.random.normal(0, 2, 80).cumsum()
    closes = closes - closes.mean() + 100  # re-center
    for i in range(80):
        provider._data["510300.SS"].append({
            "Open": closes[i] * 0.99,
            "High": closes[i] * 1.02,
            "Low": closes[i] * 0.98,
            "Close": closes[i],
            "Volume": 1000000,
        })
    return FactorContext(provider, {}, {}, {})

def build_empty_context():
    provider = InMemoryDataProvider()
    return FactorContext(provider, {}, {}, {})

def test_regime_detects_bull():
    detector = RegimeDetector()
    ctx = build_bull_context()
    regime = detector.detect(ctx)
    assert regime == "bull"

def test_regime_detects_bear():
    detector = RegimeDetector()
    ctx = build_bear_context()
    regime = detector.detect(ctx)
    assert regime == "bear"

def test_regime_handles_ranging():
    detector = RegimeDetector()
    ctx = build_ranging_context()
    regime = detector.detect(ctx)
    assert regime in ("ranging", "quiet")

def test_regime_empty_data():
    detector = RegimeDetector()
    ctx = build_empty_context()
    regime = detector.detect(ctx)
    assert regime == "unknown"
