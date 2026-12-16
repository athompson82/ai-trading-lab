"""Signal Lab backtest (pre-registration §4, §7, §8; amendments A1, A2).

Portfolio: three thirds ("sleeves"); each month's picks go to sleeve (year*12+month) % 3, bought at the next
open with equal weights, sold at the open 63 trading days later or when that sleeve's next cohort is bought,
whichever comes first. Idle cash earns BIL. Costs: ETF_COSTS (0.08% per side, trades under US$25 skipped).

Two engines that must agree (tested): a daily simulator for the systems' full statistics, and a fast
cohort-chain for the 1,000 random draws (total return only).

Run:  python -m signal_lab.backtest development      (never touches holdout months)
      python -m signal_lab.backtest holdout          (once; refuses to run again)
"""
from __future__ import annotations

import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from lab.config import ETF_COSTS

from . import features as F
from .model import FIRST_PICK, random_picks, simple_rule, walk_forward

ROOT = Path(__file__).resolve().parent
RES = ROOT / "results"
HOLDOUT_START = pd.Timestamp("2023-11-01")
GUARD = ROOT / "HOLDOUT_RUN"
COST = ETF_COSTS.per_side
MIN_TRADE = ETF_COSTS.min_trade_usd
CAPITAL = 5000.0
N_RANDOM = 1000
SEED = 20261215


@dataclass
class Market:
    open: pd.DataFrame
    close: pd.DataFrame
    cash_r: pd.Series
    cal: pd.DatetimeIndex


def sleeve_of(f: pd.Timestamp) -> int:
    return (f.year * 12 + f.month) % 3


def schedule(dates, cal: pd.DatetimeIndex) -> pd.DataFrame:
    """Entry and exit day indices per formation date."""
    pos = {d: k for k, d in enumerate(cal)}
    rows = [{"formation": f, "sleeve": sleeve_of(f), "entry": pos[f] + 1} for f in dates if pos[f] + 1 < len(cal)]
    s = pd.DataFrame(rows)
    nxt = s.groupby("sleeve").entry.shift(-1)
    s["exit"] = np.minimum(s.entry + F.HOLD, nxt.fillna(10 ** 9)).clip(upper=len(cal) - 1).astype(int)
    return s


# --------------------------------------------------------------------------- daily simulator
def simulate(picks: dict, sch: pd.DataFrame, m: Market, cost: float = COST) -> dict:
    o, c = m.open.to_numpy(), m.close.ffill().to_numpy()
    xo = exit_prices(m)
    col = {s: j for j, s in enumerate(m.open.columns)}
    bil = m.cash_r.to_numpy()
    start, end = int(sch.entry.min()), int(sch.exit.max())
    cash = np.full(3, CAPITAL / 3)
    units = [dict() for _ in range(3)]
    ent = {int(r.entry): r for r in sch.itertuples()}
    exits: dict[int, list[int]] = {}
    for r in sch.itertuples():
        exits.setdefault(int(r.exit), []).append(int(r.sleeve))
    open_cohort = [None, None, None]
    eq, traded, paid = [], 0.0, 0.0
    for k in range(start, end + 1):
        # exits at the open (a cohort whose exit is today, or whose sleeve buys a new cohort today)
        to_close = set(exits.get(k, []))
        if k in ent:
            to_close.add(int(ent[k].sleeve))
        for sl in to_close:
            if open_cohort[sl] is None or not units[sl]:
                open_cohort[sl] = None
                continue
            for s, u in units[sl].items():
                val = u * xo[k, col[s]]
                cash[sl] += val * (1 - cost)
                traded += val
                paid += val * cost
            units[sl] = {}
            open_cohort[sl] = None
        if k in ent:
            r = ent[k]
            sl = int(r.sleeve)
            p = [s for s in picks.get(r.formation, []) if s in col and np.isfinite(o[k, col[s]])]
            if p:
                per = cash[sl] / len(p) / (1 + cost)
                if per >= MIN_TRADE:
                    for s in p:
                        units[sl][s] = per / o[k, col[s]]
                        cash[sl] -= per * (1 + cost)
                        traded += per
                        paid += per * cost
            open_cohort[sl] = r.formation
        cash = cash * (1 + bil[k])
        held = sum(u * c[k, col[s]] for sl in range(3) for s, u in units[sl].items())
        eq.append(cash.sum() + held)
    eq = pd.Series(eq, index=m.cal[start:end + 1])
    return {"equity": eq, "traded": traded, "costs": paid}


