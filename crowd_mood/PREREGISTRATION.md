# Crowd Mood watcher: pre-registration (phase 1)

Written and committed **before any crowd-mood data was downloaded or looked at** (owner approval: 30 Dec 2026, D-049).
Report-only research. Nothing here trades, and nothing changes the main 90-day trial, its ledger, plan or schedule.

## Question
Does public crowd mood (fear/greed, attention spikes, forum hype) tell us anything useful about what prices do next,
after costs, that we could later use as a warning light for our systems?

## Data sources (all public, free, no personal data)
| Source | What | History | Used for |
|---|---|---|---|
| alternative.me Crypto Fear & Greed Index | one daily score 0 (panic) to 100 (euphoria) | Feb 2018 on | Test A, daily snapshot |
| Wikimedia pageviews API | daily English Wikipedia views per article (user agent only) | Jul 2015 on | Test B, daily snapshot |
| ApeWisdom | mention counts across r/wallstreetbets, r/stocks, r/options, r/CryptoCurrency and similar | none kept by us before today | Forward test C |
| Polymarket (public market data) | live odds on macro events (Fed, inflation, recession, crypto) | none | Context only, not tested |
| Prices | Coinbase daily candles (crypto); Tiingo adjusted daily prices (stocks, SPY) | as needed | all tests |

Stock prices from Tiingo are kept in the GitHub Actions cache, never in git (licence). Tiingo use is capped at 150 new
symbols a month for this project so Signal Lab and the main trial keep their share of the 500-symbol free tier.

If a source changes its format or disappears, it is replaced by the closest equivalent and the change is logged
below before any result that uses it is read.

## Development and holdout periods
Each historical test has a development period (run now) and a later holdout period that is run **once, only with the
owner's go-ahead**, after the development verdict is written down. Rules below cannot change after the development run.

## Test A: Crypto Fear & Greed (Bitcoin, Ether)
- Signal: index value published for UTC day *d* (alternative.me timestamps it at 00:00 UTC). To avoid any look-ahead,
  it is first usable at the Coinbase close of day *d* (23:59 UTC).
- Development: 2018-02-01 to 2022-12-31. Holdout: 2023-01-01 to 2026-11-30.
- **A1 (contrarian claim).** Mean 20-day forward Bitcoin return (close *d* to close *d*+20) after Extreme Fear
  (index ≤ 25) minus after Extreme Greed (index ≥ 75).
  Null distribution: rotate the index series against prices by every shift of 30 to N−30 days (keeps both series'
  own patterns, breaks their alignment). p = share of rotations with a difference ≥ the real one.
  **Supported if** the difference is positive and p < 0.05. Ether and the 5-day horizon are reported, not decisive.
- **A2 (practical claim: a "greed brake" for our crypto Trend Follower).** Same rules, same costs (0.75% per side) and
  same engine as the main trial's crypto Trend Follower, except its target is set to 0% (cash) on any day the index
  is ≥ 80. **Useful if** (1) Sharpe ratio after costs is higher than the plain Trend Follower's, (2) its worst
  drawdown is no deeper, and (3) the Sharpe gain beats 95% of the same brake applied with the index rotated by
  every 7th shift from 30 to N−30 days (p < 0.05).

## Test B: Wikipedia attention spikes
- Universe, fixed now: the 28 Dow Jones Industrial Average members of 1 Jan 2016 that still trade under the same
  ticker (DuPont and United Technologies excluded), plus Bitcoin and Ether. Article titles are listed in
  `crowd_mood/universe.py`. A stock is dropped if its article has fewer than 3 years of views in development; title
  fixes are allowed only from view counts, before any return is computed, and are logged below.
- Spike: views on UTC day *t* ≥ 3 × the median of the previous 28 days. After a spike, the same name's further
  spikes are ignored for 20 trading days.
- Entry: close of the first trading day after *t* (the day's views are complete only at 00:00 UTC on *t*+1).
- Outcome: 20-trading-day return minus SPY's over the same days (excess return). 5-day reported, not decisive.
- Development: spikes from 2015-08-01 to 2021-12-31. Holdout: 2022-01-01 to 2026-11-30.
- **B1 (reversal claim).** Mean 20-day excess return after stock spikes is negative.
  Placebo: for each event, a random date for the same stock (same period, 2,000 draws, fixed seed).
  **Supported if** the real mean is below the placebo mean in at least 95% of draws (p < 0.05).
  Bitcoin and Ether spikes are reported as a description only (too few events).

## Forward test C: forum hype (starts with the first nightly snapshot)
- Each night about 03:30 UTC: ApeWisdom top 10 stocks by 24-hour mentions (all stock forums), top 10 on
  r/wallstreetbets, top 10 crypto; mention counts and change versus the day before.
- Cohort of snapshot day *s*: the top 10 stocks (all stock forums). Entry: open of the first US trading day after
  the snapshot. Outcome: 1, 5 and 20-trading-day return minus SPY's over the same days, equal-weighted.
- Read-outs at 40 cohorts (about 8 weeks) and at 90 cohorts. **Hype predicts a drop if** the mean 20-day excess
  return is negative with p < 0.05 (t-test on the cohort series with Newey-West errors, 20 lags).
  **Hype predicts a rise** under the same rule with a positive mean. Otherwise: no usable signal.
- Crypto top 10 are recorded and described, not tested (most are not on Coinbase).

## What a "yes" would lead to
Nothing automatic. A supported claim becomes a candidate "version 2" idea for the day-60 review (11-12 Feb 2027),
to run beside the originals; trading changes always need the owner.

## Change log (after this commit)
- **30 Dec 2026, before any outcome existed** (one snapshot taken, no prices loaded): the forum list mixes in
  index funds (SPY, QQQ, VOO) and lists both Alphabet share classes. Test C's cohort is therefore defined as the top
  10 *single companies*: broad index funds are skipped (SPY, QQQ, VOO, IVV, VTI, DIA, IWM, SPX, NDX, SPXL, TQQQ, SQQQ,
  UVXY, VIX) and GOOG is merged into GOOGL; further names fill the list to 10. Prediction-market odds below 2% or above
  98% are left out of the context list (they carry little information).
