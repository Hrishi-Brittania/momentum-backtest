"""Hand-written backtest engine: positions -> returns -> costs.

Timing convention (this is where look-ahead bugs live, so read carefully):

    close of day t-1 : signal is computed from prices up to t-1, target
                       weights are decided, trades happen at that close
    day t            : those weights are *held* and earn the return of day t

In code that is `held = decided.shift(1)`. A unit test checks that a weight
decided on day t never earns the return of day t.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import config as C
from .signals import (ewma_vol, log_momentum, make_signal, simple_returns,
                      size_weights)


@dataclass
class BacktestResult:
    gross: pd.Series        # daily return before costs
    turnover: pd.Series     # sum |change in weight| per day
    held: pd.DataFrame      # weights actually held each day
    returns: pd.DataFrame   # asset simple returns (same dates as `held`)
    mom: pd.DataFrame       # raw momentum values (for the signal histogram)
    sig: pd.DataFrame       # +1/-1 signal
    vol: pd.DataFrame       # ex-ante vol estimates
    cost_bps: float

    @property
    def net(self) -> pd.Series:
        return self.net_at(self.cost_bps)

    def net_at(self, cost_bps: float) -> pd.Series:
        """Return net of costs. Cost = turnover x one-way bps."""
        return self.gross - self.turnover * cost_bps / 1e4


def rebalance_dates(index: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Last trading day of each calendar month present in `index`."""
    s = pd.Series(index, index=index)
    return pd.DatetimeIndex(s.groupby(index.to_period("M")).last().to_numpy())


def apply_rebalance_schedule(target: pd.DataFrame) -> pd.DataFrame:
    """Only change weights on month-end dates; hold them in between.

    (Between rebalances we assume weights stay fixed, i.e. we ignore
    price-drift of positions. This is a small simplification.)
    """
    dates = rebalance_dates(target.index)
    return target.loc[dates].reindex(target.index).ffill().fillna(0.0)


def simulate(returns: pd.DataFrame, decided: pd.DataFrame):
    """Core P&L loop in vectorised form. Returns (gross, turnover, held)."""
    held = decided.shift(1).fillna(0.0)                 # no look-ahead
    gross = (held * returns.fillna(0.0)).sum(axis=1)
    turnover = held.diff().abs().sum(axis=1)
    turnover.iloc[0] = held.iloc[0].abs().sum()
    return gross, turnover, held


def run_strategy(prices: pd.DataFrame,
                 lookback: int = C.LOOKBACK,
                 skip: int = C.SKIP,
                 cost_bps: float = C.COST_BPS,
                 mode: str = "momentum",
                 target_vol: float = C.TARGET_VOL,
                 max_leverage: float = C.MAX_LEVERAGE,
                 vol_span: int = C.VOL_SPAN) -> BacktestResult:
    """Full pipeline for one configuration.

    mode: "momentum"       sign(12-1 return), vol-scaled      <- the hypothesis
          "long_volscaled" always long, same vol-scaling      <- baseline: is it just long bias + sizing?
          "equal_weight"   always long, 1/N                   <- baseline: passive benchmark
    """
    returns = simple_returns(prices)
    mom = log_momentum(prices, lookback, skip)
    vol = ewma_vol(returns, vol_span)
    sig = make_signal(mom, vol, mode)
    target = size_weights(sig, vol, target_vol, max_leverage,
                          vol_scale=(mode != "equal_weight"))
    decided = apply_rebalance_schedule(target)
    gross, turnover, held = simulate(returns, decided)

    # Drop the warm-up period before the first position exists.
    live = held.abs().sum(axis=1) > 0
    start = live.idxmax()
    return BacktestResult(gross.loc[start:], turnover.loc[start:], held.loc[start:],
                          returns.loc[start:], mom.loc[start:], sig.loc[start:],
                          vol.loc[start:], cost_bps)


def split(series: pd.Series | pd.DataFrame, which: str):
    """Slice by period: 'train', 'test' or 'full'."""
    if which == "train":
        return series.loc[:C.TRAIN_END]
    if which == "test":
        return series.loc[C.TEST_START:]
    return series