# --------------------------------------------------------------------------- fast cohort chain (random draws)
def exit_prices(m: Market) -> np.ndarray:
    """Sale price on day k: the open, or (no open that day, e.g. delisted) the last close before it."""
    o = m.open.to_numpy()
    prev = m.close.ffill().shift(1).to_numpy()
    return np.where(np.isfinite(o), o, prev)


def chain_factors(m: Market):
    o = m.open.to_numpy()
    xo = exit_prices(m)
    cum = np.concatenate([[0.0], np.cumsum(np.log1p(m.cash_r.to_numpy()))])
    col = {s: j for j, s in enumerate(m.open.columns)}

    def cash_growth(a: int, b: int) -> float:          # closes a..b inclusive
        return math.exp(cum[b + 1] - cum[a]) if b >= a else 1.0

    return o, xo, col, cash_growth


def chain_return(picks: dict, sch: pd.DataFrame, m: Market, fc, cost: float = COST) -> float:
    o, xo, col, cg = fc
    start, end = int(sch.entry.min()), int(sch.exit.max())
    total = 0.0
    for sl in range(3):
        v, t = CAPITAL / 3, start
        for r in sch[sch.sleeve == sl].itertuples():
            p = [s for s in picks.get(r.formation, []) if s in col and np.isfinite(o[r.entry, col[s]])]
            if not p:
                continue
            v *= cg(t, r.entry - 1)
            g = np.array([xo[r.exit, col[s]] / o[r.entry, col[s]] for s in p])
            g = np.where(np.isfinite(g), g, 1.0)
            v *= g.mean() * (1 - cost) / (1 + cost)
            t = r.exit
        v *= cg(t, end)
        total += v
    return total / CAPITAL - 1


# --------------------------------------------------------------------------- measures
def years(eq: pd.Series) -> float:
    return len(eq) / 252


def perf(eq: pd.Series, traded: float = 0.0, costs: float = 0.0) -> dict:
    r = eq.pct_change().dropna()
    y = years(eq)
    return {"annual return": (eq.iloc[-1] / CAPITAL) ** (1 / y) - 1, "volatility": r.std() * math.sqrt(252),
            "Sharpe": r.mean() / r.std() * math.sqrt(252) if r.std() > 0 else 0.0,
            "worst drop": float((eq / eq.cummax() - 1).min()),
            "turnover / yr": traded / eq.mean() / y, "costs paid $": costs}


def spy_equity(m: Market, start: int, end: int, cost: float = COST) -> pd.Series:
    u = CAPITAL / (1 + cost) / m.open["SPY"].iloc[start]
    return (m.close["SPY"].iloc[start:end + 1] * u).rename("SPY")


def ann(total: float, y: float) -> float:
    return (1 + total) ** (1 / y) - 1


# --------------------------------------------------------------------------- orchestration
def load():
    u = F.universe()
    syms = ["SPY", "BIL"] + list(u.symbol)
    o, c, v = F.load_prices(syms)
    missing = [s for s in syms if s not in c.columns]
    cash_r = c["BIL"].pct_change(fill_method=None).fillna(0.0)
    m = Market(o, c, cash_r, c.index)
    trades = F.insider_table(u.cik)
    dates = F.formation_dates(m.cal)
    feat = F.add_labels(F.build(o, c, v, u, trades, dates), o)
    return m, feat, dates, missing


def evaluate(name_dates: dict, m: Market, feat: pd.DataFrame, picks_S: dict, picks_M: dict, cost: float) -> dict:
    """Per period: S and M daily stats, SPY, and their percentile among random draws with matching counts."""
    fc = chain_factors(m)
    out = {}
    for pname, ds in name_dates.items():
        sch = schedule(ds, m.cal)
        start, end = int(sch.entry.min()), int(sch.exit.max())
        y = (end - start + 1) / 252
        spy = spy_equity(m, start, end, cost)
        spy_ann = ann(spy.iloc[-1] * (1 - cost) / CAPITAL - 1, y)       # bought and sold once, same costs
        res = {"SPY buy & hold": {**perf(spy), "annual return": spy_ann, "vs SPY": 0.0}}
        for sysname, picks in (("S simple rule", picks_S), ("M learning model", picks_M)):
            pk = {f: picks.get(f, []) for f in ds}
            sim = simulate(pk, sch, m, cost)
            st = perf(sim["equity"], sim["traded"], sim["costs"])
            st["vs SPY"] = st["annual return"] - spy_ann
            st["avg picks / month"] = float(np.mean([len(v) for v in pk.values()]))
            rng = np.random.default_rng(SEED)
            counts = {f: len(v) for f, v in pk.items()}
            draws = np.array([ann(chain_return(random_picks(feat, counts, rng), sch, m, fc, cost), y)
                              for _ in range(N_RANDOM)])
            st["random p50"] = float(np.median(draws))
            st["random p95"] = float(np.percentile(draws, 95))
            st["pct of random beaten"] = float((draws < st["annual return"]).mean() * 100)
            st["chain check (annual)"] = ann(chain_return(pk, sch, m, fc, cost), y)
            res[sysname] = st
        out[pname] = res
    return out


