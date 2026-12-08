# ETF ranking backtest: results

Implements `research/PLAN.md` (committed before this code). Historical test only; nothing in the live trial was changed.

## Sample

- First eligible formation date t0: **2007-02-06** (all 9 ETFs with 252 days of history; DBC starts 2006-02-03).
- Eligible non-overlapping 20-day windows: **249** (formation dates 2007-02-06 to 2026-10-23); development (<2017): 125, check (2017+): 124.
- Excluded windows: 0 (none failed the data checks).
- Data files (SHA-256, first 16): SPY.csv f0c68209ca0f81f6, IWM.csv dae72c989a90b4f0, EFA.csv 3dd40a1839c3b2c0, EEM.csv 299cbf2baaaefa33, TLT.csv fdac3960f712261b, IEF.csv 61c6604b572151ca, GLD.csv fd8ebcdb0e6fcb9f, DBC.csv 5514f9fb3ea0c8d1, VNQ.csv c4ab6b819e4cc9c6, BIL.csv 4f4fbaa337e3677b

## 1. Ranking skill

Primary metric: mean Spearman rank correlation (IC). Random rankings: 1000 draws, mean IC -0.001, 95th percentile +0.034.

|                                       | S0 12-1 momentum   | S1 vol-adjusted momentum   |
|:--------------------------------------|:-------------------|:---------------------------|
| windows                               | 249                | 249                        |
| mean IC (primary)                     | +0.039             | +0.027                     |
| t-stat                                | +1.31              | +0.91                      |
| permutation p                         | 0.034              | 0.107                      |
| IC dev (<2017)                        | +0.039             | +0.023                     |
| IC check (2017+)                      | +0.040             | +0.031                     |
| % windows IC>0                        | +51.41%            | +49.80%                    |
| top3 - bottom3 / window               | +0.30%             | +0.33%                     |
| top3 beats EW (hit rate)              | +55.02%            | +52.21%                    |
| top3 - EW / window                    | +0.19%             | +0.07%                     |
| best year                             | 2008               | 2008                       |
| top3 - EW / window, best year removed | +0.07%             | -0.07%                     |
| years with IC>0                       | 12/20              | 11/20                      |

### IC by calendar year

|      |   S0 12-1 momentum |   S1 vol-adjusted momentum |
|-----:|-------------------:|---------------------------:|
| 2007 |               0.07 |                      -0.05 |
| 2008 |               0.05 |                       0.06 |
| 2009 |              -0.03 |                      -0.03 |
| 2010 |              -0.08 |                      -0.19 |
| 2011 |               0.01 |                       0.06 |
| 2012 |              -0.06 |                      -0.07 |
| 2013 |               0.41 |                       0.42 |
| 2014 |               0.28 |                       0.32 |
| 2015 |               0.04 |                       0.01 |
| 2016 |              -0.3  |                      -0.3  |
| 2017 |               0.19 |                       0.2  |
| 2018 |              -0.28 |                      -0.27 |
| 2019 |              -0.04 |                      -0.09 |
| 2020 |              -0.17 |                      -0.15 |
| 2021 |               0.09 |                       0.07 |
| 2022 |               0.1  |                       0.08 |
| 2023 |               0.11 |                       0.15 |
| 2024 |               0.25 |                       0.21 |
| 2025 |               0.18 |                       0.12 |
| 2026 |              -0.07 |                      -0.02 |

### Leave one ETF out (mean IC; top-3 minus EW per window)

| ETF removed   |   S0 12-1 momentum |   S1 vol-adjusted momentum |
|:--------------|-------------------:|---------------------------:|
| DBC           |              0.023 |                      0.01  |
| EEM           |              0.028 |                      0.016 |
| EFA           |              0.048 |                      0.034 |
| GLD           |              0.042 |                      0.02  |
| IEF           |              0.039 |                      0.031 |
| IWM           |              0.054 |                      0.042 |
| SPY           |              0.035 |                      0.021 |
| TLT           |              0.042 |                      0.031 |
| VNQ           |              0.04  |                      0.033 |

### Which ETFs supplied the top-3 excess

| ETF   | S0 12-1 momentum   | S1 vol-adjusted momentum   |
|:------|:-------------------|:---------------------------|
| DBC   | +0.035%            | +0.023%                    |
| EEM   | +0.019%            | +0.016%                    |
| EFA   | +0.018%            | -0.026%                    |
| GLD   | +0.090%            | +0.121%                    |
| IEF   | -0.038%            | -0.028%                    |
| IWM   | -0.003%            | -0.019%                    |
| SPY   | +0.057%            | +0.046%                    |
| TLT   | -0.012%            | -0.060%                    |
| VNQ   | +0.028%            | +0.002%                    |

