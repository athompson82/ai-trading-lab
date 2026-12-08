# Research test plan: ETF ranking backtest (option B)

**Status: written and committed 2026-12-08, before any test code existed.** The
owner approved option B ("historical test only") on 2026-12-08. This is a
separate research track on branch `research/etf-ranking-backtest`. It changes
nothing in the running trial (`lab/`, `ledger/`, the workflows and the
schedule) or in the 15 December Signal Lab start.

## 1. Question

Does ranking our 9 ETFs by a simple, fixed signal at a close identify which
will beat the **equal-weighted average of all 9** over the next 20 trading
days?

## 2. Universe and data

- **Universe:** SPY, IWM, EFA, EEM, TLT, IEF, GLD, DBC, VNQ (`lab/config.py`,
  `ETF_SLEEVE`).
- **Prices:** daily dividend- and split-adjusted opens and closes from Tiingo
  (`data/raw/*.csv`, the files already in the repository). The SHA-256 of
  each file used is recorded in the results.
- **Cash:** idle cash in the trading simulation earns BIL's return, as in the
  current trial.
- **No other data** (no news, no fundamentals, no AI).

### Hindsight disclosed up front

1. **The universe was chosen in November 2026, knowing all nine funds
   survived and stayed liquid.** A 2007 investor could not be sure of that.
   This favours any strategy that holds these funds. It is mild for broad
   asset-class ETFs, but it is real. It affects the trading comparison
   (everything holds the same 9) less than absolute returns.
2. **Years already reviewed:**
   - 2007 to Nov 2023 was used repeatedly to design the current Trend
     Follower (5 recorded ETF trials, `docs/trials.json`).
   - Nov 2023 to Nov 2026 was the trial's one-time holdout (`reports/holdout.md`).
   - So all history here has been seen, though never for this ranking
     question.
   - In the 2026-12-08 assessment I computed one illustrative window
     (6 Nov → 7 Dec 2026): 12–1 momentum rank correlation −0.35. That window
     is included like any other.
3. **The signals are textbook definitions** fixed here, with no tuning. Only
   two signals are tested.

## 3. Signals (computed from closes up to and including the formation date t)

- **S0, 12–1 month momentum (baseline):** `close[t-21] / close[t-252] - 1`.
  The most recent month is skipped by convention.
- **S1, volatility-adjusted momentum (the one fixed challenger):** S0 divided
  by the annualised standard deviation of daily returns over the 252 trading
  days ending at t.
- **R, random rankings:** 1,000 random permutations per window, fixed seed
  20261208.

Ties are broken alphabetically.

## 4. Windows and eligibility

- **Non-overlapping 20-trading-day windows.**
  - Formation dates are `t_k = t_0 + 20k` on the trading calendar.
  - Each window's outcome is `close[t_k+20] / close[t_k] - 1`.
- **First eligible date `t_0`:** the first trading day on which all 9 ETFs
  have valid closes at `t`, `t-21` and `t-252`, and at least 250 valid daily
  returns over the 252 days ending at `t`.
- **Data checks, per window:**
  - every ETF has valid closes at `t_k` and `t_k+20`;
  - no ETF has a daily move above 60% inside the window (the same threshold
    as `lab/data.py`).

  Windows failing a check are excluded and counted.
- The last window must end on or before the last date in the data.
- The results report `t_0`, the date range, the number of eligible windows,
  and the number excluded with reasons.

## 5. Ranking skill (reported separately from trading)

- **Primary metric (named in advance):** the **mean Spearman rank
  correlation** between the signal and the next-20-day return across all
  eligible windows. This is the "mean IC".
- **Significance:** the share of the 1,000 random-ranking draws whose mean IC
  is at least as high as the signal's (a one-sided permutation p-value), plus
  a t-statistic.
- **Secondary measures:**
  - the top-3 minus bottom-3 average return per window;
  - the hit rate of the top 3 beating the equal-weighted average;
  - IC per calendar year;
  - IC in the development period (windows formed before 2017-01-01) and the
    check period (2017 onward);
  - IC with each ETF removed in turn (8-asset universe).

## 6. Simulated trading (reported separately)

- **Top-3 strategy:** at each formation close `t_k`, the three highest-ranked
  ETFs get 1/3 each. The order executes at the **next trading day's open**
  (`t_k+1`) and is held until the next execution.
- **Equal weight:** all 9 ETFs at 1/9 each, rebalanced at the same next-open
  times.
- **Current Trend Follower:** the trial's strategy exactly as configured
  (`lab/strategies.py`, `lab/config.py`: weekly, 10% band, volatility target,
  drawdown brake, BIL cash). It runs through the trial's own backtest engine.
- **Costs:** the existing ETF cost model everywhere, 0.08% per side
  (`ETF_COSTS`: fee, half-spread and slippage) with the US$25 minimum trade,
  through `lab/engine.py`.
  - Top-3 and equal weight rebalance exactly to target (no band). That is
    part of their definition.
- **Same dates for all three:** from the first execution date after `t_0` to
  the last date in the data, each starting at US$5,000.
- **Measures:**
  - annual return, volatility, Sharpe ratio, worst drop, turnover and costs
    paid;
  - each measure for the development period, the check period and each
    calendar year.
- **Consistency checks:**
  - the top-3 return minus equal weight, by year and with the best year
    removed;
  - which ETFs supplied the top-3 excess (window-level contribution);
  - leave-one-ETF-out (gross, window level).
- Two signals are tested, so any trading edge is noted as the better of two.

## 7. Decision rules (fixed now)

A separate paper watchlist is **worth starting** only if a signal passes all
of the following:

1. **Ranking skill:** mean IC > 0 with permutation p < 0.05 over the full
   sample, **and** mean IC > 0 in both the development and check periods.
2. **Not one ETF or one year:** the mean IC stays > 0 with each ETF removed in
   turn, and the top-3 excess over equal weight stays > 0 with the best
   calendar year removed.
3. **Trading:** the top-3 strategy's net Sharpe is at least equal weight's
   over the full sample and in both periods.
   - Its result next to the Trend Follower is reported.
   - The Trend Follower is not a pass/fail condition, because it answers a
     different question (when to be invested, not which ETF).

If S0 passes and S1 does not, the watchlist would use S0, and the reverse.
If neither passes, the recommendation is not to start the watchlist.

## 8. Outputs

- `research/etf_ranking.py`
- `research/results/REPORT.md`
- CSV tables in `research/results/`

Only `research/` changes on this branch.
