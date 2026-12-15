"""Run the study end to end.

    python -m src.run_all             # DEVELOPMENT run: train period only, test data never touched
    python -m src.run_all --final     # FINAL run: adds the held-out test period (do this once)
    python -m src.run_all --synthetic null|trend   # pipeline self-check on fake data

Outputs go to outputs/ (figures/, results.md, metrics.json).
"""
import argparse
import json

import numpy as np
import pandas as pd

from . import config as C
from . import plots
from .backtest import run_strategy, split
from .data import load_prices, sha256_of, validate_prices
from .stats import (alpha_beta, block_bootstrap_sharpe, circular_shift_null,
                    mean_return_test, panel_predictive_regression, perf_summary,
                    permutation_p, sharpe, sharpe_ci_analytic)
from .synthetic import make_prices


# ------------------------------------------------------------------- helpers
def md_table(df: pd.DataFrame, fmt: str = "{:.2f}") -> str:
    """Tiny markdown table writer (avoids the `tabulate` dependency)."""
    head = "| " + " | ".join([""] + [str(c) for c in df.columns]) + " |"
    sep = "|" + "---|" * (len(df.columns) + 1)
    rows = []
    for idx, row in df.iterrows():
        cells = [str(idx)]
        for v in row:
            ok = isinstance(v, (int, float, np.floating)) and not pd.isna(v)
            cells.append(fmt.format(v) if ok else str(v))
        rows.append("| " + " | ".join(cells) + " |")
    return "\n".join([head, sep] + rows)


def perf_table(nets: dict, period: str) -> pd.DataFrame:
    df = pd.DataFrame({k: perf_summary(split(v, period)) for k, v in nets.items()}).T
    for col in ("ann_return", "ann_vol", "max_drawdown", "hit_rate"):
        df[col] *= 100
    df["days"] = df["days"].astype(int).astype(str)
    return df.rename(columns={"ann_return": "ann ret %", "ann_vol": "ann vol %",
                              "max_drawdown": "max DD %", "hit_rate": "hit rate %"})


