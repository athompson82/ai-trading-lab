# Account, tax and currency setup: model results

Implements the plan in `docs/LIVE_PILOT_PLAN.md` (D-043). **Not tax advice: estimates to take to an accountant.** Report-only; nothing in the trial changes.

## Inputs

- Pilot size C$5,000; US$/C$ 1.4383 (latest Tiingo rate).
- ETF Trend Follower backtest 2023-11-24 to 2026-12-09 (3.0 years, the holdout period): average 93% invested, 7% cash; 21 trades a year.
- Its average distribution yield: 2.35% a year (trailing-12-month distributions from Tiingo).
- Assumptions: bank FX 1.5% per conversion; Norbert's Gambit 0.05% spread plus 2 trades each way; US withholding 15%; high-interest savings ETF yield 2.5% (check the current rate); illustrative marginal tax rate 40% (Quebec combined rates run about 27.5%–53.3%); capital-gains inclusion 50%.
- One-time FX costs are spread over 3 years in the yearly total. A negative number is a gain.

## Setups ranked (cheapest first)

| setup                                     | broker                 |   one-time FX, bank (C$) |   one-time FX, Norbert's Gambit (C$) |   US tax withheld / yr (C$) |   commissions / yr (C$) |   capital-gains tax / yr (C$) |   idle cash: HISA ETF gain / yr (C$) |   yearly total (C$, Norbert, with HISA) | % of account / yr   |
|:------------------------------------------|:-----------------------|-------------------------:|-------------------------------------:|----------------------------:|------------------------:|------------------------------:|-------------------------------------:|----------------------------------------:|:--------------------|
| RRSP, US-listed funds                     | commission-free broker |                      150 |                                    5 |                           0 |                       0 |                             0 |                                   -9 |                                      -8 | -0.15%              |
| TFSA or RRSP, Canadian-listed equivalents | commission-free broker |                       12 |                                    0 |                           4 |                       0 |                             0 |                                   -9 |                                      -5 | -0.10%              |
| TFSA, US-listed funds                     | commission-free broker |                      150 |                                    5 |                          18 |                       0 |                             0 |                                   -9 |                                      10 | 0.20%               |
| Non-registered, US-listed funds           | commission-free broker |                      150 |                                    5 |                           0 |                       0 |                            72 |                                   -9 |                                      64 | 1.28%               |
| RRSP, US-listed funds                     | typical bank broker    |                      150 |                                   45 |                           0 |                     210 |                             0 |                                   -9 |                                     216 | 4.32%               |
| TFSA or RRSP, Canadian-listed equivalents | typical bank broker    |                       12 |                                   40 |                           4 |                     210 |                             0 |                                   -9 |                                     219 | 4.37%               |
| TFSA, US-listed funds                     | typical bank broker    |                      150 |                                   45 |                          18 |                     210 |                             0 |                                   -9 |                                     234 | 4.67%               |
| Non-registered, US-listed funds           | typical bank broker    |                      150 |                                   45 |                           0 |                     210 |                            72 |                                   -9 |                                     288 | 5.75%               |

## Holdings behind the dividend numbers

|     | average weight   | trailing 12m yield   | distribution yield contributed   |
|:----|:-----------------|:---------------------|:---------------------------------|
| SPY | 13.46%           | 1.08%                | 0.15%                            |
| IWM | 5.89%            | 1.03%                | 0.06%                            |
| EFA | 14.46%           | 3.42%                | 0.49%                            |
| EEM | 7.83%            | 1.95%                | 0.15%                            |
| TLT | 5.02%            | 4.80%                | 0.24%                            |
| IEF | 17.46%           | 4.09%                | 0.71%                            |
| GLD | 11.19%           | 0.00%                | 0.00%                            |
| DBC | 8.03%            | 2.54%                | 0.20%                            |
| VNQ | 9.28%            | 3.61%                | 0.33%                            |

## Non-registered account: the superficial-loss problem

- Realised gains about US$419/yr and losses US$104/yr on a US$5,000 account (Canadian average-cost method, adjusted prices).
- **US$43/yr of those losses (42% of them) would be 'superficial'**: the weekly system re-buys the same fund within 30 days, so the loss can't be claimed then (it is added to the cost base instead and deferred).
- Fixing this would need a swap rule (sell SPY, buy a similar but not identical S&P 500 fund). That changes the strategy, so it is a design question for the pilot, not for the trial.

## Takeaways for the pilot decision

1. **The broker matters far more than anything else.** About 21 trades a
   year at C$9.95 is about C$210 a year, 4.2% of a C$5,000 account. That is
   more than most strategies could hope to earn above the market. **A
   commission-free broker is essential for a weekly system at this size.**
2. **Never use the bank's currency rate.** At 1.5% each way it costs C$150
   to get in and out. Norbert's Gambit costs about C$5. Canadian-listed
   funds avoid the conversion almost entirely: only the DBC share needs
   US dollars.
3. **Account type is a smaller, second-order choice.**
   - TFSA vs RRSP differs by about C$18 a year: the 15% US tax on dividends
     is lost in a TFSA and not in an RRSP.
   - An RRSP has its own trade-offs: withdrawals are taxed as income, and
     you need contribution room.
   - A non-registered account costs about 1.3% a year more, from tax on
     realised gains. About 42% of its losses would also be blocked by the
     30-day superficial-loss rule, because the system re-buys funds weekly.
4. **Simplest good setup for a first pilot (to confirm with an
   accountant):**
   - a TFSA at a commission-free broker;
   - Canadian-listed equivalents where they exist;
   - idle cash parked in a high-interest savings ETF.

   About C$0 a year in frictions on C$5,000, against about C$234 a year for
   a TFSA at a bank broker.
5. **Recheck at pilot time:** TFSA "business income" risk for frequent
   trading; whether the chosen broker charges currency fees on US-listed
   trades; and the current high-interest savings ETF yield.
