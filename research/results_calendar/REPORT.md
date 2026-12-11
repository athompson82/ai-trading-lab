# Calendar effects: results

Implements `research/CALENDAR_PLAN.md` (committed before this code). Historical test only; the live trial is unchanged.

## Sample

- SPY daily returns 2006-01-04 to 2026-12-09 (5266 days); development (<2017) and check (2017+) as in the plan.
- Scheduled Fed statement days in range: 167 (unscheduled meetings, conference calls and notation votes excluded). Not trading days: none.
- Data files (SHA-256, first 16): SPY.csv 43854bd4a5581713, IWM.csv d0765f7432a80348, EFA.csv 7e2f830c3baff329, BIL.csv 84ee880b36604833, fomc_dates.csv 1e2fcfcd9c36ce9c

## 1. Are the effects real? (SPY; daily %, metric as defined in the plan)

| effect   | period                          |   metric (daily, %) |      t |   effect days |   all days |
|:---------|:--------------------------------|--------------------:|-------:|--------------:|-----------:|
| E1       | full                            |               0.215 |  2.192 |           167 |       5266 |
| E1       | dev (<2017)                     |               0.419 |  2.895 |            88 |       2768 |
| E1       | check (2017+)                   |              -0.012 | -0.092 |            79 |       2498 |
| E1       | E1 after publication (2015-03+) |               0.021 |  0.186 |            94 |       2963 |
| E2       | full                            |               0.012 |  0.307 |          1007 |       5266 |
| E2       | dev (<2017)                     |              -0.003 | -0.051 |           527 |       2768 |
| E2       | check (2017+)                   |               0.029 |  0.524 |           480 |       2498 |
| E3       | full                            |               0.02  |  1.27  |          5266 |       5266 |
| E3       | dev (<2017)                     |               0.012 |  0.541 |          2768 |       2768 |
| E3       | check (2017+)                   |               0.029 |  1.297 |          2498 |       2498 |

### By calendar year (SPY, daily %)

|   year |     E1 |     E2 |     E3 |
|-------:|-------:|-------:|-------:|
|   2006 |  0.078 | -0.041 |  0.02  |
|   2007 |  0.605 | -0.029 |  0.092 |
|   2008 |  1.657 | -0.037 |  0.052 |
|   2009 |  1.085 | -0.06  | -0.04  |
|   2010 |  0.126 |  0.308 |  0.001 |
|   2011 |  0.2   | -0.05  |  0.03  |
|   2012 |  0.587 |  0.142 | -0.014 |
|   2013 | -0.054 | -0.029 | -0.006 |
|   2014 |  0.139 | -0.095 |  0.031 |
|   2015 |  0.346 | -0.058 |  0.029 |
|   2016 | -0.16  | -0.083 | -0.06  |
|   2017 |  0.024 |  0.021 |  0.032 |
|   2018 | -0.41  | -0.018 |  0.124 |
|   2019 | -0.074 | -0.05  |  0.002 |
|   2020 |  0.631 |  0.294 |  0.046 |
|   2021 | -0.053 | -0.074 |  0.027 |
|   2022 |  0.605 |  0.034 | -0.038 |
|   2023 | -0.057 |  0.052 | -0.049 |
|   2024 | -0.235 | -0.23  |  0.081 |
|   2025 |  0.12  | -0.049 | -0.004 |
|   2026 | -0.585 |  0.32  |  0.074 |

### Robustness: IWM and EFA

