# Signal Lab phase 1: pre-registration (insider buying + learning-model challenger)

**Status: written and committed 2026-12-15, before any SEC data was downloaded
and before any code existed.**

- **Implements:** `docs/SIGNAL_LAB_PLAN.md`, phases 1 and 1b (D-034, D-042).
- **Unchanged:** the main trial (`lab/`, `ledger/`, workflows, schedule,
  scoring). Its scored window began on 14 Dec 2026.
- **Branch:** `signal-lab/phase1`.

Any change to this document after it is committed is a new trial. It is
logged in `signal_lab/trials.json` and in git history, with the reason.

## 1. Question

Do open-market purchases by company insiders predict which large US stocks
beat the market over the next 3 months, after realistic costs? And does a
learning model pick better than a simple rule?

## 2. Data

- **Insider trades:** the SEC "Insider Transactions Data Sets", quarterly
  files from 2006 Q1 to the latest available, downloaded from
  `www.sec.gov/files/structureddata/data/insider-transactions-data-sets/`.
  - **Used:** Form 4 filings, non-derivative transactions only, transaction
    code **P** (open-market or private purchase).
  - **Purchaser must be** an officer or director, using the reporting-owner
    relationship fields.
  - **Excluded:** 10%-owner-only purchases and amended filings (4/A).
  - **Timing:** the signal date is the **filing date**, the day the trade
    became public, never the trade date.
- **Universe:** the current S&P 500 members, read from State Street's
  published SPY holdings on the download date. Members are matched to SEC
  company IDs (CIK) through `www.sec.gov/files/company_tickers.json`.
  - About 500 stocks fits Tiingo's free limit of 500 symbols a month.
  - Survivorship bias is disclosed in §9.
- **Prices:** Tiingo adjusted daily opens and closes for each member, plus
  SPY (the benchmark) and BIL (cash).
- **Recorded:** the file list, SHA-256 hashes and download dates, saved in
  `signal_lab/data/MANIFEST.csv`.
- **SEC access:** at most 10 requests a second, with a User-Agent that
  includes a contact email the owner chooses. The SEC requires this. No
  email is used without the owner's say-so.

## 3. Periods

- **Warm-up (training only, no picks):** filings from 2006-01-01 to
  2008-12-31.
- **Development:** portfolios formed from 2009-01 to 2023-10. This is the
  period for building and checking the code.
  - Divided into **three equal sub-periods** by formation month.
- **Holdout:** portfolios formed from 2023-11 (the same holdout start as the
  main trial) to the last month whose 3-month outcome is complete.
  - **Run once,** after the development verdict is written and committed.
  - A guard file (`signal_lab/HOLDOUT_RUN`) is created on that run. The code
    refuses to run the holdout again.

## 4. Portfolio mechanics (shared by all systems)

- **Formation date:** the last trading day of each month. Only filings
  dated on or before that day are used.
- **Execution:** at the **next trading day's open**.
- **Overlapping cohorts:** each month's picks form a cohort using 1/3 of the
  portfolio, held for **3 months** (63 trading days) and sold at the open
  that ends the holding period.
  - Within a cohort, each pick gets an equal share.
  - A cohort with no picks sits in cash (BIL).
- **Capital:** US$5,000. Long only, no leverage, no shorting. Simulated money
  only.
