# Signal Lab: public-information strategies (plan)

Approved by the owner 2026-11-23. Separate from the running experiment;
nothing here changes plan v1 or its addenda.

## Question
Can a strategy built on free public information beat passive investing
after realistic costs?

## Constraints
- US$0 extra monthly spend: SEC EDGAR (free), Tiingo free tier, GitHub
  Actions, existing API credits.
- Once-a-day, end-of-day timing. The target effects last weeks, so
  minute-level speed isn't needed.
- Paid data or an always-on server are proposed only if a signal proves
  itself, and only what that signal needs.

## Phase 1: insider buying (starts mid-December 2026, after the shakedown)
1. Data: SEC Form 4 open-market purchases by officers and directors.
   Universe: the stocks the Tiingo free tier allows (about the S&P 500).
2. Development test on pre-holdout history only, with costs and a trial
   registry. Then a one-time locked holdout test, as in plan v1.
3. Report survivorship-bias exposure from the free data.
4. If it survives: pre-register and run a US$5,000 paper portfolio of US
   stocks from the February interim, scored against Buy & Hold, the Trend
   Follower and the random baseline. If it fails: report it and stop or
   move on.

## Phase 1b: learning-model challenger (added 2026-12-11, owner approved)

A machine-learning model is tested against the simple insider rule, inside
phase 1 and on the same data. It can only replace the rule by beating it
under the conditions below.

The features, model, label, retraining schedule and decision rules are fixed
in the phase 1 pre-registration before any model result is looked at.

### Three systems compared
- **Simple rule (baseline):** buy when 2 or more officers or directors make
  open-market purchases within 30 days.
  - Hold for 3 months.
  - Equal weight, at most 20 positions.
- **Learning model (challenger):** each month, rank every stock with an
  insider purchase in the last 30 days by the model's predicted 3-month
  return relative to SPY.
  - Hold the top 20 for 3 months.
  - Equal weight.
- **Random picks:** the same number of stocks at the same times, chosen at
  random from those with an insider purchase.
  - 1,000 draws with a fixed seed.

### Features (fixed list)

All features are known at the filing date.

- **Who bought:** CEO, CFO, director, other officer.
- **Size of the buy:** in dollars, and relative to the insider's existing
  holding.
- **Clustering:** how many insiders bought in the last 30 days.
- **Price momentum:** 1-month and 12-month.
- **Company size:** market value, from price × shares reported in filings.
- **Days since the last insider sale.**

No other data is used: no news, no AI, and nothing published after the
filing date.

### Model and label
- **Model:** gradient-boosted trees, using scikit-learn's
  `HistGradientBoostingRegressor` with fixed settings.
  - It is free and adds US$0 a month.
  - It is installed only in the Signal Lab's own environment.
- **Label (what it learns to predict):** the stock's return over the next
  3 months minus SPY's return over the same 3 months, measured from the next
  open after the filing.

### How it "learns" (walk-forward, monthly)
1. On the first trading day of each month, the model is retrained from
   scratch on every example whose 3-month outcome is already known.
   - This avoids using the future.
2. It then picks that month's stocks.
3. The first 3 years of data are used for training only. Picks start
   afterwards.
4. The same loop runs through history (the test) and later forward (paper
   trading), unchanged.

### Guardrails
- **The model retrains itself but never changes its own rules.**
  - Rule changes go through the existing improvement pipeline: proposed,
    approved by the owner, logged in DECISIONS.md, and used only from the
    next pre-registered round.
  - The fixed list covers features, settings, label, schedule, number of
    positions and risk limits.
- **Same costs and constraints as the trial:**
  - stock costs per the phase 1 cost model;
  - fills at the next open;
  - no leverage, no shorting;
  - simulated money only.
- **Every retraining is recorded:** date, training-set size, a hash of the
  model file and the picks. Any month can then be reproduced exactly.
- **Recorded as trials:** every model variant tried during development is
  logged in the trial registry. The holdout is run once, on the frozen
  version.

### Decision rules (the model replaces the simple rule only if all hold)
1. **Better than the simple rule:** higher net Sharpe in development and in
   the one-time holdout.
2. **Better than random:** net return above the 95th percentile of random
   picks in the holdout.
3. **Not one period:** better than the simple rule in at least 2 of 3 equal
   sub-periods of the development test.
4. **Survives costs:** still better than the simple rule at 2× costs.

Otherwise the simple rule (if it passes on its own) goes forward, and the
model's result is reported as "did not add value". That is a normal outcome:
in finance, simple rules often match or beat complex models.

## Phase 2: filing changes ("Lazy Prices") with an AI reader (added 2026-12-11, owner approved)

**When:** after the phase 1 historical test is finished, whether it passes or
fails, at about the February interim. Phase 2 reuses phase 1's SEC data
pipeline. It does not depend on insider buying working.

### Idea and evidence
- Cohen, Malloy & Nguyen ("Lazy Prices", *Journal of Finance*, 2020) found
  that companies whose annual or quarterly report text changes a lot from
  the previous year's go on to underperform for months.
  - The effect was strongest in the risk-factor and legal sections.
  - Their sample ran 1995–2014. A portfolio buying "non-changers" and
    shorting "changers" earned large returns before costs.
- The effect is slow, because investors rarely read 200-page filings.
  Daily timing is enough.
- **Risk:** the paper circulated from 2018, so the effect may have weakened.
  The test reports results after publication separately.

### Three systems compared
- **S, text similarity (the paper's method; no AI, free):**
  - Measure how similar each company's new 10-K or 10-Q is to the same
    filing a year earlier, overall and for the risk-factor section (Item 1A).
  - Each month, hold the 20 least-changed companies among those that filed
    in the last 3 months. Equal weight, held 3 months.
  - Long only.
  - The "most-changed" group is reported, and used only as an *avoid list*.
- **A, AI reader (challenger):**
  - The same filings. Claude reads only the sections S flags as changed and
    answers fixed questions in a fixed JSON format, such as: new or removed
    risks? new litigation? going-concern or liquidity language? severity
    1–5.
  - Companies with severe new risks are excluded from S's picks.
  - Only the changed passages are sent, to keep costs down.
- **R, random picks:** among the same filers, 1,000 draws with a fixed seed.

### Testing
- **History, S:** text similarity on EDGAR filings for the phase 1 universe.
  Development data comes before the holdout; the holdout test is run once,
  with costs and the trial registry, as in phase 1.
- **History, A:** the AI reader cannot be fully tested on history, because
  the model may "know" what happened next. That would be look-ahead bias.
  So A is tested:
  - on a small history sample, used only for a cost estimate and a sanity
    check, never as evidence;
  - **forward-only**, as a paper portfolio next to S.
- **Decision rules:** fixed in the phase 2 pre-registration before any
  results. The same pattern as phase 1:
  - beat random picks and the simple version;
  - not driven by one period;
  - survives 2× costs.

### Budget
- **S costs US$0.**
- **A has its own cap of US$20 a month.** It is enforced in code like the
  trial's AI budget guard, and the trial's US$60 cap is unchanged. If the cap
  is reached, A pauses for the rest of the month and logs that it did.

## Later phases (only if earlier phases justify them)
- Post-earnings drift: EDGAR XBRL earnings data.
- Combine surviving signals.

## Needed from the owner at start
- Approval to add sec.gov hosts to the environment's network allowlist.
- A contact email for the SEC's required User-Agent (personal or
  dedicated; the owner's choice).