| asset   | effect   | period                          |   metric (daily, %) |      t |   effect days |   all days |
|:--------|:---------|:--------------------------------|--------------------:|-------:|--------------:|-----------:|
| IWM     | E1       | full                            |               0.273 |  2.015 |           167 |       5266 |
| IWM     | E1       | dev (<2017)                     |               0.483 |  2.392 |            88 |       2768 |
| IWM     | E1       | check (2017+)                   |               0.04  |  0.227 |            79 |       2498 |
| IWM     | E1       | E1 after publication (2015-03+) |               0.068 |  0.434 |            94 |       2963 |
| IWM     | E2       | full                            |              -0.029 | -0.545 |          1007 |       5266 |
| IWM     | E2       | dev (<2017)                     |              -0.038 | -0.494 |           527 |       2768 |
| IWM     | E2       | check (2017+)                   |              -0.019 | -0.261 |           480 |       2498 |
| IWM     | E3       | full                            |               0.051 |  2.419 |          5266 |       5266 |
| IWM     | E3       | dev (<2017)                     |               0.016 |  0.539 |          2768 |       2768 |
| IWM     | E3       | check (2017+)                   |               0.09  |  3.062 |          2498 |       2498 |
| EFA     | E1       | full                            |               0.357 |  3.394 |           167 |       5266 |
| EFA     | E1       | dev (<2017)                     |               0.537 |  3.198 |            88 |       2768 |
| EFA     | E1       | check (2017+)                   |               0.156 |  1.325 |            79 |       2498 |
| EFA     | E1       | E1 after publication (2015-03+) |               0.188 |  1.739 |            94 |       2963 |
| EFA     | E2       | full                            |               0.009 |  0.19  |          1007 |       5266 |
| EFA     | E2       | dev (<2017)                     |               0.013 |  0.18  |           527 |       2768 |
| EFA     | E2       | check (2017+)                   |               0.004 |  0.07  |           480 |       2498 |
| EFA     | E3       | full                            |              -0.028 | -1.581 |          5266 |       5266 |
| EFA     | E3       | dev (<2017)                     |              -0.046 | -1.692 |          2768 |       2768 |
| EFA     | E3       | check (2017+)                   |              -0.008 | -0.366 |          2498 |       2498 |

## 2. Simulated trading (SPY, US$5,000, 0.08% per side per switch)

| strategy                   | period        | annual return   | volatility   |   Sharpe | worst drop   | days invested   |   trades / yr |   costs paid $ |
|:---------------------------|:--------------|:----------------|:-------------|---------:|:-------------|:----------------|--------------:|---------------:|
| Buy & hold                 | full          | +10.68%         | +19.22%      |    0.624 | -55.20%      | +100.00%        |         0.048 |          4     |
| Buy & hold                 | dev (<2017)   | +7.48%          | +20.10%      |    0.459 | -55.20%      | +100.00%        |         0.091 |          4     |
| Buy & hold                 | check (2017+) | +14.35%         | +18.21%      |    0.828 | -33.70%      | +100.00%        |         0     |          0     |
| E1 at the close            | full          | +1.97%          | +3.59%       |    0.562 | -5.10%       | +3.17%          |        15.935 |       1738.68  |
| E1 at the close            | dev (<2017)   | +2.52%          | +3.95%       |    0.651 | -3.48%       | +3.18%          |        16.023 |        870.446 |
| E1 at the close            | check (2017+) | +1.37%          | +3.14%       |    0.447 | -4.91%       | +3.16%          |        15.838 |        660.383 |
| E1 next open (sensitivity) | full          | +0.38%          | +3.73%       |    0.121 | -24.74%      | +3.16%          |        15.935 |       1421.52  |
| E1 next open (sensitivity) | dev (<2017)   | +0.79%          | +4.00%       |    0.216 | -11.71%      | +3.18%          |        16.023 |        784.385 |
| E1 next open (sensitivity) | check (2017+) | -0.06%          | +3.41%       |   -0.001 | -16.31%      | +3.14%          |        15.838 |        584.528 |
| E2 at the close            | full          | +1.70%          | +7.92%       |    0.253 | -17.54%      | +19.14%         |        24.166 |       2161.91  |
| E2 at the close            | dev (<2017)   | -0.16%          | +8.21%       |    0.022 | -17.54%      | +19.08%         |        24.126 |       1069.64  |
| E2 at the close            | check (2017+) | +3.80%          | +7.58%       |    0.53  | -9.64%       | +19.22%         |        24.211 |       1111.07  |
| E2 next open (sensitivity) | full          | +1.24%          | +8.02%       |    0.194 | -23.69%      | +19.13%         |        24.166 |       1933.68  |
| E2 next open (sensitivity) | dev (<2017)   | -1.62%          | +8.20%       |   -0.158 | -23.26%      | +19.06%         |        24.126 |        969.56  |
| E2 next open (sensitivity) | check (2017+) | +4.51%          | +7.82%       |    0.603 | -10.87%      | +19.22%         |        24.211 |       1153.59  |
| E3 overnight only          | full          | -27.26%         | +11.58%      |   -2.688 | -99.87%      | +50.00%         |       504     |       5874.35  |
| E3 overnight only          | dev (<2017)   | -29.33%         | +11.45%      |   -2.974 | -97.79%      | +50.00%         |       504     |       5725.7   |
| E3 overnight only          | check (2017+) | -24.89%         | +11.73%      |   -2.38  | -94.19%      | +50.00%         |       504     |       6732.52  |

