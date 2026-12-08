# Research test plan: pairs trading (draft)

**Status: DRAFT, written 2026-12-08. No code exists.** This plan is frozen
(committed with a "frozen" note) only when the owner approves it. Any change
before then is recorded in its git history. After the freeze, the code is
written and run once, exactly as specified.

- **Timing:** not before the scored trial (from 14 Dec) and the Signal Lab
  (from 15 Dec) have settled. That means January 2027 at the earliest.
- **Scope:** historical test only. Nothing in the live trial, the Signal Lab
  or their workflows changes.
- **Branch:** `research/pairs-trading`.

## 1. Question

When two closely related assets drift unusually far apart, does betting that
the gap closes make money after realistic costs? And is the "unusually far"
signal better than trading the same pairs at random times?

## 2. Pairs (fixed list, chosen now)

Each pair is two businesses or funds driven by the same forces. The list is
fixed now and no pairs are added later.

| # | Pair | Why they should move together | Data from (approx.) |
|---|---|---|---|
| 1 | KO / PEP | Soft drinks and snacks | 2005 |
| 2 | HD / LOW | Home improvement retail | 2005 |
| 3 | V / MA | Card payment networks | 2008 (V listed) |
| 4 | XOM / CVX | Integrated oil majors | 2005 |
| 5 | UPS / FDX | Parcel delivery | 2005 |
| 6 | JPM / BAC | Large US banks (included knowing it broke in 2008) | 2005 |
| 7 | GS / MS | Investment banks | 2005 |
| 8 | WMT / TGT | Big-box retail | 2005 |
| 9 | PG / CL | Household products | 2005 |
| 10 | MRK / PFE | Large pharma | 2005 |
| 11 | T / VZ | US telecom (spin-offs in 2022: data checks apply) | 2005 |
| 12 | MCD / YUM | Fast food (Yum China spin-off in 2016: data checks apply) | 2005 |
| 13 | EWA / EWC | Australia vs Canada country ETFs (both commodity economies) | 2005 |
| 14 | GLD / SLV | Gold vs silver | 2006 (SLV listed) |
| 15 | XLE / VDE | Two US energy-sector ETFs | 2005 |

- **Pairs 1–12** are single companies, which carry the risk that one company
  changes for good.
- **Pairs 13–15** are funds, which are more diversified.
- **Before running:** confirm every symbol is available from Tiingo, the
  existing data source. A symbol that is missing is reported, not replaced.

### Hindsight, disclosed up front

1. **The list was chosen in 2026 from pairs that are well known for moving
   together.** That knowledge comes partly from the period being tested.
   This favours the strategy.
   - *Mitigation:* a pair is traded in a period only if it passed a
     co-movement check using the 12 months before (§4). Pairs are not
     assumed to work.
2. **Survivorship:** every company here still exists today. Pairs whose
   companies failed or were taken over are missing. This also favours the
   strategy. It is disclosed, not corrected.
3. **Pairs known to have broken are included deliberately:** JPM/BAC in
   2008, and T/VZ and MCD/YUM around their spin-offs. This avoids testing
   only the good cases.
4. **Owner input:** the idea came from a conversation with the owner's
   friend (2026-12-08). No pairs-trading results were looked at before
   writing this plan.

## 3. Data

- **Prices:** daily dividend- and split-adjusted opens and closes from
  Tiingo. The SHA-256 of each file is recorded.
- **Data checks:**
  - any daily move above 60% (as in `lab/data.py`);
  - known spin-off dates.

  A pair is not traded in a 6-month period that contains a flagged day for
  either leg. Exclusions are counted and listed.
- **Cash:** idle cash earns BIL's return, as in the trial.

## 4. Method (the standard "distance" method, Gatev et al. 2006)

The test rolls forward in cycles. Each cycle is a **12-month formation
period** followed by a **6-month trading period**. A new cycle starts every 6
months, so trading periods do not overlap.

1. **Formation (look back only):**
   - Scale both prices to 1.0 at the start of the 12 months.
   - The *spread* is the difference between the two scaled prices.
   - Record its standard deviation σ over the 12 months.
   - **Co-movement check:** the pair is traded in the next 6 months only if
     the correlation of daily returns over the 12 months is ≥ 0.6.
