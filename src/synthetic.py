"""Synthetic prices used ONLY to validate the pipeline (never for conclusions).

Two worlds with the same 20 assets and dates as the real study:

  "null"  : returns are i.i.d. noise. Momentum has no edge by construction, so
            a well-behaved pipeline should usually report 'not significant'.
  "trend" : each asset has a slowly varying latent drift (AR(1), half-life
            ~ 3 months). Past returns carry information, so a well-behaved
            pipeline should detect momentum.

If the pipeline found an edge in "null" or missed it in "trend", that would
point to a bug in the statistics.
"""
import numpy as np
import pandas as pd

from . import config as C


def make_prices(world: str, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2006-01-02", "2025-12-31")
    n, k = len(dates), len(C.TICKERS)
    ann_vol = rng.uniform(0.08, 0.25, size=k)
    sigma = ann_vol / np.sqrt(252)

    noise = rng.standard_normal((n, k)) * sigma
    base_drift = 0.04 / 252
    if world == "null":
        drift = np.full((n, k), base_drift)
    elif world == "trend":
        phi = 0.99
        stat_sd = 0.0005                      # daily; ~12.6% annualised drift dispersion
        innov_sd = stat_sd * np.sqrt(1 - phi ** 2)
        drift = np.zeros((n, k))
        for t in range(1, n):
            drift[t] = phi * drift[t - 1] + innov_sd * rng.standard_normal(k)
        drift += base_drift
    else:
        raise ValueError(world)

    rets = drift + noise
    prices = 100 * np.exp(np.cumsum(np.log1p(rets), axis=0))
    return pd.DataFrame(prices, index=dates, columns=C.TICKERS)