def periods(dates, holdout: bool) -> dict:
    ds = [f for f in dates if f >= FIRST_PICK]
    if not holdout:
        dev = [f for f in ds if f < HOLDOUT_START]
        n = len(dev)
        return {"development": dev, "dev sub-period 1": dev[: n // 3], "dev sub-period 2": dev[n // 3: 2 * n // 3],
                "dev sub-period 3": dev[2 * n // 3:]}
    return {"holdout": [f for f in ds if f >= HOLDOUT_START]}


def table(res: dict) -> str:
    rows = []
    for p, r in res.items():
        for s, st in r.items():
            rows.append({"period": p, "system": s, **st})
    df = pd.DataFrame(rows)
    fmt = df.copy()
    for col in df.columns:
        if col in ("annual return", "volatility", "worst drop", "vs SPY", "random p50", "random p95",
                   "chain check (annual)"):
            fmt[col] = df[col].map(lambda v: f"{v:+.2%}" if pd.notna(v) else "")
        elif df[col].dtype.kind == "f":
            fmt[col] = df[col].map(lambda v: f"{v:,.2f}" if pd.notna(v) else "")
    return fmt.to_markdown(index=False)


def main(which: str) -> None:
    RES.mkdir(exist_ok=True)
    if which == "holdout":
        if GUARD.exists():
            raise SystemExit("Holdout already run (signal_lab/HOLDOUT_RUN). It is run once only.")
        if not (RES / "DEVELOPMENT.md").exists():
            raise SystemExit("Write and commit the development verdict first.")
    m, feat, dates, missing = load()
    if missing:
        raise SystemExit(f"Prices missing for {len(missing)} symbols (e.g. {missing[:5]}); "
                         f"the test runs only on the complete universe (amendment A1).")
    use = [f for f in dates if f < HOLDOUT_START] if which == "development" else list(dates)
    feat_use = feat[feat.formation.isin(use)]
    if which == "development":
        # Labels that end inside the holdout are never visible to development models.
        feat_use = feat_use.assign(label=feat_use.label.where(feat_use.label_end < HOLDOUT_START))
    picks_S = simple_rule(feat_use, use)
    picks_M, mlog = walk_forward(feat_use, use)
    pr = periods(use, holdout=(which == "holdout"))
    res1 = evaluate(pr, m, feat_use, picks_S, picks_M, COST)
    res2 = evaluate({k: v for k, v in pr.items() if k in ("development", "holdout")}, m, feat_use,
                    picks_S, picks_M, COST * 2)
    tag = "DEVELOPMENT" if which == "development" else "HOLDOUT"
    mlog.to_csv(RES / f"model_log_{which}.csv", index=False)
    pd.DataFrame([{"formation": f, "S": " ".join(picks_S.get(f, [])), "M": " ".join(picks_M.get(f, []))}
                  for f in use if f >= FIRST_PICK]).to_csv(RES / f"picks_{which}.csv", index=False)
    json.dump({"1x": res1, "2x": res2}, open(RES / f"{which}.json", "w"), indent=1, default=str)
    L = [f"# Signal Lab phase 1: {which} results", "",
         "Implements `signal_lab/PREREGISTRATION.md` (with amendments A1, A2). Simulated money only.", "",
         f"- Formation months used: {sum(1 for f in use if f >= FIRST_PICK)}; feature rows: {len(feat_use):,}; "
         f"universe: {feat_use.symbol.nunique()} companies with purchases.", "",
         "## Costs 0.08% per side", "", table(res1), "", "## Costs 0.16% per side (2x)", "", table(res2), ""]
    (RES / f"{tag}.md").write_text("\n".join(L))
    if which == "holdout":
        GUARD.write_text(pd.Timestamp.now(tz="UTC").isoformat())
    print(RES / f"{tag}.md")


if __name__ == "__main__":
    main(sys.argv[1])