def jsonable(o):
    if isinstance(o, dict):
        return {str(k): jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [jsonable(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if np.isnan(o) else float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return o


# ---------------------------------------------------------------------- main
def main(synthetic: str | None = None, final: bool = False):
    final = final or synthetic is not None
    out = C.OUT if synthetic is None else C.OUT / f"synthetic_{synthetic}"
    figs = out / "figures"
    figs.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(C.SEED)

    # ---- data
    if synthetic:
        prices = make_prices(synthetic, seed=1)
        data_note = f"SYNTHETIC '{synthetic}' world (pipeline self-check, not real data)"
        data_warnings = []
    else:
        prices = load_prices()
        data_warnings = validate_prices(prices)
        data_note = (f"user-supplied adjusted closes, {len(C.TICKERS)} ETFs; "
                     f"file SHA-256 `{sha256_of(C.PRICES_CSV)[:16]}…`")
    if not final:
        # Enforce the train/test discipline in code: the test rows are removed
        # before ANY computation, so nothing can peek at them.
        prices = prices.loc[:C.TRAIN_END]
    periods = ["train", "test"] if final else ["train"]
    primary = periods[-1]

    # ---- main strategy and baselines (all use the same frozen spec)
    strat = run_strategy(prices)
    long_vs = run_strategy(prices, mode="long_volscaled")
    ew = run_strategy(prices, mode="equal_weight")
    nets = {"TSMOM, net": strat.net, "TSMOM, gross": strat.gross,
            "Always-long vol-scaled, net": long_vs.net, "Equal-weight 1/N, net": ew.net}

    # ---- significance tests per period
    tests, nulls = {}, {}
    for per in periods:
        r = split(strat.net, per)
        mask = strat.net.index.isin(r.index)
        obs = sharpe(r)
        null = circular_shift_null(strat.held, strat.returns, mask, C.COST_BPS,
                                   C.N_PERM, rng)
        boot_ci, _ = block_bootstrap_sharpe(r, C.BOOT_BLOCK, C.N_BOOT, rng)
        tests[per] = {
            "sharpe": obs,
            "mean_test": mean_return_test(r),
            "sharpe_ci_analytic": sharpe_ci_analytic(r),
            "sharpe_ci_bootstrap": boot_ci,
            "perm_p": permutation_p(obs, null),
            "null_mean": float(null.mean()),
            "null_p95": float(np.percentile(null, 95)),
            "alpha_beta_vs_EW": alpha_beta(r, split(ew.net, per)),
            "panel_regression": panel_predictive_regression(
                prices, strat.mom, strat.vol, r.index[0], r.index[-1]),
        }
        nulls[per] = null

    # ---- robustness 1: parameter grid (reported, never used to select)
    grid = {per: pd.DataFrame(index=C.GRID_LOOKBACKS, columns=C.GRID_SKIPS, dtype=float)
            for per in periods}
    for lb in C.GRID_LOOKBACKS:
        for sk in C.GRID_SKIPS:
            res = run_strategy(prices, lookback=lb, skip=sk)
            for per in periods:
                grid[per].loc[lb, sk] = sharpe(split(res.net, per))

    # ---- robustness 2: transaction-cost sensitivity (re-uses turnover; no re-run)
    cost_tbl = pd.DataFrame({per: [sharpe(split(strat.net_at(c), per))
                                   for c in C.COST_GRID_BPS] for per in periods},
                            index=C.COST_GRID_BPS)

    # ---- robustness 3: asset-class dependence
    classes = sorted(set(C.ASSET_CLASS.values()))
    cls_rows = {}
    for cl in classes:
        for label, cols in ((f"drop {cl}", [t for t in C.TICKERS if C.ASSET_CLASS[t] != cl]),
                            (f"only {cl}", [t for t in C.TICKERS if C.ASSET_CLASS[t] == cl])):
            res = run_strategy(prices[cols])
            cls_rows[label] = {f"{per} Sharpe": sharpe(split(res.net, per)) for per in periods}
    cls_tbl = pd.DataFrame(cls_rows).T

    # ---- robustness 4: random sub-universes
    sub = []
    for _ in range(C.N_SUBSETS):
        cols = list(rng.choice(C.TICKERS, size=C.SUBSET_SIZE, replace=False))
        sub.append(sharpe(split(run_strategy(prices[cols]).net, primary)))
    sub = np.array(sub)

    # ---- yearly returns
    yearly = strat.net.groupby(strat.net.index.year).apply(lambda x: (1 + x).prod() - 1) * 100

    # ---- pre-registered decision criteria (only meaningful with the test period)
    criteria = []
    if "test" in periods:
        t = tests["test"]
        drop_ok = all(cls_tbl.loc[f"drop {cl}", "test Sharpe"] > 0 for cl in classes)
        criteria = [
            (f"Test net return > 0 with Newey-West p < {C.CRIT_ALPHA}",
             t["mean_test"]["ann_mean"] > 0 and t["mean_test"]["p"] < C.CRIT_ALPHA,
             f"mean {t['mean_test']['ann_mean']*100:.2f}%/yr, t={t['mean_test']['t']:.2f}, p={t['mean_test']['p']:.3f}"),
            (f"Beats circular-shift null (perm. p < {C.CRIT_ALPHA})",
             t["perm_p"] < C.CRIT_ALPHA, f"p={t['perm_p']:.3f}"),
            (f"Test net Sharpe > 0 at {C.CRIT_COST_BPS:.0f} bps cost",
             sharpe(split(strat.net_at(C.CRIT_COST_BPS), "test")) > 0,
             f"Sharpe={sharpe(split(strat.net_at(C.CRIT_COST_BPS), 'test')):.2f}"),
            (f">= {C.CRIT_GRID_FRAC:.0%} of lookback/skip grid cells have test Sharpe > 0",
             (grid["test"].to_numpy() > 0).mean() >= C.CRIT_GRID_FRAC,
             f"{(grid['test'].to_numpy() > 0).mean():.0%} of cells"),
            (f">= {C.CRIT_SUBSET_FRAC:.0%} of random sub-universes have test Sharpe > 0",
             (sub > 0).mean() >= C.CRIT_SUBSET_FRAC, f"{(sub > 0).mean():.0%} of draws"),
            ("Test Sharpe > 0 after dropping any one asset class", drop_ok,
             ", ".join(f"{cl}: {cls_tbl.loc['drop ' + cl, 'test Sharpe']:.2f}" for cl in classes)),
        ]

    # ---- figures
    curves = {"TSMOM (net)": strat.net, "Always-long vol-scaled (net)": long_vs.net,
              "Equal-weight 1/N (net)": ew.net}
    plots.plot_cumulative(curves, figs / "cumulative_returns.png")
    plots.plot_drawdowns({"TSMOM (net)": strat.net, "Equal-weight 1/N (net)": ew.net},
                         figs / "drawdowns.png")
    plots.plot_signal_distribution(strat.mom, strat.sig, figs / "signal_distribution.png")
    plots.plot_null(nulls[primary], tests[primary]["sharpe"], tests[primary]["perm_p"],
                    f"{primary.capitalize()} period: observed Sharpe vs shifted-signal null",
                    figs / "permutation_null.png")
    plots.plot_heatmaps({k.capitalize(): v for k, v in grid.items()}, figs / "parameter_grid.png")
    plots.plot_cost_sensitivity(cost_tbl, figs / "cost_sensitivity.png")
    plots.plot_subsets(sub, tests[primary]["sharpe"], primary, figs / "random_subsets.png")
    plots.plot_annual_returns(strat.net, figs / "annual_returns.png")

    # ---- written report
    L = []
    title = "Results (auto-generated)"
    L.append(f"# {title}\n")
    if synthetic:
        L.append(f"> **SYNTHETIC SELF-CHECK ({synthetic} world).** These numbers say nothing about markets.\n")
    elif not final:
        L.append("> **DEVELOPMENT RUN: train period only.** The test period was removed from memory "
                 "before any computation. Run `python -m src.run_all --final` once, when the "
                 "specification is frozen.\n")
    L.append(f"- Data: {data_note}")
    L.append(f"- Sample used: {prices.index[0].date()} to {prices.index[-1].date()}; "
             f"first position on {strat.net.index[0].date()}")
    L.append(f"- Spec (frozen): lookback {C.LOOKBACK}d, skip {C.SKIP}d, EWMA vol span {C.VOL_SPAN}, "
             f"target vol {C.TARGET_VOL:.0%}/asset, leverage cap {C.MAX_LEVERAGE}x, monthly "
             f"rebalance, {C.COST_BPS:.0f} bps one-way cost")
    L.append(f"- Train: up to {C.TRAIN_END}; Test: from {C.TEST_START}")
    for w in data_warnings:
        L.append(f"- Data warning: {w}")
    L.append("")
    for per in periods:
        L.append(f"## Performance, {per} period\n")
        L.append(md_table(perf_table(nets, per)) + "\n")
    for per in periods:
        t = tests[per]
        mt, ab, pr = t["mean_test"], t["alpha_beta_vs_EW"], t["panel_regression"]
        L.append(f"## Significance, {per} period (TSMOM net of costs)\n")
        L.append(f"- Net Sharpe **{t['sharpe']:.2f}**; analytic 95% CI "
                 f"[{t['sharpe_ci_analytic'][0]:.2f}, {t['sharpe_ci_analytic'][1]:.2f}]; "
                 f"block-bootstrap 95% CI [{t['sharpe_ci_bootstrap'][0]:.2f}, {t['sharpe_ci_bootstrap'][1]:.2f}]")
        L.append(f"- Mean return test (Newey-West, {mt['lags']} lags): {mt['ann_mean']*100:.2f}%/yr, "
                 f"t = {mt['t']:.2f}, p = {mt['p']:.3f}")
        L.append(f"- Circular-shift null ({C.N_PERM} draws): null mean Sharpe {t['null_mean']:.2f}, "
                 f"95th pct {t['null_p95']:.2f}; one-sided permutation p = **{t['perm_p']:.3f}**")
        L.append(f"- Regression on equal-weight benchmark: alpha {ab['alpha_ann']*100:.2f}%/yr "
                 f"(t = {ab['alpha_t']:.2f}), beta {ab['beta']:.2f}")
        L.append(f"- Panel predictive regression (next-month vol-scaled return on sign signal, "
                 f"clustered by month): coef {pr['coef']:.3f}, t = {pr['t']:.2f}, "
                 f"hit rate {pr['hit_rate']:.1%}, n = {pr['n_obs']}\n")
    L.append("## Robustness\n")
    L.append(f"Parameter grid, net Sharpe (**{len(C.GRID_LOOKBACKS) * len(C.GRID_SKIPS)} "
             "configurations were examined; none was selected**; the frozen spec is lookback "
             f"{C.LOOKBACK}, skip {C.SKIP}):\n")
    for per in periods:
        g = grid[per].copy()
        g.index = [f"{i}d" for i in g.index]
        g.columns = [f"skip {c}" for c in g.columns]
        L.append(f"*{per}*\n\n" + md_table(g) + "\n")
    L.append("Net Sharpe vs one-way transaction cost (bps):\n")
    L.append(md_table(cost_tbl) + "\n")
    L.append("Asset-class dependence (net Sharpe):\n")
    L.append(md_table(cls_tbl) + "\n")
    L.append(f"Random {C.SUBSET_SIZE}-asset sub-universes ({C.N_SUBSETS} draws, {primary} period): "
             f"median Sharpe {np.median(sub):.2f}, 5th-95th pct "
             f"[{np.percentile(sub, 5):.2f}, {np.percentile(sub, 95):.2f}], "
             f"{(sub > 0).mean():.0%} positive. (Draws overlap heavily, so they are not independent.)\n")
    L.append("Calendar-year net return of TSMOM (%):\n")
    L.append(md_table(yearly.to_frame("return %").T, "{:.1f}") + "\n")
    if criteria:
        L.append("## Pre-registered decision criteria (see HYPOTHESIS.md)\n")
        for desc, ok, detail in criteria:
            L.append(f"- [{'PASS' if ok else 'FAIL'}] {desc}: {detail}")
        verdict = "SUPPORTED" if all(c[1] for c in criteria) else "NOT SUPPORTED"
        L.append(f"\n**Verdict: hypothesis {verdict} under the pre-registered criteria.**\n")
    (out / "results.md").write_text("\n".join(L))

    metrics = {"tests": tests, "grid": {k: v.to_dict() for k, v in grid.items()},
               "cost_sensitivity": cost_tbl.to_dict(), "asset_class": cls_tbl.to_dict(),
               "subsets": {"median": float(np.median(sub)), "frac_positive": float((sub > 0).mean())},
               "criteria": [{"criterion": d, "pass": bool(o), "detail": x} for d, o, x in criteria]}
    (out / "metrics.json").write_text(json.dumps(jsonable(metrics), indent=2))
    print(f"Wrote {out / 'results.md'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--synthetic", choices=["null", "trend"])
    ap.add_argument("--final", action="store_true", help="include the held-out test period")
    a = ap.parse_args()
    main(a.synthetic, a.final)
