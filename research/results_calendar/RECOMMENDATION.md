# Calendar effects: verdict and recommendation (2026-12-11)

The rules were fixed in `research/CALENDAR_PLAN.md` (commit `19dc662`) before
any code was written. The numbers come from `REPORT.md` in this folder.

**Verdict: none of the three effects is a candidate.** No proposal follows,
and nothing in the trial changes.

| Effect | What happened (SPY) |
|---|---|
| **E1, Fed announcement days** | Strong before 2017: +0.42% a day above normal days, t = 2.9. Gone since: −0.01% from 2017 and +0.02% after publication in 2015. The full-sample t of 2.2 misses the 2.4 bar. This matches the published finding that the effect faded once it became widely known. |
| **E2, turn of month** | Nothing there in any period (t = 0.3 full, −0.05 before 2017, 0.5 from 2017). |
| **E3, overnight vs daytime** | Direction as expected: overnight beat daytime by +0.02% a day (t = 1.3) on SPY, and more on small companies (IWM, t = 3.1 from 2017). But capturing it means buying every close and selling every open, about 500 trades a year. At 0.08% per trade that loses about 27% a year. |

## Trading results (SPY, net of costs, full sample)

- Buy & hold: Sharpe 0.62, +10.7% a year.
- Fed-day timing: Sharpe 0.56, +2.0% a year, invested 3% of days. Since 2017: 0.45 vs buy & hold 0.83.
- Turn-of-month timing: Sharpe 0.25.
- All are worse at 2× costs. Using the trial's next-open fills instead of
  market-on-close orders makes E1 and E2 worse still.

## Robustness
- **International stocks (EFA):** they showed a stronger Fed-day effect
  (t = 3.4 over the full sample), but it is weaker since 2017 (t = 1.3) and
  still below the 2.4 bar.
- **IWM:** the same pattern as SPY.

## What we learned
- Published calendar effects in US stocks have mostly been arbitraged away,
  or are too expensive to capture at retail costs.
- Our main trial's once-a-day, fill-at-the-next-open design is not missing a
  calendar edge.
- The overnight pattern is real but can't be traded profitably at our costs.

**No further action.** The Fed-day effect on international funds could be
rechecked in a year (report-only), but it is not worth a shadow portfolio.
