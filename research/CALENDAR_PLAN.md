# Research test plan: calendar effects

**Status: written and committed 2026-12-11, before any test code existed.**

- **Approval:** the owner approved the idea on 2026-12-11.
- **Scope:** historical test only, on branch `research/calendar-effects`.
- **Unchanged:** the running trial (`lab/`, `ledger/`, workflows, schedule),
  the 14 Dec scoring start and the 15 Dec Signal Lab start.

## 1. Question

Do three well-known calendar effects still exist in US stocks, and could any
of them make money after our costs?

- **E1, pre-Fed-meeting drift:** stocks rise on the days the Fed announces a
  scheduled decision.
- **E2, turn of the month:** returns cluster around month-ends.
- **E3, overnight vs daytime:** most stock gains come between the close and
  the next open.

## 2. Data

- **Prices:**
  - **SPY**, adjusted daily opens and closes from Tiingo
    (`data/raw/SPY.csv`), 2006-01-03 to the latest date. This is the primary
    test.
  - **IWM and EFA**, the same way. These are robustness checks only.
  - **Cash:** BIL from 2007-05-30. Before that, cash earns 0%.
  - The SHA-256 of every file is recorded.
- **Fed dates:**
  - **Source:** the Federal Reserve's own calendars on www.federalreserve.gov.
    The current calendar page covers recent years and the historical
    yearly pages cover earlier ones.
  - **Which dates:** only scheduled meetings. Unscheduled (emergency)
    actions are excluded, because nobody could plan around them.
  - **Which day:** for a 2-day meeting, the second day, when the statement
    is released.
  - **Recorded:** the fetched list is saved as `research/data/fomc_dates.csv`
    with its source URL, fetch date and hash.

## 3. Definitions (fixed now)

All returns are adjusted daily returns, measured close to close unless noted.

- **E1 (Fed days):** the return from the close before a scheduled
  announcement day to the close on that day.
  - With daily data this includes the hours after the 2 pm announcement. The
    original study measured the 24 hours *before* it, which daily prices
    cannot isolate. This is disclosed as a limitation.
- **E2 (turn of month):** the last trading day of each month plus the first
  three trading days of the next. These are days −1, +1, +2 and +3, the
  standard definition.
- **E3 (overnight vs daytime):**
  - overnight return = open[t] / close[t−1] − 1;
  - daytime return = close[t] / open[t] − 1.

## 4. Primary metric (one per effect, named now)

| Effect | Primary metric |
|---|---|
| E1 | mean daily return on Fed days minus mean return on all other days |
| E2 | mean daily return on turn-of-month days minus mean return on all other days |
| E3 | mean overnight return minus mean daytime return |

- **Significance:** a Welch t-statistic for E1 and E2, and a paired
  t-statistic for E3 (both returns come from the same day).
- **Three effects are tested**, so an effect counts as statistically real
  only at **|t| ≥ 2.4**. That corresponds to a 5% significance level after
  dividing by three.
- **Also reported:**
  - each metric in the **development** period (before 2017) and the
    **check** period (2017 onward);
  - each metric **by calendar year**;
  - for E1 only, **after publication** (from March 2015; Lucca & Moench,
    *Journal of Finance*, 2015).

## 5. Simulated trading (reported separately)

Each effect becomes a simple timing strategy on SPY: hold SPY only during the
effect's days, and hold cash (BIL) otherwise. Each is compared with buying
and holding SPY.

- **Costs:** the trial's ETF cost model, 0.08% per side on every switch
  between SPY and cash. The same applies to IWM and EFA.
- **Execution:** the dates are known in advance, so orders can be placed for
  the close (a "market-on-close" order) or the open.
  - E1 and E2 buy at the close before the window and sell at the close on its
    last day.
  - E3 buys at each close and sells at the next open.
  - **Sensitivity check:** E1 and E2 also run with fills at the next open
    after each close (the trial's convention).
- **Measures:**
  - annual return, volatility, Sharpe ratio, worst drop and share of days
    invested;
  - number of switches and costs paid;
  - for the development and check periods and in total;
  - each also at 2× costs.
- **Starting capital:** US$5,000 each.
- **Method:** these strategies are fully invested or fully in cash, so they
  are computed directly from daily returns, with costs deducted on each
  switch. The trial's engine is not used, because it only fills at the next
  open.

## 6. Hindsight, disclosed up front

1. **All three effects were published before or during our data:**
   - turn of the month (Ariel 1987; Lakonishok & Smidt 1988);
   - overnight returns (Cliff, Cooper & Gulen 2008);
   - pre-Fed drift (Lucca & Moench 2015, data to 2011).

   Our test therefore mostly measures whether they **survived** publication.
2. **SPY's history (2006 onward) was already used** to design the current
   Trend Follower. It was never used for calendar effects.
3. **The owner's question was prompted by Claude's 2026-12-11 summary.** No
   calendar-effect results on this data were computed before this plan.

## 7. Decision rules (fixed now)

An effect is a **candidate for a proposal** only if all three hold:

1. **Real:** the primary metric is > 0 with t ≥ 2.4 over the full sample.
2. **Still alive:** the primary metric is > 0 in the check period (2017
   onward). For E1, it is also > 0 after publication.
3. **Worth trading:** the timing strategy's net Sharpe is at least SPY's over
   the full sample **and** in the check period.

**What "candidate" means:**

- It does **not** change the trial. Any use goes through the improvement
  pipeline: it is proposed, the owner decides, and it starts in the next
  pre-registered round (the day-60 version-2 review at the earliest).
- Possible uses include a standalone shadow arm, or a timing tweak to the
  Trend Follower, such as not selling into a turn-of-month window.
- An effect that passes rules 1 and 2 but fails rule 3 is reported as "real
  but not worth trading at our costs".

## 8. Outputs

- `research/calendar_effects.py`
- `research/data/fomc_dates.csv`
- `research/results_calendar/REPORT.md`, with CSV tables in the same folder
- `research/results_calendar/RECOMMENDATION.md`

Only `research/` changes on this branch.
