# Results (auto-generated)

> **DEVELOPMENT RUN: train period only.** The test period was removed from memory before any computation. Run `python -m src.run_all --final` once, when the specification is frozen.

- Data: user-supplied adjusted closes, 20 ETFs; file SHA-256 `c9ce3e9236abdfd2…`
- Sample used: 2006-01-03 to 2016-12-30; first position on 2007-02-01
- Spec (frozen): lookback 252d, skip 21d, EWMA vol span 60, target vol 10%/asset, leverage cap 3.0x, monthly rebalance, 5 bps one-way cost
- Train: up to 2016-12-31; Test: from 2017-01-01
- Data warning: HYG: first price on 2007-04-11 (late start)
- Data warning: DBA: first price on 2007-01-05 (late start)

## Performance, train period

|  | days | ann ret % | ann vol % | sharpe | max DD % | calmar | hit rate % | skew |
|---|---|---|---|---|---|---|---|---|
| TSMOM, net | 2498 | 3.51 | 5.21 | 0.67 | -7.88 | 0.45 | 54.44 | -0.46 |
| TSMOM, gross | 2498 | 3.64 | 5.21 | 0.70 | -7.85 | 0.46 | 54.56 | -0.46 |
| Always-long vol-scaled, net | 2498 | 4.06 | 6.03 | 0.67 | -11.41 | 0.36 | 55.00 | -0.53 |
| Equal-weight 1/N, net | 2498 | 5.91 | 14.91 | 0.40 | -38.94 | 0.15 | 53.60 | -0.08 |

## Significance, train period (TSMOM net of costs)

- Net Sharpe **0.67**; analytic 95% CI [0.05, 1.30]; block-bootstrap 95% CI [0.11, 1.26]
- Mean return test (Newey-West, 8 lags): 3.51%/yr, t = 2.32, p = 0.020
- Circular-shift null (1000 draws): null mean Sharpe 0.46, 95th pct 0.80; one-sided permutation p = **0.129**
- Regression on equal-weight benchmark: alpha 3.27%/yr (t = 2.12), beta 0.04
- Panel predictive regression (next-month vol-scaled return on sign signal, clustered by month): coef 0.080, t = 1.85, hit rate 54.4%, n = 2330

## Robustness

Parameter grid, net Sharpe (**10 configurations were examined; none was selected**; the frozen spec is lookback 252, skip 21):

*train*

|  | skip 0 | skip 21 |
|---|---|---|
| 63d | 0.47 | 0.32 |
| 126d | 0.80 | 0.62 |
| 189d | 0.54 | 0.43 |
| 252d | 0.67 | 0.67 |
| 378d | 0.53 | 0.52 |

Net Sharpe vs one-way transaction cost (bps):

|  | train |
|---|---|
| 0 | 0.70 |
| 2 | 0.69 |
| 5 | 0.67 |
| 10 | 0.65 |
| 20 | 0.60 |

Asset-class dependence (net Sharpe):

|  | train Sharpe |
|---|---|
| drop bond | 0.53 |
| only bond | 0.61 |
| drop commodity | 0.59 |
| only commodity | 0.44 |
| drop equity | 0.73 |
| only equity | 0.44 |

Random 15-asset sub-universes (200 draws, train period): median Sharpe 0.65, 5th-95th pct [0.53, 0.79], 100% positive. (Draws overlap heavily, so they are not independent.)

Calendar-year net return of TSMOM (%):

|  | 2007 | 2008 | 2009 | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 |
|---|---|---|---|---|---|---|---|---|---|---|
| return % | 7.0 | 3.0 | -2.3 | 6.1 | 1.2 | 4.1 | 12.4 | 4.4 | 4.7 | -5.5 |