### At 2x costs (full sample)

| strategy                   | annual return   | volatility   |   Sharpe | worst drop   | days invested   |   trades / yr |   costs paid $ |
|:---------------------------|:----------------|:-------------|---------:|:-------------|:----------------|--------------:|---------------:|
| Buy & hold                 | +10.68%         | +19.22%      |    0.624 | -55.20%      | +100.00%        |         0.048 |           8    |
| E1 at the close            | +0.68%          | +3.58%       |    0.207 | -14.40%      | +3.17%          |        15.935 |        3033.82 |
| E1 next open (sensitivity) | -0.89%          | +3.76%       |   -0.219 | -36.47%      | +3.16%          |        15.935 |        2503.84 |
| E2 at the close            | -0.25%          | +7.95%       |    0.009 | -26.31%      | +19.14%         |        24.166 |        3525.48 |
| E2 next open (sensitivity) | -0.70%          | +8.06%       |   -0.047 | -39.93%      | +19.13%         |        24.166 |        3159.45 |
| E3 overnight only          | -51.42%         | +11.56%      |   -6.177 | -100.00%     | +50.00%         |       504     |        5484.79 |

### Robustness: IWM and EFA (1x costs)

| asset   | strategy                   | period        | annual return   |   Sharpe |
|:--------|:---------------------------|:--------------|:----------------|---------:|
| IWM     | Buy & hold                 | full          | +8.27%          |    0.449 |
| IWM     | Buy & hold                 | check (2017+) | +8.68%          |    0.476 |
| IWM     | E1 at the close            | full          | +2.34%          |    0.492 |
| IWM     | E1 at the close            | check (2017+) | +1.60%          |    0.387 |
| IWM     | E1 next open (sensitivity) | full          | +0.84%          |    0.188 |
| IWM     | E1 next open (sensitivity) | check (2017+) | +0.10%          |    0.045 |
| IWM     | E2 at the close            | full          | -0.34%          |    0.02  |
| IWM     | E2 at the close            | check (2017+) | +0.88%          |    0.139 |
| IWM     | E2 next open (sensitivity) | full          | -0.55%          |    0.001 |
| IWM     | E2 next open (sensitivity) | check (2017+) | +2.24%          |    0.27  |
| IWM     | E3 overnight only          | full          | -24.99%         |   -2.018 |
| IWM     | E3 overnight only          | check (2017+) | -20.88%         |   -1.543 |
| EFA     | Buy & hold                 | full          | +5.42%          |    0.355 |
| EFA     | Buy & hold                 | check (2017+) | +8.98%          |    0.588 |
| EFA     | E1 at the close            | full          | +2.94%          |    0.765 |
| EFA     | E1 at the close            | check (2017+) | +2.53%          |    0.873 |
| EFA     | E1 next open (sensitivity) | full          | +0.73%          |    0.184 |
| EFA     | E1 next open (sensitivity) | check (2017+) | -0.06%          |   -0.001 |
| EFA     | E2 at the close            | full          | +0.62%          |    0.114 |
| EFA     | E2 at the close            | check (2017+) | +1.81%          |    0.285 |
| EFA     | E2 next open (sensitivity) | full          | -0.43%          |   -0.003 |
| EFA     | E2 next open (sensitivity) | check (2017+) | +2.94%          |    0.419 |
| EFA     | E3 overnight only          | full          | -33.49%         |   -2.486 |
| EFA     | E3 overnight only          | check (2017+) | -30.30%         |   -2.519 |

## 3. Decision rules (SPY)

| effect   | 1 real (t>=2.4)   | 2 still alive   | 3 worth trading   | verdict         |
|:---------|:------------------|:----------------|:------------------|:----------------|
| E1       | False             | False           | False             | not a candidate |
| E2       | False             | True            | False             | not a candidate |
| E3       | False             | True            | False             | not a candidate |
