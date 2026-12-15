# Results (auto-generated)

> **SYNTHETIC SELF-CHECK (null world).** These numbers say nothing about markets.

- Data: SYNTHETIC 'null' world (pipeline self-check, not real data)
- Sample used: 2006-01-02 to 2025-12-31; first position on 2007-01-01
- Spec (frozen): lookback 252d, skip 21d, EWMA vol span 60, target vol 10%/asset, leverage cap 3.0x, monthly rebalance, 5 bps one-way cost
- Train: up to 2016-12-31; Test: from 2017-01-01

## Performance, train period

|  | days | ann ret % | ann vol % | sharpe | max DD % | calmar | hit rate % | skew |
|---|---|---|---|---|---|---|---|---|
| TSMOM, net | 2610 | 0.08 | 2.34 | 0.03 | -6.23 | 0.01 | 49.81 | 0.05 |
| TSMOM, gross | 2610 | 0.22 | 2.34 | 0.10 | -5.97 | 0.04 | 49.85 | 0.05 |
| Always-long vol-scaled, net | 2610 | 1.48 | 2.23 | 0.66 | -3.72 | 0.40 | 52.64 | -0.02 |
| Equal-weight 1/N, net | 2610 | 1.77 | 3.61 | 0.49 | -6.21 | 0.28 | 51.76 | -0.04 |

## Performance, test period

|  | days | ann ret % | ann vol % | sharpe | max DD % | calmar | hit rate % | skew |
|---|---|---|---|---|---|---|---|---|
| TSMOM, net | 2348 | 1.07 | 2.27 | 0.47 | -5.43 | 0.20 | 50.55 | 0.09 |
| TSMOM, gross | 2348 | 1.19 | 2.27 | 0.53 | -5.15 | 0.23 | 50.64 | 0.09 |
| Always-long vol-scaled, net | 2348 | 3.19 | 2.25 | 1.42 | -3.00 | 1.07 | 54.73 | 0.01 |
| Equal-weight 1/N, net | 2348 | 4.43 | 3.68 | 1.20 | -5.23 | 0.85 | 53.24 | 0.04 |

## Significance, train period (TSMOM net of costs)

- Net Sharpe **0.03**; analytic 95% CI [-0.57, 0.64]; block-bootstrap 95% CI [-0.52, 0.58]
- Mean return test (Newey-West, 8 lags): 0.08%/yr, t = 0.11, p = 0.909
- Circular-shift null (1000 draws): null mean Sharpe 0.13, 95th pct 0.62; one-sided permutation p = **0.616**
- Regression on equal-weight benchmark: alpha 0.08%/yr (t = 0.11), beta 0.00
- Panel predictive regression (next-month vol-scaled return on sign signal, clustered by month): coef 0.005, t = 0.29, hit rate 50.7%, n = 2400

## Significance, test period (TSMOM net of costs)

- Net Sharpe **0.47**; analytic 95% CI [-0.17, 1.11]; block-bootstrap 95% CI [-0.16, 1.14]
- Mean return test (Newey-West, 8 lags): 1.07%/yr, t = 1.41, p = 0.157
- Circular-shift null (1000 draws): null mean Sharpe 0.10, 95th pct 0.63; one-sided permutation p = **0.132**
- Regression on equal-weight benchmark: alpha 0.66%/yr (t = 0.90), beta 0.09
- Panel predictive regression (next-month vol-scaled return on sign signal, clustered by month): coef 0.022, t = 0.93, hit rate 51.4%, n = 2140

## Robustness

Parameter grid, net Sharpe (**10 configurations were examined; none was selected**; the frozen spec is lookback 252, skip 21):

*train*

|  | skip 0 | skip 21 |
|---|---|---|
| 63d | -0.05 | -0.23 |
| 126d | -0.24 | -0.62 |
| 189d | 0.09 | -0.06 |
| 252d | 0.09 | 0.03 |
| 378d | -0.06 | -0.09 |

*test*

|  | skip 0 | skip 21 |
|---|---|---|
| 63d | 0.23 | 0.36 |
| 126d | 0.29 | -0.05 |
| 189d | 0.59 | 0.60 |
| 252d | 0.51 | 0.47 |
| 378d | 0.30 | 0.02 |

Net Sharpe vs one-way transaction cost (bps):

|  | train | test |
|---|---|---|
| 0 | 0.10 | 0.53 |
| 2 | 0.07 | 0.50 |
| 5 | 0.03 | 0.47 |
| 10 | -0.03 | 0.42 |
| 20 | -0.15 | 0.30 |

Asset-class dependence (net Sharpe):

|  | train Sharpe | test Sharpe |
|---|---|---|
| drop bond | 0.19 | 0.43 |
| only bond | -0.23 | 0.20 |
| drop commodity | 0.01 | 0.40 |
| only commodity | 0.07 | 0.26 |
| drop equity | -0.00 | 0.23 |
| only equity | 0.05 | 0.44 |
| drop fx | -0.06 | 0.54 |
| only fx | 0.31 | -0.14 |

Random 15-asset sub-universes (200 draws, test period): median Sharpe 0.42, 5th-95th pct [0.08, 0.70], 99% positive. (Draws overlap heavily, so they are not independent.)

Calendar-year net return of TSMOM (%):

|  | 2007 | 2008 | 2009 | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| return % | 1.6 | -0.9 | -3.3 | 3.6 | 0.2 | 0.3 | 0.3 | -2.3 | 0.3 | 0.9 | -1.1 | 1.6 | 4.1 | 2.9 | -1.1 | 1.0 | -0.6 | -0.4 | 3.5 |

## Pre-registered decision criteria (see HYPOTHESIS.md)

- [FAIL] Test net return > 0 with Newey-West p < 0.05: mean 1.07%/yr, t=1.41, p=0.157
- [FAIL] Beats circular-shift null (perm. p < 0.05): p=0.132
- [PASS] Test net Sharpe > 0 at 10 bps cost: Sharpe=0.42
- [PASS] >= 70% of lookback/skip grid cells have test Sharpe > 0: 90% of cells
- [PASS] >= 70% of random sub-universes have test Sharpe > 0: 99% of draws
- [PASS] Test Sharpe > 0 after dropping any one asset class: bond: 0.43, commodity: 0.40, equity: 0.23, fx: 0.54

**Verdict: hypothesis NOT SUPPORTED under the pre-registered criteria.**
