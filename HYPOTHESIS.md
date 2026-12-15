# Hypothesis (written before any real data was loaded)

> **Commit this file before running `python -m src.data`.** The git history is
> your evidence that the hypothesis and decision rules came first.

## Question

Does an asset's own past return over the last 12 months (skipping the most
recent month) predict the sign of its next-month return, across a diversified
set of liquid ETFs, by enough to survive transaction costs and to be
distinguishable from luck?

## Signal

Time-series momentum (TSMOM): for each asset on each month-end,

    signal = sign( log P[t-21] - log P[t-252] )

Long if past 12-1 month return is positive, short if negative. Each position
is scaled by `10% / EWMA volatility` (capped at 3x) and averaged across assets.
Weights are updated monthly and traded at the close.

## Why it might work

1. **Under-reaction / slow information diffusion.** Investors anchor to old
   information and adjust gradually, so price changes continue.
2. **Herding and flow persistence.** Fund flows and trend-following capital
   reinforce moves over months.
3. **Hedging-pressure and policy effects.** Central-bank and commodity-producer
   behaviour can produce persistent, predictable price moves.

Evidence in favour is mostly from the academic literature (e.g. Moskowitz, Ooi
& Pedersen 2012, "Time series momentum"; Jegadeesh & Titman 1993 for the
cross-sectional version). It is also widely known, so I expect any edge to be
**smaller than in the original papers** (publication decay, crowding, and the
fact that 2009-2020 was a hard period for trend-following).

## Parameters, fixed in advance

| Item | Value | Source of the choice |
|---|---|---|
| Lookback / skip | 252 / 21 trading days | convention in the literature, not tuned |
| Vol estimate | EWMA, span 60 | convention |
| Vol target per asset | 10%, leverage cap 3x | convention |
| Rebalance | monthly | limits turnover |
| Cost | 5 bps one-way | liquid ETFs; also tested at 0, 2, 10, 20 |
| Train | 2006-2016 | contains 2008 |
| Test | 2017-01-01 onward (the supplied file ends 2026-12-14) | contains 2020, 2022; **not looked at during development** |

Other lookbacks and skips are reported as a robustness check only. They are
**not** used to pick the "best" parameters.

## Baselines

1. Always-long, same vol-scaling (separates the signal from long bias and sizing).
2. Equal-weight 1/N buy-and-hold.
3. Circular-shift null: the signal's own weight series, misaligned in time
   against returns, 1000 draws.

## Decision rule: the hypothesis is SUPPORTED only if ALL hold on the test period

1. Net-of-cost mean return > 0 with Newey-West p < 0.05.
2. Net Sharpe beats the circular-shift null (one-sided permutation p < 0.05).
3. Net Sharpe is still > 0 at 10 bps one-way cost.
4. At least 70% of the lookback/skip grid cells have test Sharpe > 0.
5. At least 70% of 200 random 15-asset sub-universes have test Sharpe > 0.
6. Test Sharpe stays > 0 after dropping any one asset class.

If any criterion fails, the result is reported as **not supported**. A null
result is a valid result.

## What would make me distrust a positive result

- It only appears in one asset class or one crisis year.
- It disappears at modest costs.
- It does not beat "always long, vol-scaled" (then it is just sizing and beta).
- The grid shows a single lucky cell surrounded by negative ones.

## Universe (amended before any real-data result was computed)

20 ETFs: equity = SPY, QQQ, IWM, EFA, EEM, VNQ, XLE, XLF, XLK, XLV;
bond = TLT, IEF, SHY, LQD, HYG; commodity = DBA, DBC, GLD, SLV, USO.
This replaces the earlier draft universe (TIP, AGG, UUP, FXE, XLU instead of DBA,
SHY, USO, XLF, XLK) to match the price file actually supplied. The change was made
BEFORE any real-data performance number was computed. There is no currency class,
so criterion 6 (drop any one asset class) uses three classes. DBA, HYG, SLV and USO
launched after 2006-01, and blanks are not filled, so early years trade a smaller
universe. The strategy parameters and the six criteria are unchanged.

## Protocol

1. Commit this file.
2. Download data (`python -m src.data`) and commit the raw CSV unchanged.
3. Develop and debug with `python -m src.run_all` (train only; test rows are
   removed before any computation).
4. Freeze the code. Run `python -m src.run_all --final` **once**.
5. Report whatever comes out. If the code is changed after step 4, say so in
   the README and treat the test period as contaminated.
