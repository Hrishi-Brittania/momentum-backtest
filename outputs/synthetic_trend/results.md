# Results (auto-generated)

> **SYNTHETIC SELF-CHECK (trend world).** These numbers say nothing about markets.

- Data: SYNTHETIC 'trend' world (pipeline self-check, not real data)
- Sample used: 2006-01-02 to 2025-12-31; first position on 2007-01-01
- Spec (frozen): lookback 252d, skip 21d, EWMA vol span 60, target vol 10%/asset, leverage cap 3.0x, monthly rebalance, 5 bps one-way cost
- Train: up to 2016-12-31; Test: from 2017-01-01

## Performance, train period

|  | days | ann ret % | ann vol % | sharpe | max DD % | calmar | hit rate % | skew |
|---|---|---|---|---|---|---|---|---|
| TSMOM, net | 2610 | 2.36 | 2.29 | 1.03 | -3.47 | 0.68 | 52.41 | -0.04 |
| TSMOM, gross | 2610 | 2.48 | 2.29 | 1.08 | -3.42 | 0.72 | 52.45 | -0.04 |
| Always-long vol-scaled, net | 2610 | 1.36 | 2.23 | 0.61 | -4.22 | 0.32 | 51.99 | -0.02 |
| Equal-weight 1/N, net | 2610 | 1.50 | 3.61 | 0.41 | -7.80 | 0.19 | 51.42 | -0.04 |

## Performance, test period

|  | days | ann ret % | ann vol % | sharpe | max DD % | calmar | hit rate % | skew |
|---|---|---|---|---|---|---|---|---|
| TSMOM, net | 2348 | 1.45 | 2.25 | 0.65 | -5.89 | 0.25 | 51.49 | -0.08 |
| TSMOM, gross | 2348 | 1.57 | 2.25 | 0.70 | -5.74 | 0.27 | 51.58 | -0.08 |
| Always-long vol-scaled, net | 2348 | 3.17 | 2.25 | 1.41 | -3.52 | 0.90 | 54.47 | 0.01 |
| Equal-weight 1/N, net | 2348 | 4.39 | 3.68 | 1.19 | -5.49 | 0.80 | 53.36 | 0.04 |

## Significance, train period (TSMOM net of costs)

- Net Sharpe **1.03**; analytic 95% CI [0.42, 1.64]; block-bootstrap 95% CI [0.47, 1.60]
- Mean return test (Newey-West, 8 lags): 2.36%/yr, t = 3.40, p = 0.001
- Circular-shift null (1000 draws): null mean Sharpe 0.01, 95th pct 0.67; one-sided permutation p = **0.005**
- Regression on equal-weight benchmark: alpha 2.36%/yr (t = 3.39), beta 0.00
- Panel predictive regression (next-month vol-scaled return on sign signal, clustered by month): coef 0.074, t = 3.59, hit rate 53.0%, n = 2400

## Significance, test period (TSMOM net of costs)

- Net Sharpe **0.65**; analytic 95% CI [0.00, 1.29]; block-bootstrap 95% CI [0.00, 1.31]
- Mean return test (Newey-West, 8 lags): 1.45%/yr, t = 1.91, p = 0.056
- Circular-shift null (1000 draws): null mean Sharpe -0.08, 95th pct 0.50; one-sided permutation p = **0.018**
- Regression on equal-weight benchmark: alpha 1.21%/yr (t = 1.60), beta 0.06
- Panel predictive regression (next-month vol-scaled return on sign signal, clustered by month): coef 0.039, t = 1.76, hit rate 51.9%, n = 2140

## Robustness

Parameter grid, net Sharpe (**10 configurations were examined; none was selected**; the frozen spec is lookback 252, skip 21):

*train*

|  | skip 0 | skip 21 |
|---|---|---|
| 63d | 0.84 | 0.81 |
| 126d | 0.90 | 0.64 |
| 189d | 1.04 | 0.76 |
| 252d | 1.14 | 1.03 |
| 378d | 0.98 | 1.12 |

*test*

|  | skip 0 | skip 21 |
|---|---|---|
| 63d | 0.93 | 0.67 |
| 126d | 0.93 | 0.56 |
| 189d | 0.80 | 0.96 |
| 252d | 0.74 | 0.65 |
| 378d | 0.62 | 0.44 |

Net Sharpe vs one-way transaction cost (bps):

|  | train | test |
|---|---|---|
| 0 | 1.08 | 0.70 |
| 2 | 1.06 | 0.68 |
| 5 | 1.03 | 0.65 |
| 10 | 0.97 | 0.60 |
| 20 | 0.86 | 0.49 |

Asset-class dependence (net Sharpe):

|  | train Sharpe | test Sharpe |
|---|---|---|
| drop bond | 0.77 | 0.72 |
| only bond | 0.70 | 0.08 |
| drop commodity | 0.95 | 0.45 |
| only commodity | 0.38 | 0.57 |
| drop equity | 0.89 | 0.30 |
| only equity | 0.56 | 0.62 |
| drop fx | 0.95 | 0.73 |
| only fx | 0.41 | -0.15 |

Random 15-asset sub-universes (200 draws, test period): median Sharpe 0.55, 5th-95th pct [0.28, 0.85], 100% positive. (Draws overlap heavily, so they are not independent.)

Calendar-year net return of TSMOM (%):

|  | 2007 | 2008 | 2009 | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| return % | 1.3 | 0.9 | 0.4 | 5.0 | 6.0 | 0.5 | 1.6 | 2.3 | 0.1 | 6.5 | -0.1 | 3.9 | 5.3 | -2.6 | 1.0 | 2.1 | 1.0 | -0.2 | 3.1 |

## Pre-registered decision criteria (see HYPOTHESIS.md)

- [FAIL] Test net return > 0 with Newey-West p < 0.05: mean 1.45%/yr, t=1.91, p=0.056
- [PASS] Beats circular-shift null (perm. p < 0.05): p=0.018
- [PASS] Test net Sharpe > 0 at 10 bps cost: Sharpe=0.60
- [PASS] >= 70% of lookback/skip grid cells have test Sharpe > 0: 100% of cells
- [PASS] >= 70% of random sub-universes have test Sharpe > 0: 100% of draws
- [PASS] Test Sharpe > 0 after dropping any one asset class: bond: 0.72, commodity: 0.45, equity: 0.30, fx: 0.73

**Verdict: hypothesis NOT SUPPORTED under the pre-registered criteria.**
