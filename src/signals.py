"""Signal construction. Every function here is causal: the value on date t
depends only on prices observed on or before t."""
import numpy as np
import pandas as pd

TRADING_DAYS = 252


def simple_returns(prices: pd.DataFrame) -> pd.DataFrame:
    """Simple (arithmetic) daily returns.

    Used for P&L because portfolio returns are weighted sums of *simple*
    returns (log returns add over time, simple returns add across assets).
    """
    return prices.pct_change(fill_method=None)


def log_momentum(prices: pd.DataFrame, lookback: int, skip: int) -> pd.DataFrame:
    """Cumulative log return from t-lookback to t-skip.

    Log returns are used for the signal because they add over time, so the
    window return is just a difference of two log prices.
    The `skip` most recent days are excluded (short-term reversal effect).
    """
    logp = np.log(prices)
    return logp.shift(skip) - logp.shift(lookback)


def ewma_vol(returns: pd.DataFrame, span: int) -> pd.DataFrame:
    """Annualised exponentially weighted volatility, known at the close of t."""
    return returns.ewm(span=span, min_periods=span).std() * np.sqrt(TRADING_DAYS)


def make_signal(mom: pd.DataFrame, vol: pd.DataFrame, mode: str) -> pd.DataFrame:
    """Return +1/-1 (momentum) or +1 (baselines), NaN where not computable.

    Assets are only 'valid' when both the momentum and vol estimates exist, so
    the strategy and its baselines all start trading on the same date.
    """
    valid = mom.notna() & vol.notna()
    if mode == "momentum":
        sig = np.sign(mom)
    elif mode in ("long_volscaled", "equal_weight"):
        sig = pd.DataFrame(1.0, index=mom.index, columns=mom.columns)
    else:
        raise ValueError(f"unknown mode {mode!r}")
    return sig.where(valid)


def size_weights(sig: pd.DataFrame, vol: pd.DataFrame, target_vol: float,
                 max_leverage: float, vol_scale: bool = True) -> pd.DataFrame:
    """Turn signals into portfolio weights.

    Each asset gets sign * (target_vol / its_vol), capped, then the book is
    averaged across the assets that are active that day (so each asset
    contributes roughly equal risk).
    """
    if vol_scale:
        raw = sig * (target_vol / vol).clip(upper=max_leverage)
    else:
        raw = sig
    n_active = raw.notna().sum(axis=1).replace(0, np.nan)
    return raw.div(n_active, axis=0).fillna(0.0)
