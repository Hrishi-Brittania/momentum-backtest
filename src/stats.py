"""Performance metrics and significance tests.

Regressions are done with a small NumPy OLS (Newey-West and clustered standard
errors) instead of statsmodels so the core runs with minimal dependencies.
tests/test_stats.py cross-checks it against statsmodels when that is installed.
"""
import numpy as np
import pandas as pd
from scipy import stats as sst

from .backtest import rebalance_dates

ANN = 252


# ---------------------------------------------------------------- performance
def sharpe(r) -> float:
    """Annualised Sharpe ratio of daily returns (risk-free rate ignored: the
    strategy is long/short so excess-return and raw returns are nearly equal)."""
    r = pd.Series(r).dropna()
    sd = r.std(ddof=1)
    if len(r) < 2 or not np.isfinite(sd) or sd < 1e-12:   # tolerance: float error makes sd of a constant ~1e-19, not 0
        return np.nan
    return float(r.mean() / sd * np.sqrt(ANN))


def sharpe_np(x: np.ndarray) -> np.ndarray:
    """Vectorised Sharpe over the last axis (used by bootstrap / permutation)."""
    return x.mean(axis=-1) / x.std(axis=-1, ddof=1) * np.sqrt(ANN)


def drawdown(r: pd.Series) -> pd.Series:
    wealth = (1 + r).cumprod()
    return wealth / wealth.cummax() - 1


def perf_summary(r: pd.Series) -> dict:
    r = r.dropna()
    ann_ret = r.mean() * ANN
    ann_vol = r.std(ddof=1) * np.sqrt(ANN)
    mdd = drawdown(r).min()
    return {
        "days": int(len(r)),
        "ann_return": float(ann_ret),
        "ann_vol": float(ann_vol),
        "sharpe": sharpe(r),
        "max_drawdown": float(mdd),
        "calmar": float(ann_ret / abs(mdd)) if mdd < 0 else np.nan,
        "hit_rate": float((r > 0).mean()),
        "skew": float(sst.skew(r)),
    }


# ------------------------------------------------------------------ regression
def ols(y: np.ndarray, X: np.ndarray, cov: str = "hac", lags: int = 0,
        groups: np.ndarray | None = None) -> dict:
    """OLS with robust covariance.

    cov="hac"     Newey-West (Bartlett kernel), `lags` lags. Same convention as
                  statsmodels cov_type="HAC" (no small-sample correction).
    cov="cluster" Cluster-robust by `groups`, with statsmodels' default
                  small-sample correction. p-values use the normal distribution.
    """
    y = np.asarray(y, float)
    X = np.asarray(X, float)
    n, k = X.shape
    xtx_inv = np.linalg.inv(X.T @ X)
    beta = xtx_inv @ X.T @ y
    u = y - X @ beta
    Xu = X * u[:, None]
    if cov == "hac":
        S = Xu.T @ Xu
        for l in range(1, lags + 1):
            w = 1 - l / (lags + 1)
            G = Xu[l:].T @ Xu[:-l]
            S = S + w * (G + G.T)
        V = xtx_inv @ S @ xtx_inv
    elif cov == "cluster":
        codes = pd.factorize(groups)[0]
        n_g = codes.max() + 1
        sums = np.zeros((n_g, k))
        np.add.at(sums, codes, Xu)
        S = sums.T @ sums
        corr = (n_g / (n_g - 1)) * ((n - 1) / (n - k))
        V = corr * xtx_inv @ S @ xtx_inv
    else:
        raise ValueError(cov)
    se = np.sqrt(np.diag(V))
    t = beta / se
    return {"beta": beta, "se": se, "t": t, "p": 2 * sst.norm.sf(np.abs(t))}


def newey_west_lags(n: int) -> int:
    """Standard rule-of-thumb bandwidth: floor(4 (n/100)^(2/9))."""
    return int(np.floor(4 * (n / 100) ** (2 / 9)))


def mean_return_test(r: pd.Series) -> dict:
    """H0: mean daily return = 0, with autocorrelation-robust standard errors."""
    r = r.dropna()
    lags = newey_west_lags(len(r))
    res = ols(r.to_numpy(), np.ones((len(r), 1)), cov="hac", lags=lags)
    return {"ann_mean": float(r.mean() * ANN), "t": float(res["t"][0]),
            "p": float(res["p"][0]), "lags": lags}


def alpha_beta(strategy: pd.Series, benchmark: pd.Series) -> dict:
    """Regress strategy on a benchmark: r_s = a + b r_m + e (HAC errors)."""
    df = pd.concat([strategy, benchmark], axis=1, keys=["s", "b"]).dropna()
    X = np.column_stack([np.ones(len(df)), df["b"].to_numpy()])
    res = ols(df["s"].to_numpy(), X, cov="hac", lags=newey_west_lags(len(df)))
    return {"alpha_ann": float(res["beta"][0] * ANN), "alpha_t": float(res["t"][0]),
            "alpha_p": float(res["p"][0]), "beta": float(res["beta"][1]),
            "beta_t": float(res["t"][1])}


