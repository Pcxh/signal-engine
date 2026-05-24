import numpy as np
import pandas as pd
from scipy.stats import spearmanr

def compute_ic(factor_values: pd.Series, forward_returns: pd.Series) -> dict:
    """Spearman rank IC between factor values and forward returns."""
    mask = factor_values.notna() & forward_returns.notna()
    if mask.sum() < 3:
        return {"IC": 0.0, "p_value": 1.0, "n": int(mask.sum())}
    ic, pval = spearmanr(factor_values[mask], forward_returns[mask])
    return {"IC": round(float(ic), 4), "p_value": round(float(pval), 4), "n": int(mask.sum())}

def factor_correlation(factors_df: pd.DataFrame) -> pd.DataFrame:
    """Spearman correlation matrix between factors."""
    return factors_df.corr(method="spearman")

def quantile_returns(factor_values: pd.Series, returns: pd.Series, n_groups: int = 5):
    """Group stocks by factor quantile, compute mean return per group."""
    try:
        groups = pd.qcut(factor_values, n_groups, labels=False, duplicates="drop")
    except ValueError:
        return pd.Series(dtype=float)
    result = returns.groupby(groups).mean()
    result.index.name = "quantile"
    return result

def compute_ir(ic_series: pd.Series) -> float:
    """Information Ratio = mean(IC) / std(IC)."""
    if len(ic_series) < 2:
        return 0.0
    return round(float(ic_series.mean() / ic_series.std()) if ic_series.std() > 0 else 0.0, 4)

def daily_ic_series(factor_values: pd.DataFrame, forward_returns: pd.Series) -> pd.Series:
    """Compute cross-sectional IC for each day."""
    if not isinstance(factor_values.index, pd.MultiIndex):
        return pd.Series(dtype=float)
    ics = {}
    for date, group in factor_values.groupby(level=0):
        if date not in forward_returns.index:
            continue
        fwd = forward_returns.loc[date]
        ic_info = compute_ic(group, fwd)
        ics[date] = ic_info["IC"]
    return pd.Series(ics).dropna()
