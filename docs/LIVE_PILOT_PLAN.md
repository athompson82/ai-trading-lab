# Real-money pilot: outline for the end-of-test decision (not authorised)

Recorded 2026-11-23 at the owner's request. Nothing here is built or switched
on. Any real-money trading needs the owner's separate authorisation and the
security controls below (original brief; PREREGISTRATION.md §4 Q5).

## Gate
Proceed only if the pre-registered go/no-go criteria are met for that system.

If the outcome is "lower risk, no proven edge" (as the holdout showed for the
ETF trend follower), the simpler real-money option is a low-cost balanced or
managed-futures ETF held in a TFSA, with no system at all.

## Execution options (safest first)
1. **Manual.** Each week the system sends an order ticket in Canadian-listed
   funds, sized to the real account. The owner places the orders and records
   the fills. Start here.
2. **One-click approval.** Orders are pre-staged at a broker with an API
   (e.g. Interactive Brokers) and the owner approves them. Only after about 3
   months of option 1 working.
3. **Fully automatic.** Only after months of option 2, with all the controls
   below.

## Pilot design
- A separate account holding only money the owner can afford to lose
  (e.g. C$1,000–5,000).
- A TFSA where possible. Check with a tax professional: very frequent trading
  in a TFSA can be treated as business income. Weekly rebalancing carries
  less of this risk than daily.
- Canadian-listed equivalents (e.g. VFV for SPY; Canadian spot Bitcoin/Ether
  ETFs for crypto) to avoid 1–2% currency-conversion costs. Re-test the
  strategy with the substitutes before going live.
- Paper portfolios keep running as the control group. Real fills are
  compared with simulated fills (implementation shortfall).
- Kill switches: per-order size cap, a daily loss limit that pauses trading,
  and an owner-controlled stop.
- Options 2 and 3 only: API key can trade but never withdraw; it is stored in
  encrypted secrets; broker two-factor authentication on; security review
  before enabling.

## Timeline if results justify it
1. Mid-March 2027: final report; go/no-go decision.
2. Then 3–6 months of option 1 with a small amount.
3. Review real-vs-paper results.
4. Add money only after 6–12 months of real results.

## To build (start near the day-60 interim)
- Weekly order ticket in Canadian funds, at real account size.
- A simple way to record fills.
- Real-vs-paper tracking.

## Account, tax and currency setup (plan added 2026-12-11, owner approved)

This is the most certain source of extra return: costs and taxes avoided
every year, whatever the market does. It is modelled before the February
interim so the pilot design can use it.

**This is not tax advice.** Account choices are confirmed with an accountant
before any real money moves. Quebec residents have provincial tax rules too.

### What is modelled
- **Script:** `research/account_setup.py`.
- **Report:** `research/results_account/REPORT.md`.
- **Inputs:**
  - the actual trailing-12-month dividends of each fund (Tiingo `divCash`);
  - the ETF Trend Follower's average holdings and turnover (from its
    backtest);
  - a C$5,000 pilot.
- **Result:** annual cost in C$ and % for each setup below.

1. **Currency conversion: bank vs Norbert's Gambit.**
   - Bank conversion: about 1.5% each way, as the CAD mirror assumes.
   - Norbert's Gambit: buy DLR in CAD, have the broker journal it to DLR.U,
     sell in USD. Costs about 0.1%, including two commissions and the spread.
     It takes a few days, so it suits a one-time funding conversion, not
     weekly trading.
   - The same comparison is shown against simply using Canadian-listed
     funds.
2. **US tax withheld on dividends (15%), by account and fund listing:**

   | Fund type | Non-registered | TFSA | RRSP |
   |---|---|---|---|
   | US-listed funds (e.g. SPY) | 15% withheld, recoverable as a foreign tax credit | 15% withheld and lost | 0% (exempt by treaty) |
   | Canadian-listed funds that hold US stocks directly (e.g. VFV) | 15% lost inside the fund | 15% lost inside the fund | 15% lost inside the fund |
   | Canadian funds holding a US fund | 15% lost, plus extra cost | 15% lost, plus extra cost | 15% lost, plus extra cost |

   Bond and gold funds pay mostly interest or nothing, so the effect differs
   by holding. That is why the trend system's actual mix is used.
3. **Tax-loss harvesting** (non-registered accounts only):
   - The trend system's realised losses from the backtest are applied
     against gains.
   - Canada's 30-day "superficial loss" rule is respected: no repurchase of
     the same fund within 30 days, or a swap to a similar but not identical
     fund.
4. **Idle cash:** what the trend system's average cash share earns at 0% vs
   in a high-interest savings ETF (yield as an input). Today the backtest
   uses BIL.
5. **Commissions:** the trial's per-trade cost assumption vs a
   commission-free broker. The spread remains in both.

### Output for the pilot decision
- A ranked list of setups, from cheapest to most expensive per year, for a
  C$5,000 account.
- One recommended setup to take to the accountant.
- The TFSA business-income risk for frequent trading is noted again (see
  Pilot design above).

### Report-only change to the trial (decision at the day-60 review)
The weekly CAD-mirror section could show a Norbert's Gambit scenario next to
the bank rate. It would be additive and report-only, like D-041. It is not
added now, so nothing in the trial changes before scoring.