- **Costs:** 0.08% per side on every trade (the main trial's ETF cost model),
  with a US$1 minimum per trade.
  - A **2× cost** version is also reported: 0.16% per side.
- **Delistings:** if a stock stops trading while held, it is sold at its
  last available close.

## 5. The three systems

- **S, simple rule:**
  - **Eligible:** at least **2 different** officers or directors made
    qualifying purchases in the 30 calendar days up to the formation date.
  - **Picks:** at most **20** stocks. Ranked by the number of distinct
    buyers, then by total dollars bought, then by ticker alphabetically.
- **M, learning model (phase 1b):**
  - **Eligible:** at least **1** qualifying purchase in the last 30 days.
  - **Picks:** the **top 20** by the model's predicted 3-month return
    relative to SPY (§6).
- **R, random picks:**
  - **Pool:** stocks with at least 1 qualifying purchase in the last
    30 days, the same pool as M.
  - **Picks:** chosen at random from the pool, as many each month as S picks
    and, separately, as many as M picks.
  - **1,000 draws,** seed 20261215.

**Benchmarks:** buy-and-hold SPY, and an equal-weight portfolio of the whole
universe rebalanced monthly. Both are reported for context.

## 6. Learning model (fixed now)

### Features
All are known at the formation date. There is one row per stock per month
in M's eligible pool.

1. **Who bought:** 4 flags for a purchase in the last 30 days by the CEO,
   the CFO, another officer, or a director. These come from the
   officer-title and director fields.
2. **Number of distinct insider buyers** in the last 30 days.
3. **Total dollars bought,** log-transformed.
4. **Size relative to holdings:** shares bought ÷ shares held after the
   trade. The maximum across the month's purchases is used, capped at 10.
5. **Days since the last insider sale** (code S) at that company, capped at
   365.
6. **1-month price momentum.**
7. **12-month price momentum,** skipping the latest month.
8. **Company size proxy:** the log of average daily dollar volume over 60
   days.
   - *Change from SIGNAL_LAB_PLAN.md:* the plan said "market value from
     filings". Form 4 data has no share counts, so dollar volume is used
     instead. The change is fixed now, before any results.

### Label
The stock's return from the next open after formation to the open 63
trading days later, **minus SPY's return** over the same interval.

### Model
scikit-learn `HistGradientBoostingRegressor`, with these settings:

| Setting | Value |
|---|---|
| max_iter | 200 |
| learning_rate | 0.05 |
| max_leaf_nodes | 15 |
| min_samples_leaf | 50 |
| l2_regularization | 1.0 |
| random_state | 20261215 |

### Walk-forward retraining
1. Each formation month, retrain from scratch on every row whose label
   window ended **before** the formation date.
2. Picks start in 2009-01, after the warm-up.
3. **Logged each month:** training-set size, the model file's SHA-256 and
   the picks.

### Fixed rules
The model may never change its own features, settings, label or schedule.

## 7. Measures

- **Primary metric (named now):** net annualised **return relative to SPY**
  (portfolio return minus SPY return, both after costs for the portfolio).
- **Also reported:** net annual return, volatility, Sharpe ratio, worst
  drop, turnover and costs paid.
  - For each of: development, each development sub-period, and holdout.
- **Against random picks:** the percentile of each system's net return among
  the 1,000 random portfolios.
- **Also:** results by calendar year; the share of excess return from the
  best year; and the number of picks per month.

## 8. Decision rules (fixed now)

### Phase 1: the simple rule S "survives" only if all hold
1. **Beats random in the holdout:** S's net return is above the 95th
   percentile of random picks with the same number of picks.
2. **Beats the market in the holdout:** S's net return relative to SPY
   is > 0.
3. **Not one period:** S beats the median random portfolio in at least 2 of
   the 3 development sub-periods.
4. **Survives costs:** criterion 1 still holds at 2× costs.

### Phase 1b: the model M replaces S only if all hold (from D-042)
1. **Better than S:** a higher net Sharpe than S in development **and** in
   the holdout.
2. **Better than random:** net return above the 95th percentile of random
   picks in the holdout.
3. **Not one period:** better than S in at least 2 of the 3 development
   sub-periods.
4. **Survives costs:** still better than S at 2× costs in the holdout.

### Outcomes
- If S survives and M does not: a pre-registered paper portfolio uses S.
- If M passes: the paper portfolio uses M.
- If neither passes: report it, and stop or move to phase 2.
- **Any paper portfolio needs its own short addendum and the owner's
  approval before it starts.**

## 9. Hindsight and biases, disclosed up front

1. **Survivorship:** the universe is **today's** S&P 500.
   - Companies that shrank, failed or were acquired before 2026 are
     missing, and today's members were often yesterday's winners.
   - This flatters every system, including random picks. That is one reason
     every system is judged **against random picks from the same pool**.
2. **The insider-buying effect was published before our data starts**
   (Seyhun 1986; Lakonishok & Lee 2001; Cohen, Malloy & Pomorski 2012). We
   are testing whether it survives in large caps after publication and
   costs.
3. **Holdout years already seen:**
   - Nov 2023 to Nov 2026 was the main trial's ETF holdout.
   - No insider or individual-stock results for any period were looked at
     before this document.
4. **Feature list:** chosen from published research and the owner-approved
   plan, not from looking at this data.

## 10. Trial registry

Every development run of S or M with different settings is logged in
`signal_lab/trials.json`, with the date, the change and the reason. This
includes bug fixes that change results.

Only the version frozen at the end of development is run on the holdout.
If any settings were changed, the holdout report gives the number of trials
tried.

## 11. Outputs

- **Code:** `signal_lab/` (`data.py`, `features.py`, `backtest.py`,
  `model.py`), with tests.
- **Results:**
  - `signal_lab/results/DEVELOPMENT.md` and its CSV tables;
  - later, a separate `signal_lab/results/HOLDOUT.md`;
  - `signal_lab/results/RECOMMENDATION.md`.

## 12. Sign-off
Approved in outline by the owner: plan on 2026-11-23, learning model on
2026-12-11, and network access on 2026-12-15. This document fixes the
details before any data is seen.

## Amendment A1 (2026-12-15, before any SEC or price data was downloaded)

**Why:** Tiingo's free plan allows 500 distinct symbols a month, and the
main trial uses the same account (about 14 symbols a day). Fetching all 503
SPY holdings, plus SPY and BIL, could block the main trial's daily data.
The main trial takes priority.

**Changes.** No rules about signals, model, costs or decisions change.

1. **One share class per company.** Where a company has two classes in the
   index (e.g. GOOGL/GOOG), keep the one with the larger SPY weight.
2. **Prices are fetched only for companies with at least one qualifying
   purchase** (§2) in the SEC data from 2006 on. Other companies can never
   be picked by S, M or R, so leaving them out changes no system's result.
   - The *equal-weight universe* context benchmark (§5) therefore covers
     only those companies, and is labelled that way.
3. **Monthly cap:** the Signal Lab fetches at most **450** distinct Tiingo
   symbols in any calendar month. Anything left over waits for the next
   month. The count is logged in `signal_lab/data/MANIFEST.csv`.
   - This may delay the development results to early January. It does not
     change them.

**Universe snapshot:** SPY holdings as of 14-Dec-2026, 503 tickers,
`signal_lab/data/spy_holdings.xlsx`, SHA-256 c196dafa7d96b7ac.

## Amendment A2 (2026-12-16, before any backtest code ran or any result was seen)

**Cost model correction.** §4 said "0.08% per side (the main trial's ETF cost
model), with a US$1 minimum per trade". The main trial's model (`ETF_COSTS`
in `lab/config.py`) has no minimum fee. Its US$25 figure is a minimum trade
*size*: smaller trades are skipped. A US$1 minimum fee would contradict the
stated intent ("the main trial's ETF cost model"). On positions of about
US$83 (US$5,000 ÷ 3 cohorts ÷ 20 stocks), it would cost over 1% per trade.

**Corrected:** 0.08% per side on every trade, trades under US$25 skipped,
exactly `ETF_COSTS`. The 2× cost version is 0.16% per side. Fractional
shares are assumed, as most commission-free brokers offer.

**Holding-period detail.** A cohort is sold at the open 63 trading days
after it was bought, or at the open when the next cohort in the same third
of the portfolio is bought, whichever comes first. Calendar months vary
from 61 to 65 trading days, so a cohort can end up to 2 days early. That
keeps the three thirds from overlapping. Days between cohorts earn the cash
(BIL) return.

**Data coverage.** The latest SEC quarterly file published is 2026 Q1, so
filings run to 2026-03-31. The last formation month is therefore March
2026, and its outcome completes about July 2026.
