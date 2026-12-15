# Does time-series momentum survive costs and luck?

A from-scratch backtest of a simple 12-1 month time-series momentum (TSMOM)
signal on 20 diversified ETFs (equities, bonds, commodities),
2006 to 2026-12-14 (the supplied file). The aim is not a profitable-looking curve but a defensible answer
to one question:

> Does a simple momentum signal have predictive power once you account for
> transaction costs and the chance that it is just luck?

The hypothesis, parameters and pass/fail rules are in
[`HYPOTHESIS.md`](HYPOTHESIS.md) and were fixed **before** the real data was
loaded.

## Status

**Real-data results: not yet filled in.** The pipeline has been validated on
synthetic data (see "Pipeline self-check") but the real-data run is yours to do.
After `python -m src.run_all --final`, copy the verdict and key numbers from
`outputs/results.md` into the Results section below, **whatever they are**.

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

git add HYPOTHESIS.md && git commit -m "Pre-register hypothesis"   # before touching data

cp <your file> data/raw/etf_adj_close.csv   # commit unchanged
python -m src.data            # records SHA-256/date range in the metadata JSON and prints data warnings
                              # (`--download` fetches from Yahoo Finance instead)
python -m src.run_all         # development run: TRAIN period only
python -m src.run_all --final # final run: adds the held-out test period (do this once)
pytest -q                     # look-ahead, timing, cost and statistics tests
```

Everything is seeded (`config.SEED`) and the raw-data file's SHA-256 is
printed in `results.md`, so another person with the same CSV gets the same numbers.

## Layout

```
HYPOTHESIS.md      question, signal, rationale, frozen parameters, decision rules
data/raw/          raw downloaded prices + metadata (never edited by hand)
src/config.py      every parameter in one place
src/data.py        download / load / validate
src/signals.py     causal signal, volatility and weight construction
src/backtest.py    hand-written engine: positions -> returns -> costs
src/stats.py       Sharpe, Newey-West and clustered regressions, bootstrap, permutation null
src/plots.py       figures
src/run_all.py     runs everything, writes outputs/
src/synthetic.py   fake data for pipeline self-checks only
tests/             unit tests
outputs/           results.md, metrics.json, figures/
```

## Method

**Universe.** 20 ETFs: SPY, QQQ, IWM, EFA, EEM, VNQ, XLE, XLF, XLK, XLV (equity);
TLT, IEF, SHY, LQD, HYG (bonds); DBA, DBC, GLD, SLV, USO (commodities).
Dividend/split-adjusted closes from the user-supplied file `data/raw/etf_adj_close.csv`
(committed unchanged; SHA-256 in `data/raw/etf_adj_close.meta.json`). The universe was
changed from an earlier draft (TIP/AGG/UUP/FXE/XLU) to this one to match the supplied
data, before any real-data result was seen. Blank cells for late-launching ETFs are not
filled; an asset only trades once it has enough history.

**Signal.** `sign(log P[t-21] - log P[t-252])` per asset, computed at each
month-end from prices up to that day only. Long if positive, short if negative.

**Portfolio.** Each position is scaled to a 10% volatility target (EWMA span 60,
leverage cap 3x), then averaged across assets. Rebalanced monthly.

**Engine.** Weights decided at the close of day *t-1* earn the return of day *t*
(`decided.shift(1)`). Costs are `turnover x 5 bps`. No backtesting library is used.

**Train/test.** Development on 2006-2016 (includes 2008). Held-out test 2017 onward
(includes 2020 and 2022). In development mode the test rows are deleted from
memory before any computation, so they cannot influence decisions.

**Statistics.**
- Mean-return t-test with Newey-West standard errors.
- Sharpe confidence intervals: analytic (Lo 2002) and circular block bootstrap.
- **Circular-shift null.** Each asset's weight series is shifted in time by a
  random offset (>= 1 year), 1000 times. This keeps the signal's persistence,
  turnover, long/short mix and sizing but destroys any real link to future
  returns. Naively shuffling days would inflate turnover and unfairly punish the
  signal under costs.
- Regression of strategy returns on an equal-weight benchmark (alpha, beta).
- Panel predictive regression: next-month vol-scaled return on the sign signal,
  standard errors clustered by month.

**Baselines.** (1) always-long with the same vol-scaling, to separate the signal
from long bias and sizing; (2) equal-weight 1/N.

**Robustness.** Lookback x skip grid (10 cells, reported not selected), cost
sensitivity 0-20 bps, drop-one and only-one asset class, 200 random 15-asset
sub-universes, calendar-year returns.

## Results

> Fill in after the final run. Report the result even if the signal fails.

| | Train (2006-2016) | Test (2017 onward) |
|---|---|---|
| Net Sharpe | | |
| Sharpe 95% CI (bootstrap) | | |
| Mean return t-stat (Newey-West) | | |
| Permutation p-value | | |
| Beats always-long vol-scaled? | | |

**Verdict under the pre-registered criteria:** _SUPPORTED / NOT SUPPORTED_

Figures (written to `outputs/figures/`): `cumulative_returns.png`,
`drawdowns.png`, `signal_distribution.png`, `permutation_null.png`,
`parameter_grid.png`, `cost_sensitivity.png`, `random_subsets.png`,
`annual_returns.png`.

## Pipeline self-check (synthetic data)

`python -m src.run_all --synthetic null` and `--synthetic trend` run the full
pipeline on fake prices where the answer is known (`outputs/synthetic_*`).
These say nothing about markets; they check that the machinery does not invent
an edge in pure noise and does detect a planted one. In the "trend" world the
detection was strong in the 11-year train sample but only borderline in the
9-year test sample, a useful reminder of how little statistical power a decade
of data has.

## Limitations

Read these before believing any number.

1. **Low statistical power.** About 19 years of data. The standard error of an
   annualised Sharpe over 9 years is roughly 0.33, so a true Sharpe of 0.3 is
   hard to tell from zero. "Not significant" does not mean "no effect".
2. **Selection and survivorship bias.** The 20 ETFs are liquid funds that exist
   today and were chosen with hindsight. Funds that closed or were never
   popular are absent. Prices for the same ETFs would look different if the
   universe had been chosen in 2006.
3. **Multiple testing.** The robustness grid examines 10 configurations and
   several slices of the universe. They are reported, not used for selection,
   but any single "significant" slice should be discounted accordingly.
4. **One historical path.** 2009-2020 (zero rates, V-shaped recoveries) was a
   famously hard period for trend-following; results may be regime-specific.
5. **Cost model is crude.** Flat 5 bps ignores market impact, borrow fees for
   shorting ETFs, financing for leverage, taxes, and the commodity-ETF roll
   yield embedded in DBC/GLD/SLV prices. Cash interest on collateral is ignored.
6. **Engine simplifications.** Weights are held constant between month-ends
   (no drift), fills are at the close, and there are no limits on short
   availability or leverage beyond the per-asset cap.
7. **Risk-weighting.** Ten of 20 assets are equities, so the portfolio is
   still equity-heavy despite vol-scaling, and correlations spike in crises.
   XLE, XLF and XLK are components of SPY, so equity exposure is partly double-counted.
8. **Null model.** The circular-shift test assumes the weight series are
   roughly stationary and does not correct for universe selection.
9. **Sharpe intervals.** The analytic interval assumes i.i.d. returns; the
   bootstrap keeps only short-range dependence (20-day blocks).
10. **Data quality.** Yahoo Finance adjusted prices can be revised
    retroactively and may contain errors. The code flags but does not fix
    them. Re-downloading may change results (the SHA-256 will show this).
11. **Process discipline.** The code enforces the train/test split, but nothing
    stops running `--final` repeatedly and tweaking. If you do, the test
    period is contaminated and you should say so.
12. **Universe-specific issues (added when the universe was fixed to the supplied
    data, before any real-data result).**
    - *USO* suffers roll decay (contango) built into its price and had the 2020
      negative-oil episode; the ETF price stayed positive but the move was extreme.
    - *SHY* has very low volatility, so 10%/vol exceeds the 3x cap and SHY sits at the
      leverage cap almost always. Its sign-of-momentum is then a (capped) short-rate
      carry/duration bet, not a 10%-vol position.
    - *XLE/XLF/XLK* overlap with SPY (see 7).
    - *Late starts.* DBA, HYG, SLV and USO (and possibly others) launched after
      2006-01. Blanks are not filled, so early years trade a smaller universe and
      the strategy and baselines are not trading the same 20 assets throughout.
    - *No currency class.* Asset-class robustness uses three classes (equity, bond,
      commodity), so "drop one class" removes a large share of the book.
13. **Regression code.** Newey-West and clustered errors are implemented in
    NumPy; `tests/test_backtest.py` cross-checks them against `statsmodels`
    when it is installed.

## References

- Moskowitz, Ooi & Pedersen (2012), *Time series momentum*, JFE.
- Jegadeesh & Titman (1993), *Returns to buying winners and selling losers*, JF.
- Lo (2002), *The statistics of Sharpe ratios*, FAJ.
- Newey & West (1987), *A simple, positive semi-definite, heteroskedasticity and autocorrelation consistent covariance matrix*, Econometrica.
- Bailey & López de Prado (2014), *The deflated Sharpe ratio*, for the multiple-testing issue (not implemented here; a natural extension).
