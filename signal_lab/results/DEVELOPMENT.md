# Signal Lab phase 1: development results

## Verdict on the development period (written 2027-01-01, before any holdout run)

Checked against PREREGISTRATION.md §8. Only the development-period parts can be judged now. Every other
criterion needs the holdout, which runs once and only with the owner's go-ahead.

**S, simple rule (2+ insiders buying): FAILS. It cannot survive, whatever the holdout shows.**
- Criterion 3 (beat the median random portfolio in at least 2 of 3 development sub-periods): met in
  1 of 3 (54.6th, 5.5th and 27.6th percentile). Over the whole development period S beat only
  13.9% of random portfolios drawn from the same pool of insider-bought stocks.
- Its +4.7%/yr lead over SPY is not skill: random picks from the same pool did better
  (median +21.65%/yr vs S's +19.66%/yr). See the survivorship note below.

**M, learning model: PASSES every development-period check, so it goes to the holdout.**
- Criterion 1, development part: net Sharpe 1.09 vs S's 0.94. ✓
- Criterion 3: higher Sharpe than S in all 3 sub-periods (1.45 vs 1.40, 1.10 vs 0.71, 0.81 vs 0.63). ✓
- Relevant but not yet a criterion: it beat 96.3% of same-size random portfolios over development, and
  still 96.3% at 2× costs. Criteria 2 and 4 are judged on the holdout.

**Cautions (no rule changes):**
1. *Survivorship is large.* The universe is today's S&P 500, so even random picks made +21.8%/yr vs SPY's
   +14.9%. The honest edge is M versus random picks from the same pool: about **+1.3%/yr** (23.03% vs a
   median of 21.77%), just above the 95th-percentile line (22.87%).
2. *Uneven.* Against random picks M ranked at the 34.9th, 58.5th and 99.7th percentile in the three
   sub-periods, so most of its edge comes from the last one (about 2019-2023).
3. *Deeper falls:* worst drop -39.5% vs SPY's -33.7%.
4. *Practical:* about 18 picks a month, so around 54 small positions held at once. On US$5,000 that means
   trades near the US$25 minimum; a real account would need fractional shares.

**Next step:** the holdout (portfolios formed Nov 2023 to Mar 2026), run once, only with the owner's
go-ahead. No settings were changed during development (`trials.json` is empty).

---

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
