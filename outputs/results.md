# Results (auto-generated)

- Data: user-supplied adjusted closes, 20 ETFs; file SHA-256 `c9ce3e9236abdfd2…`
- Sample used: 2006-01-03 to 2026-12-14; first position on 2007-02-01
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

## Performance, test period

|  | days | ann ret % | ann vol % | sharpe | max DD % | calmar | hit rate % | skew |
|---|---|---|---|---|---|---|---|---|
| TSMOM, net | 2501 | 2.32 | 5.21 | 0.44 | -10.93 | 0.21 | 54.18 | -0.69 |
| TSMOM, gross | 2501 | 2.48 | 5.21 | 0.48 | -10.91 | 0.23 | 54.38 | -0.69 |
| Always-long vol-scaled, net | 2501 | 5.55 | 6.50 | 0.85 | -16.33 | 0.34 | 56.50 | -1.05 |
| Equal-weight 1/N, net | 2501 | 9.82 | 11.82 | 0.83 | -26.42 | 0.37 | 56.58 | -1.11 |

## Significance, train period (TSMOM net of costs)

- Net Sharpe **0.67**; analytic 95% CI [0.05, 1.30]; block-bootstrap 95% CI [0.11, 1.26]
- Mean return test (Newey-West, 8 lags): 3.51%/yr, t = 2.32, p = 0.020
- Circular-shift null (1000 draws): null mean Sharpe 0.44, 95th pct 0.75; one-sided permutation p = **0.102**
- Regression on equal-weight benchmark: alpha 3.27%/yr (t = 2.12), beta 0.04
- Panel predictive regression (next-month vol-scaled return on sign signal, clustered by month): coef 0.081, t = 1.87, hit rate 54.6%, n = 2350

## Significance, test period (TSMOM net of costs)

- Net Sharpe **0.44**; analytic 95% CI [-0.18, 1.07]; block-bootstrap 95% CI [-0.12, 1.05]
- Mean return test (Newey-West, 8 lags): 2.32%/yr, t = 1.44, p = 0.151
- Circular-shift null (1000 draws): null mean Sharpe 0.62, 95th pct 0.90; one-sided permutation p = **0.831**
- Regression on equal-weight benchmark: alpha 0.02%/yr (t = 0.02), beta 0.23
- Panel predictive regression (next-month vol-scaled return on sign signal, clustered by month): coef 0.011, t = 0.25, hit rate 53.9%, n = 2380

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

*test*

|  | skip 0 | skip 21 |
|---|---|---|
| 63d | 0.44 | 0.19 |
| 126d | 0.55 | 0.33 |
| 189d | 0.70 | 0.70 |
| 252d | 0.57 | 0.44 |
| 378d | 0.79 | 0.81 |

Net Sharpe vs one-way transaction cost (bps):

|  | train | test |
|---|---|---|
| 0 | 0.70 | 0.48 |
| 2 | 0.69 | 0.46 |
| 5 | 0.67 | 0.44 |
| 10 | 0.65 | 0.41 |
| 20 | 0.60 | 0.35 |

Asset-class dependence (net Sharpe):

|  | train Sharpe | test Sharpe |
|---|---|---|
| drop bond | 0.53 | 0.37 |
| only bond | 0.61 | 0.41 |
| drop commodity | 0.59 | 0.43 |
| only commodity | 0.44 | 0.17 |
| drop equity | 0.73 | 0.40 |
| only equity | 0.44 | 0.35 |

Random 15-asset sub-universes (200 draws, test period): median Sharpe 0.45, 5th-95th pct [0.31, 0.59], 100% positive. (Draws overlap heavily, so they are not independent.)

Calendar-year net return of TSMOM (%):

|  | 2007 | 2008 | 2009 | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| return % | 7.0 | 3.0 | -2.3 | 6.1 | 1.2 | 4.1 | 12.4 | 4.4 | 4.7 | -5.5 | 8.6 | -4.0 | 5.0 | -4.2 | 3.7 | 2.4 | -4.7 | 6.1 | 8.4 | 1.6 |

## Pre-registered decision criteria (see HYPOTHESIS.md)

- [FAIL] Test net return > 0 with Newey-West p < 0.05: mean 2.32%/yr, t=1.44, p=0.151
- [FAIL] Beats circular-shift null (perm. p < 0.05): p=0.831
- [PASS] Test net Sharpe > 0 at 10 bps cost: Sharpe=0.41
- [PASS] >= 70% of lookback/skip grid cells have test Sharpe > 0: 100% of cells
- [PASS] >= 70% of random sub-universes have test Sharpe > 0: 100% of draws
- [PASS] Test Sharpe > 0 after dropping any one asset class: bond: 0.37, commodity: 0.43, equity: 0.40

**Verdict: hypothesis NOT SUPPORTED under the pre-registered criteria.**