2. **Trading (the next 6 months):** scale prices to 1.0 again at the start.
   - **Open** when the spread is more than **2σ** from zero at a close: buy
     the laggard and short the leader, equal dollars each side.
   - **Close** when the spread crosses back through zero, or on the last day
     of the 6 months, whichever comes first.
   - After a close, the pair may open again in the same 6 months.
3. **Execution:** every signal is taken at a close and filled at the **next
   trading day's open**, as in the trial.
4. **One fixed challenger** (no others):
   - **P1:** the same rules plus a stop-loss that closes the trade if the
     spread reaches **4σ**.
   - The primary strategy is **P0** (no stop).

## 5. Costs and capital (fixed now)

- **Trading costs:** 0.08% per side on each leg, the trial's ETF cost model.
  A round trip is 4 trades: open long, open short, close long, close short.
- **Short borrowing fee:** 0.5% a year on the short leg, charged daily. This
  is typical for easy-to-borrow large caps.
- **Capital:**
  - US$5,000 per pair.
  - An open trade uses US$2,500 long and US$2,500 short.
  - Returns are measured on the US$5,000 *committed*, whether or not a trade
    is open. This is the conservative measure.
- **No leverage beyond the short itself.**
- **Shorting caveat:** shorting is not allowed in the current trial. This
  test is historical only. Any paper track that shorts would need the
  owner's explicit approval, and a real account would need a margin account.

## 6. Comparisons

- **R, random timing (main control):**
  - the same pairs and the same 6-month periods;
  - the same number of trades, with the same holding lengths as P0's;
  - entry days and direction chosen at random;
  - 1,000 draws, seed 20261208.

  This asks whether the "gap is unusually wide" signal matters, or whether
  any long/short trade on these pairs would have done as well.
- **L, long-only version (reported, not pass/fail):** buy only the laggard,
  with the same entries and exits and no short. It is reported because it is
  the only form allowed under the current rules. It is not market-neutral.
- **Equal-weight buy-and-hold** of all 30 stocks and funds, for context.

## 7. Measures

- **Primary metric (named now):** P0's net annualised return on committed
  capital over the full sample.
  - **Significance:** its t-statistic using monthly returns.
  - **Against random timing:** the share of random-timing draws that do at
    least as well (a one-sided p-value).
- **Secondary measures:**
  - Sharpe ratio, worst drop and number of trades;
  - share of trades that **converged**, were **forced closed** at period end,
    or (for P1) were **stopped**;
  - average days held and costs paid;
  - correlation with SPY (is it really market-neutral?);
  - results by pair, by calendar year, in the **development period** (cycles
    starting before 2017) and in the **check period** (2017 onward);
  - with each pair removed, and with the best year removed;
  - results at **2× costs** (0.16% per side, 1% borrowing fee);
  - the biggest losing trades, each with a one-line note on what happened
    (for example, "JPM/BAC, Sept 2008").

## 8. Decision rules (fixed at freeze)

A separate paper track is worth proposing only if P0 or P1 passes **all** of
these:

1. **Real edge:**
   - net annualised return > 0 with t-stat ≥ 2 over the full sample;
   - > 0 in both the development and check periods;
   - p < 0.05 against random timing.
2. **Not one pair or one year:** the return stays > 0 with each pair removed
   in turn, and with the best calendar year removed.
3. **Survives costs:** the return stays > 0 at 2× costs.
4. **Recent decay check:** the check period (2017 onward) return is > 0 on
   its own. The literature says the edge shrank after the early 2000s.

If both P0 and P1 pass, P0 is preferred, because it is simpler.

If either one passes, the next step is a separate proposal. It would decide
long/short (needing the owner's approval) versus long-only, the workflow and
the schedule. The test does not decide these.

## 9. Outputs

- `research/pairs_trading.py`
- `research/results_pairs/REPORT.md`, with CSV tables in the same folder
- `research/results_pairs/RECOMMENDATION.md`

Only `research/` changes on this branch.
