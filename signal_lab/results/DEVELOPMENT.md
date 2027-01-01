# Signal Lab phase 1: development results

Implements `signal_lab/PREREGISTRATION.md` (with amendments A1, A2). Simulated money only.

- Formation months used: 178; feature rows: 6,170; universe: 465 companies with purchases.

## Costs 0.08% per side

| period           | system           | annual return   | volatility   |   Sharpe | worst drop   |   turnover / yr |   costs paid $ | vs SPY   |   avg picks / month | random p50   | random p95   |   pct of random beaten | chain check (annual)   |
|:-----------------|:-----------------|:----------------|:-------------|---------:|:-------------|----------------:|---------------:|:---------|--------------------:|:-------------|:-------------|-----------------------:|:-----------------------|
| development      | SPY buy & hold   | +14.94%         | +17.90%      |     0.86 | -33.70%      |            0    |           0    | +0.00%   |                     |              |              |                        |                        |
| development      | S simple rule    | +19.66%         | +21.65%      |     0.94 | -46.03%      |            7.86 |        3018.94 | +4.72%   |                6.19 | +21.65%      | +24.67%      |                   13.9 | +19.66%                |
| development      | M learning model | +23.03%         | +20.93%      |     1.09 | -39.52%      |            7.84 |        3907.16 | +8.09%   |               18.39 | +21.77%      | +22.87%      |                   96.3 | +23.03%                |
| dev sub-period 1 | SPY buy & hold   | +20.24%         | +18.56%      |     1.08 | -21.80%      |            0    |           0    | +0.00%   |                     |              |              |                        |                        |
| dev sub-period 1 | S simple rule    | +34.89%         | +23.39%      |     1.4  | -17.65%      |            7.78 |         419.46 | +14.64%  |                6.61 | +34.47%      | +39.62%      |                   54.6 | +34.89%                |
| dev sub-period 1 | M learning model | +34.22%         | +21.91%      |     1.45 | -21.85%      |            7.74 |         405.58 | +13.97%  |               19.07 | +34.69%      | +36.70%      |                   34.9 | +34.22%                |
| dev sub-period 2 | SPY buy & hold   | +10.17%         | +13.29%      |     0.81 | -19.34%      |            0    |           0    | +0.00%   |                     |              |              |                        |                        |
| dev sub-period 2 | S simple rule    | +9.11%          | +13.58%      |     0.71 | -18.76%      |            7.71 |         200.37 | -1.06%   |                5.46 | +14.11%      | +19.08%      |                    5.5 | +9.11%                 |
| dev sub-period 2 | M learning model | +14.32%         | +13.01%      |     1.1  | -14.85%      |            7.74 |         235.89 | +4.15%   |               17.95 | +14.16%      | +15.37%      |                   58.5 | +14.32%                |
| dev sub-period 3 | SPY buy & hold   | +13.52%         | +21.03%      |     0.71 | -33.70%      |            0    |           0    | +0.00%   |                     |              |              |                        |                        |
| dev sub-period 3 | S simple rule    | +13.40%         | +24.78%      |     0.63 | -45.65%      |            7.68 |         227.35 | -0.12%   |                6.48 | +15.35%      | +21.28%      |                   27.6 | +13.40%                |
| dev sub-period 3 | M learning model | +18.57%         | +24.85%      |     0.81 | -39.88%      |            7.71 |         268.35 | +5.05%   |               18.17 | +15.58%      | +17.17%      |                   99.7 | +18.57%                |

## Costs 0.16% per side (2x)

| period      | system           | annual return   | volatility   |   Sharpe | worst drop   |   turnover / yr |   costs paid $ | vs SPY   |   avg picks / month | random p50   | random p95   |   pct of random beaten | chain check (annual)   |
|:------------|:-----------------|:----------------|:-------------|---------:|:-------------|----------------:|---------------:|:---------|--------------------:|:-------------|:-------------|-----------------------:|:-----------------------|
| development | SPY buy & hold   | +14.93%         | +17.90%      |     0.86 | -33.70%      |            0    |           0    | +0.00%   |                     |              |              |                        |                        |
| development | S simple rule    | +18.91%         | +21.65%      |     0.91 | -46.08%      |            7.86 |        5675.97 | +3.98%   |                6.19 | +20.89%      | +23.88%      |                   13.9 | +18.91%                |
| development | M learning model | +22.25%         | +20.93%      |     1.06 | -39.56%      |            7.85 |        7318.42 | +7.32%   |               18.39 | +21.00%      | +22.10%      |                   96.3 | +22.25%                |