# ------------------------------------------------------- Sharpe uncertainty
def sharpe_ci_analytic(r: pd.Series, z: float = 1.96) -> tuple[float, float]:
    """Lo (2002) i.i.d. standard error for the Sharpe ratio. Optimistic when
    returns are autocorrelated or fat-tailed, so treat as a lower bound on the
    true uncertainty."""
    r = r.dropna()
    sr_d = r.mean() / r.std(ddof=1)
    se = np.sqrt((1 + 0.5 * sr_d ** 2) / len(r)) * np.sqrt(ANN)
    sr = sr_d * np.sqrt(ANN)
    return float(sr - z * se), float(sr + z * se)


def block_bootstrap_sharpe(r: pd.Series, block: int, n_boot: int,
                           rng: np.random.Generator):
    """Circular block bootstrap of the Sharpe ratio (keeps short-range
    dependence). Returns (95% CI, all bootstrap Sharpes)."""
    x = r.dropna().to_numpy()
    n = len(x)
    n_blocks = int(np.ceil(n / block))
    starts = rng.integers(0, n, size=(n_boot, n_blocks))
    idx = (starts[:, :, None] + np.arange(block)[None, None, :]) % n
    idx = idx.reshape(n_boot, -1)[:, :n]
    srs = sharpe_np(x[idx])
    lo, hi = np.percentile(srs, [2.5, 97.5])
    return (float(lo), float(hi)), srs


# ------------------------------------------------------- permutation baseline
def circular_shift_null(held: pd.DataFrame, returns: pd.DataFrame,
                        mask: np.ndarray, cost_bps: float, n_perm: int,
                        rng: np.random.Generator, min_shift: int = ANN) -> np.ndarray:
    """Null distribution of net Sharpe when the signal carries no information.

    Each asset's weight series is circularly shifted by an independent random
    offset (>= min_shift days). This breaks the alignment between signal and
    future returns while preserving everything else: each weight series'
    autocorrelation, turnover, long/short mix and vol-scaling. (Naively
    shuffling days would inflate turnover and unfairly penalise the signal.)

    `mask` selects the evaluation period within `held`'s index.
    """
    W = held.to_numpy()
    R = returns.fillna(0.0).to_numpy()
    T, N = W.shape
    if T < 2 * min_shift + 1:
        raise ValueError("Sample too short for the requested minimum shift")
    cols = np.arange(N)[None, :]
    rows = np.arange(T)[:, None]
    null = np.empty(n_perm)
    for b in range(n_perm):
        off = rng.integers(min_shift, T - min_shift + 1, size=N)
        Ws = W[(rows - off[None, :]) % T, cols]
        gross = (Ws * R).sum(axis=1)
        turn = np.abs(np.diff(Ws, axis=0, prepend=np.zeros((1, N)))).sum(axis=1)
        net = gross - turn * cost_bps / 1e4
        null[b] = sharpe_np(net[mask])
    return null


def permutation_p(observed: float, null: np.ndarray) -> float:
    """One-sided p-value: share of null draws at least as good (with +1 correction)."""
    return float((1 + np.sum(null >= observed)) / (1 + len(null)))


# --------------------------------------------------- predictive (panel) regression
def _long(df: pd.DataFrame, name: str) -> pd.DataFrame:
    out = df.copy()
    out.index.name = "date"
    return out.reset_index().melt(id_vars="date", var_name="asset", value_name=name)


def panel_predictive_regression(prices: pd.DataFrame, mom: pd.DataFrame,
                                vol: pd.DataFrame, start, end) -> dict:
    """Does sign(momentum) at month-end predict next month's return?

    y = next-month return / (ex-ante monthly vol)   (puts assets on one scale)
    x = sign(12-1 momentum) at month-end            (+1 / -1)
    Non-overlapping months; t-stats clustered by month because assets move
    together within a month.
    """
    me = rebalance_dates(prices.index)
    p = prices.loc[me]
    fwd = p.shift(-1) / p - 1
    z = fwd / (vol.reindex(me) / np.sqrt(12))
    x = np.sign(mom.reindex(me))
    df = _long(z, "y").merge(_long(x, "x"), on=["date", "asset"]).dropna()
    df = df[(df["date"] >= pd.Timestamp(start)) & (df["date"] <= pd.Timestamp(end))]
    df = df[np.isfinite(df["y"])]
    X = np.column_stack([np.ones(len(df)), df["x"].to_numpy()])
    res = ols(df["y"].to_numpy(), X, cov="cluster", groups=df["date"].to_numpy())
    hit = float((np.sign(df["y"]) == df["x"]).mean())
    return {"coef": float(res["beta"][1]), "t": float(res["t"][1]),
            "p": float(res["p"][1]), "n_obs": int(len(df)), "hit_rate": hit}
