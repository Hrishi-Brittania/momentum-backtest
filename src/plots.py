"""All figures. Each function writes one PNG and closes the figure."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import numpy as np
import pandas as pd

from . import config as C
from .stats import drawdown

SPLIT = pd.Timestamp(C.TEST_START)


def _finish(fig, path):
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)


def _mark_split(ax):
    lo, hi = ax.get_xlim()
    if lo <= mdates.date2num(SPLIT) <= hi:
        ax.axvline(SPLIT, color="k", ls="--", lw=1)
        ax.text(SPLIT, ax.get_ylim()[1], "  held-out test →", va="top", fontsize=8)


def plot_cumulative(curves: dict, path):
    """Growth of $1 on a log axis. `curves` maps label -> daily return series."""
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for label, r in curves.items():
        ax.plot((1 + r).cumprod(), label=label, lw=1.4)
    ax.set_yscale("log")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.2f}"))
    ax.yaxis.set_minor_formatter(FuncFormatter(lambda v, _: f"{v:.2f}"))
    ax.tick_params(axis="y", which="minor", labelsize=7)
    ax.set_title("Cumulative return, net of costs (log scale, growth of $1)")
    ax.legend(loc="upper left", fontsize=8)
    ax.grid(alpha=0.3)
    _mark_split(ax)
    _finish(fig, path)


def plot_drawdowns(curves: dict, path):
    fig, ax = plt.subplots(figsize=(9, 3.8))
    for label, r in curves.items():
        ax.plot(drawdown(r), label=label, lw=1.2)
    ax.set_title("Drawdowns (net of costs)")
    ax.legend(loc="lower left", fontsize=8)
    ax.grid(alpha=0.3)
    _mark_split(ax)
    _finish(fig, path)


def plot_signal_distribution(mom: pd.DataFrame, sig: pd.DataFrame, path):
    """Left: pooled distribution of raw 12-1 momentum. Right: share of assets long over time."""
    vals = mom.to_numpy().ravel()
    vals = vals[np.isfinite(vals)]
    lo, hi = np.percentile(vals, [1, 99])
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    axes[0].hist(vals[(vals >= lo) & (vals <= hi)], bins=80, color="steelblue")
    axes[0].axvline(0, color="k", lw=1)
    axes[0].set_title("Raw 12-1 momentum (log return), pooled, 1st-99th pct")
    axes[0].set_xlabel("log return over signal window")
    frac_long = (sig > 0).sum(axis=1) / sig.notna().sum(axis=1)
    axes[1].plot(frac_long.resample("ME").last(), color="darkorange")
    axes[1].set_ylim(0, 1)
    axes[1].set_title("Fraction of assets with a long signal")
    axes[1].grid(alpha=0.3)
    _finish(fig, path)


def plot_null(null: np.ndarray, observed: float, p: float, title: str, path):
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.hist(null, bins=50, color="lightgray", edgecolor="gray")
    ax.axvline(observed, color="crimson", lw=2, label=f"observed = {observed:.2f}")
    ax.set_title(f"{title}\nperm. p = {p:.3f}")
    ax.set_xlabel("net Sharpe of misaligned (shifted) signal")
    ax.legend()
    _finish(fig, path)


def plot_heatmaps(frames: dict, path):
    """Net Sharpe across lookback (rows) x skip (columns); one panel per period."""
    n = len(frames)
    fig, axes = plt.subplots(1, n, figsize=(4.6 * n, 3.8), squeeze=False)
    vmax = max(np.nanmax(np.abs(df.to_numpy())) for df in frames.values())
    for ax, (name, df) in zip(axes[0], frames.items()):
        im = ax.imshow(df.to_numpy(), cmap="RdYlGn", vmin=-vmax, vmax=vmax, aspect="auto")
        ax.set_xticks(range(df.shape[1]), [f"skip {c}" for c in df.columns])
        ax.set_yticks(range(df.shape[0]), [f"{i}d" for i in df.index])
        for i in range(df.shape[0]):
            for j in range(df.shape[1]):
                ax.text(j, i, f"{df.iat[i, j]:.2f}", ha="center", va="center", fontsize=9)
        ax.set_title(f"{name}: net Sharpe by lookback")
    fig.colorbar(im, ax=list(axes[0]), shrink=0.8)
    fig.savefig(path, dpi=140)
    plt.close(fig)


def plot_cost_sensitivity(table: pd.DataFrame, path):
    """`table`: index = cost bps, columns = periods, values = net Sharpe."""
    fig, ax = plt.subplots(figsize=(6.5, 4))
    for col in table:
        ax.plot(table.index, table[col], marker="o", label=col)
    ax.axhline(0, color="k", lw=1)
    ax.set_xlabel("one-way cost (bps)")
    ax.set_ylabel("net Sharpe")
    ax.set_title("Sensitivity to transaction costs")
    ax.legend()
    ax.grid(alpha=0.3)
    _finish(fig, path)


def plot_subsets(sharpes: np.ndarray, full: float, period: str, path):
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.hist(sharpes, bins=30, color="steelblue", edgecolor="white")
    ax.axvline(0, color="k", lw=1)
    ax.axvline(full, color="crimson", lw=2, label=f"full universe = {full:.2f}")
    ax.set_title(f"{period.capitalize()}-period Sharpe across {len(sharpes)} random "
                 f"{C.SUBSET_SIZE}-asset sub-universes")
    ax.set_xlabel("net Sharpe")
    ax.legend()
    _finish(fig, path)


def plot_annual_returns(r: pd.Series, path):
    ann = r.groupby(r.index.year).apply(lambda x: (1 + x).prod() - 1)
    fig, ax = plt.subplots(figsize=(9, 3.8))
    colors = ["seagreen" if v >= 0 else "firebrick" for v in ann]
    ax.bar(ann.index, ann.values * 100, color=colors)
    ax.axhline(0, color="k", lw=1)
    ax.axvline(SPLIT.year - 0.5, color="k", ls="--", lw=1)
    ax.set_title("Calendar-year net return of the strategy (%)")
    ax.grid(alpha=0.3, axis="y")
    _finish(fig, path)
