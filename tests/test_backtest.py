"""Tests aimed at the classic backtest bugs: look-ahead, timing, costs, stats.

Run with:  pytest -q
"""
import numpy as np
import pandas as pd
import pytest

from src import config as C
from src.backtest import apply_rebalance_schedule, run_strategy, simulate
from src.signals import ewma_vol, log_momentum, simple_returns
from src.stats import ols, sharpe
from src.synthetic import make_prices


def _prices(seed=0):
    return make_prices("null", seed=seed).iloc[:1500]


def test_signal_has_no_lookahead():
    """Changing prices AFTER date d must not change the signal or vol at or before d."""
    px = _prices()
    d = px.index[1000]
    altered = px.copy()
    altered.loc[altered.index > d] *= np.random.default_rng(1).uniform(0.5, 2.0, size=(len(altered.loc[altered.index > d]), px.shape[1]))
    for f in (lambda p: log_momentum(p, 252, 21), lambda p: ewma_vol(simple_returns(p), 60)):
        a, b = f(px).loc[:d], f(altered).loc[:d]
        pd.testing.assert_frame_equal(a, b)


def test_strategy_weights_have_no_lookahead():
    """Same check for the whole pipeline: positions held up to d+1 are unchanged
    when prices after d are altered (position on d+1 is decided at close of d)."""
    px = _prices()
    d = px.index[1000]
    altered = px.copy()
    altered.loc[altered.index > d] *= 1.5
    a = run_strategy(px).held
    b = run_strategy(altered).held
    nxt = px.index[1001]
    pd.testing.assert_frame_equal(a.loc[:nxt], b.loc[:nxt])


def test_weight_decided_today_does_not_earn_today():
    """A weight decided on day k must first earn the return of day k+1."""
    idx = pd.bdate_range("2020-01-01", periods=5)
    rets = pd.DataFrame({"A": [0.0, 0.0, 0.10, 0.0, 0.0]}, index=idx)   # jump on day 2
    decided = pd.DataFrame({"A": [0.0, 0.0, 1.0, 1.0, 1.0]}, index=idx)  # decided at close of day 2
    gross, _, _ = simulate(rets, decided)
    assert gross.iloc[2] == 0.0          # cannot capture the jump it was decided on
    decided2 = pd.DataFrame({"A": [0.0, 1.0, 1.0, 1.0, 1.0]}, index=idx)  # decided a day earlier
    gross2, _, _ = simulate(rets, decided2)
    assert abs(gross2.iloc[2] - 0.10) < 1e-12


def test_costs_are_charged_on_turnover_only():
    idx = pd.bdate_range("2020-01-01", periods=4)
    rets = pd.DataFrame({"A": [0.0] * 4}, index=idx)
    decided = pd.DataFrame({"A": [1.0, 1.0, -1.0, -1.0]}, index=idx)
    gross, turnover, held = simulate(rets, decided)
    # held = [0, 1, 1, -1]; turnover = [0, 1, 0, 2]
    assert list(turnover) == [0.0, 1.0, 0.0, 2.0]
    net = gross - turnover * 10 / 1e4
    assert abs(net.sum() + 3 * 10 / 1e4) < 1e-12


def test_net_never_exceeds_gross_and_higher_cost_lowers_return():
    res = run_strategy(_prices(2))
    assert (res.net_at(0) >= res.net_at(5)).all()
    assert res.net_at(20).sum() < res.net_at(5).sum()


def test_rebalancing_holds_weights_between_month_ends():
    px = _prices()
    res = run_strategy(px)
    changes = res.held.diff().abs().sum(axis=1) > 1e-12
    # weights may only change on the first trading day after a month-end
    first_days = res.held.index.to_series().groupby(res.held.index.to_period("M")).first()
    allowed = set(first_days.values)
    changed_days = set(res.held.index[changes])
    assert changed_days <= allowed | {res.held.index[0]}


def test_always_long_baselines_start_with_the_strategy():
    px = _prices()
    s = run_strategy(px)
    for mode in ("long_volscaled", "equal_weight"):
        assert run_strategy(px, mode=mode).net.index[0] == s.net.index[0]


def test_ols_matches_hand_computation_and_statsmodels_if_available():
    rng = np.random.default_rng(0)
    x = rng.standard_normal(500)
    y = 0.5 + 2.0 * x + rng.standard_normal(500)
    X = np.column_stack([np.ones(500), x])
    res = ols(y, X, cov="hac", lags=5)
    assert abs(res["beta"][1] - 2.0) < 0.2
    # importorskip makes a missing statsmodels show up as a SKIP, not a silent pass
    sm = pytest.importorskip("statsmodels.api")
    ref = sm.OLS(y, X).fit(cov_type="HAC", cov_kwds={"maxlags": 5})
    np.testing.assert_allclose(res["se"], ref.bse, rtol=1e-8)
    groups = np.repeat(np.arange(100), 5)
    resc = ols(y, X, cov="cluster", groups=groups)
    refc = sm.OLS(y, X).fit(cov_type="cluster", cov_kwds={"groups": groups})
    np.testing.assert_allclose(resc["se"], refc.bse, rtol=1e-8)


def test_sharpe_of_constant_is_nan_and_scales_with_sqrt_time():
    assert np.isnan(sharpe(pd.Series([0.001] * 10)))
    r = pd.Series(np.random.default_rng(0).normal(0.001, 0.01, 1000))
    assert abs(sharpe(r) - r.mean() / r.std() * np.sqrt(252)) < 1e-12


def test_late_starting_assets_get_zero_weight_until_valid():
    """Blank (NaN) leading prices must not be filled: an asset carries zero weight
    until it has both a momentum and a vol estimate, and the others still trade."""
    px = _prices().copy()
    late = px.columns[0]
    px.loc[px.index[:600], late] = np.nan
    res = run_strategy(px)
    first_valid = px[late].first_valid_index()
    assert (res.held.loc[:first_valid, late] == 0).all()
    assert res.held.abs().sum(axis=1).iloc[0] > 0
    assert not np.isnan(res.net).any()