## 2. Simulated trading (same dates, next-open execution, 0.08%/side costs)

| strategy                          | period        | annual return   | volatility   |   Sharpe | worst drop   | turnover / yr   | costs paid $   |
|:----------------------------------|:--------------|:----------------|:-------------|---------:|:-------------|:----------------|:---------------|
| Top-3 by S0 12-1 momentum         | full          | +8.74%          | +14.55%      |     0.65 | -25.83%      | 4.5x            | $869           |
| Top-3 by S0 12-1 momentum         | dev (<2017)   | +7.14%          | +15.42%      |     0.52 | -20.49%      | 4.5x            | $283           |
| Top-3 by S0 12-1 momentum         | check (2017+) | +10.28%         | +13.63%      |     0.79 | -25.83%      | 4.5x            | $586           |
| Top-3 by S1 vol-adjusted momentum | full          | +6.85%          | +13.59%      |     0.56 | -24.96%      | 4.5x            | $688           |
| Top-3 by S1 vol-adjusted momentum | dev (<2017)   | +5.60%          | +13.74%      |     0.47 | -20.91%      | 4.8x            | $278           |
| Top-3 by S1 vol-adjusted momentum | check (2017+) | +8.06%          | +13.44%      |     0.64 | -23.74%      | 4.2x            | $410           |
| Equal weight (9 ETFs)             | full          | +6.45%          | +13.23%      |     0.54 | -38.83%      | 0.3x            | $44            |
| Equal weight (9 ETFs)             | dev (<2017)   | +4.80%          | +15.00%      |     0.39 | -38.83%      | 0.3x            | $18            |
| Equal weight (9 ETFs)             | check (2017+) | +8.10%          | +11.19%      |     0.75 | -22.12%      | 0.3x            | $26            |
| Current Trend Follower            | full          | +4.85%          | +7.88%       |     0.64 | -16.37%      | 2.8x            | $357           |
| Current Trend Follower            | dev (<2017)   | +4.40%          | +7.15%       |     0.64 | -12.83%      | 2.4x            | $124           |
| Current Trend Follower            | check (2017+) | +5.26%          | +8.55%       |     0.64 | -16.37%      | 3.0x            | $232           |

### Calendar-year returns

|   date | Top-3 by S0 12-1 momentum   | Top-3 by S1 vol-adjusted momentum   | Equal weight (9 ETFs)   | Current Trend Follower   |
|-------:|:----------------------------|:------------------------------------|:------------------------|:-------------------------|
|   2007 | +7.67%                      | +4.18%                              | +9.52%                  | +9.76%                   |
|   2008 | +8.77%                      | +16.07%                             | -20.27%                 | +2.57%                   |
|   2009 | +1.98%                      | +2.07%                              | +21.42%                 | -3.51%                   |
|   2010 | +19.74%                     | +5.69%                              | +17.77%                 | +13.87%                  |
|   2011 | +3.04%                      | +1.88%                              | +3.33%                  | +2.77%                   |
|   2012 | +6.69%                      | +6.32%                              | +12.15%                 | +6.15%                   |
|   2013 | +30.02%                     | +26.95%                             | +2.56%                  | +8.62%                   |
|   2014 | +9.96%                      | +12.87%                             | +4.09%                  | +4.35%                   |
|   2015 | -5.44%                      | -9.13%                              | -6.20%                  | -4.14%                   |
|   2016 | -6.93%                      | -6.81%                              | +9.76%                  | +4.46%                   |
|   2017 | +23.10%                     | +12.25%                             | +14.58%                 | +13.04%                  |
|   2018 | -16.07%                     | -13.71%                             | -6.76%                  | -6.65%                   |
|   2019 | +23.37%                     | +26.96%                             | +20.10%                 | +11.83%                  |
|   2020 | +14.41%                     | +1.53%                              | +14.08%                 | +0.34%                   |
|   2021 | +11.25%                     | +8.25%                              | +12.79%                 | +10.56%                  |
|   2022 | -5.77%                      | -4.05%                              | -14.32%                 | -11.09%                  |
|   2023 | +14.60%                     | +14.96%                             | +10.78%                 | +8.26%                   |
|   2024 | +16.60%                     | +14.78%                             | +7.91%                  | +9.84%                   |
|   2025 | +29.09%                     | +24.43%                             | +19.95%                 | +13.20%                  |
|   2026 | +0.73%                      | +1.78%                              | +6.94%                  | +6.44%                   |

