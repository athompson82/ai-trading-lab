# ETF ranking backtest: verdict and recommendation (2026-12-08)

The rules were fixed in `research/PLAN.md` (commit `286533c`) before any code
was written. The numbers come from `REPORT.md` in this folder.

## Sample

- First eligible formation date: **2007-02-06**.
- Eligible windows: **249** non-overlapping 20-trading-day windows. 125 fall in
  the development period (before 2017) and 124 in the check period (2017 on).
- Windows excluded by the data checks: **0**.
- The last formation date is 2026-10-23.

## Decision rules

| Rule | S0 12–1 momentum | S1 volatility-adjusted |
|---|---|---|
| 1. Mean IC > 0 with p < 0.05 overall, and > 0 in both periods | **Pass**: IC +0.039, p 0.034; dev +0.039, check +0.040 | **Fail**: p 0.107 |
| 2a. IC > 0 with each ETF removed | **Pass**: lowest +0.023 (without DBC) | Pass: lowest +0.010 |
| 2b. Top-3 beats equal weight with the best year (2008) removed | **Pass**, but only just: +0.07% per window | Fail: −0.07% |
| 3. Top-3 net Sharpe ≥ equal weight, overall and in both periods | **Pass**: 0.65 vs 0.54; dev 0.52 vs 0.39; check 0.79 vs 0.75 | Pass: 0.56 vs 0.54; dev 0.47 vs 0.39; check 0.64 vs 0.75 → **Fail** |

S0 meets every rule exactly as written. S1 does not meet them, so it is dropped.

## How strong the S0 evidence is: weak

- **The t-stat is 1.31, which is not significant on its own.** The permutation
  p (0.034) looks stronger because real ICs swing far more from window to
  window than random rankings do. Momentum works in some regimes and fails in
  others, so the t-stat is the more cautious reading.
- **Two signals were tested.** Corrected for that (0.05 ÷ 2 = 0.025), p = 0.034
  would not pass.
- **Most windows are close to a coin flip.** The IC is above zero in 51% of
  windows, and above zero for the year in 12 of 20 years.
- **The gain is concentrated in a few years.** 2013, 2014, 2017, 2024 and 2025
  carry most of it. 2016, 2018 and 2020 were clearly negative.
- **The check-period edge is small.** The Sharpe ratio is 0.79 vs 0.75 for
  equal weight, while the worst drop is deeper (−25.8% vs −22.1%) and costs
  are 20 times higher (US$586 vs US$26).
- **No single ETF drives it.** The gain survives removing any one fund. Gold
  (GLD) supplies the largest share of the excess (+0.09% per window).
- **2026 so far:** top-3 +0.7%, equal weight +6.9%. The 6 Nov → 7 Dec window
  had an IC of −0.35.
- **Hindsight (PLAN §2):** today's universe and years we have already looked
  at. Both favour every strategy here. They do not favour one ranking signal
  over another.

## Compared with the current Trend Follower (reported, not a pass/fail rule)

Over the full sample, top-3 returned more (8.7% vs 4.9% a year) with almost
twice the volatility. Its Sharpe ratio is about the same (0.65 vs 0.64), and
its worst drop is much deeper (−25.8% vs −16.4%). In short, ranking added
return mostly by taking more risk, not by being smarter about risk.

## Recommendation

**A separate paper watchlist is reasonable, but only as a low-stakes
observation track, not as a candidate strategy.**

- S0 passed the rules set in advance, so by our own standard it has earned a
  forward look.
- The evidence is borderline, so expectations should be modest:
  - roughly half the months will "miss";
  - a 90-day forward period (about 4 windows) cannot confirm or reject it on
    its own;
  - its value is checking that the signal behaves out of sample as it did
    historically.
- If started, it should be:
  - S0 only, top-3 of the same 9 ETFs;
  - formed at a close every 20 trading days and filled at the next open;
  - charged 0.08% per side, on paper;
  - kept fully separate from the scored trial and the Signal Lab.
- The workflow and scheduling are left for the owner's decision.
