import pytest
import numpy as np
import pandas as pd
from factors.analyzer import (
    compute_ic, factor_correlation, quantile_returns,
    compute_ir, daily_ic_series,
)

def test_compute_ic_positive():
    values = pd.Series([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    returns = pd.Series([0.01, 0.02, 0.01, 0.03, 0.02, 0.04, 0.03, 0.05, 0.06, 0.08])
    result = compute_ic(values, returns)
    assert result["n"] == 10
    assert result["IC"] > 0
    assert result["p_value"] < 0.05

def test_compute_ic_negative():
    values = pd.Series([10, 9, 8, 7, 6, 5, 4, 3, 2, 1])
    returns = pd.Series([0.01, 0.02, 0.01, 0.03, 0.02, 0.04, 0.03, 0.05, 0.06, 0.08])
    result = compute_ic(values, returns)
    assert result["IC"] < 0

def test_compute_ic_small_sample():
    values = pd.Series([1, 2])
    returns = pd.Series([0.01, 0.02])
    result = compute_ic(values, returns)
    assert result["IC"] == 0.0

def test_factor_correlation():
    df = pd.DataFrame({
        "f1": [1, 2, 3, 4, 5],
        "f2": [5, 4, 3, 2, 1],
        "f3": [1, 3, 2, 5, 4],
    })
    corr = factor_correlation(df)
    assert corr.shape == (3, 3)
    assert corr.loc["f1", "f2"] < 0
    assert pytest.approx(corr.loc["f1", "f1"]) == 1.0

def test_quantile_returns():
    values = pd.Series([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    returns = pd.Series([0.01, 0.01, 0.02, 0.02, 0.03, 0.03, 0.04, 0.04, 0.05, 0.05])
    result = quantile_returns(values, returns, n_groups=5)
    assert len(result) > 0

def test_compute_ir():
    ic = pd.Series([0.05, 0.03, 0.04, 0.06, 0.03, 0.05])
    ir = compute_ir(ic)
    assert ir > 0

def test_compute_ir_single_value():
    ic = pd.Series([0.05])
    ir = compute_ir(ic)
    assert ir == 0.0
