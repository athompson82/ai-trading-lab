"""Calendar-effects test. Implements research/CALENDAR_PLAN.md exactly (committed first).

Run:  python -m research.calendar_effects            (uses research/data/fomc_dates.csv if present)
      python -m research.calendar_effects --fetch    (re-downloads Fed dates first)
"""
from __future__ import annotations

import hashlib
import math
import re
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from lab import data
from lab.config import ETF_COSTS

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results_calendar"
FOMC_CSV = ROOT / "data" / "fomc_dates.csv"
PRIMARY, ROBUST = "SPY", ("IWM", "EFA")
CASH = "BIL"
DEV_END = pd.Timestamp("2017-01-01")
E1_PUBLISHED = pd.Timestamp("2015-03-01")
T_MIN = 2.4
COST = ETF_COSTS.per_side  # 0.08% per side
CAPITAL = 5000.0
FED = "https://www.federalreserve.gov/monetarypolicy/"
MONTHS = {m: i for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August",
                                       "September", "October", "November", "December"], 1)}
MON_ABBR = {m[:3]: i for m, i in MONTHS.items()}


# --------------------------------------------------------------------------- Fed dates
def _get(url: str) -> str:
    import requests
    r = requests.get(url, timeout=60, headers={"User-Agent": "research-script"})
    r.raise_for_status()
    return r.text


def fetch_fomc() -> pd.DataFrame:
    """Scheduled FOMC statement days (last day of each scheduled meeting), from federalreserve.gov."""
    rows = []
    for y in range(2006, 2021):  # historical yearly pages
        url = f"{FED}fomchistorical{y}.htm"
        html = _get(url)
        for h in re.findall(r"<h5[^>]*>([^<]*)", html):
            h = h.strip()
            if "Meeting" not in h or re.search(r"unscheduled|cancelled", h, re.I):
                continue  # conference calls, notation votes, unscheduled and cancelled meetings are excluded
            m = re.match(r"([A-Za-z]+)(?:/([A-Za-z]+))?\s+(\d+)(?:-(?:([A-Za-z]+)\s+)?(\d+))?\s.*Meeting\s*-\s*(\d{4})", h)
            if not m:
                raise ValueError(f"unparsed heading: {h!r}")
            mon1, mon2, d1, mon3, d2, yr = m.groups()
            mon = mon3 or mon2 or mon1
            rows.append({"date": date(int(yr), MONTHS.get(mon) or MON_ABBR[mon[:3]], int(d2 or d1)), "source": url, "label": h})
    url = f"{FED}fomccalendars.htm"
    html = _get(url)
    for blk in re.split(r'<h4><a id="\d+">', html)[1:]:
        yr = int(blk[:4])
        months = re.findall(r"fomc-meeting__month[^>]*><strong>([^<]*)", blk)
        dates = re.findall(r"fomc-meeting__date[^>]*>([^<]*)", blk)
        for mo, dt in zip(months, dates):
            if re.search(r"notation|unscheduled|cancelled", dt, re.I):
                continue
            last_mon = mo.split("/")[-1].strip()
            mnum = MONTHS.get(last_mon) or MON_ABBR[last_mon[:3]]
            day = int(re.findall(r"\d+", dt)[-1])
            rows.append({"date": date(yr, mnum, day), "source": url, "label": f"{mo} {dt.strip()} {yr}"})
    df = pd.DataFrame(rows).drop_duplicates("date").sort_values("date")
    df["fetched"] = str(date.today())
    FOMC_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(FOMC_CSV, index=False)
    return df


# --------------------------------------------------------------------------- data
def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16]


def prices(sym: str) -> pd.DataFrame:
    return data.load(sym)[["open", "close"]].dropna()


def day_sets(idx: pd.DatetimeIndex, fomc: pd.Series) -> dict[str, pd.Series]:
    s = pd.Series(idx, index=idx)
    ym = idx.to_period("M")
    pos = s.groupby(ym).cumcount()                       # 0-based position within month
    from_end = s.groupby(ym).cumcount(ascending=False)   # 0 = last trading day
    tom = (from_end == 0) | (pos <= 2)
    fed = pd.Series(idx.isin(pd.to_datetime(fomc)), index=idx)
    return {"E1": fed, "E2": pd.Series(tom.values, index=idx)}


# --------------------------------------------------------------------------- statistics
def welch(a: pd.Series, b: pd.Series) -> tuple[float, float]:
    a, b = a.dropna(), b.dropna()
    d = a.mean() - b.mean()
    se = math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return d, d / se if se > 0 else float("nan")


def paired(x: pd.Series) -> tuple[float, float]:
    x = x.dropna()
    return x.mean(), x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))


def skill(sym: str, fomc: pd.Series) -> tuple[pd.DataFrame, pd.DataFrame]:
    p = prices(sym)
    cc = p["close"].pct_change(fill_method=None)
    on = p["open"] / p["close"].shift(1) - 1
    intra = p["close"] / p["open"] - 1
    valid = cc.notna()
    idx = p.index[valid]
    sets = day_sets(p.index, fomc)
    periods = {"full": idx, "dev (<2017)": idx[idx < DEV_END], "check (2017+)": idx[idx >= DEV_END],
               "E1 after publication (2015-03+)": idx[idx >= E1_PUBLISHED]}
    rows, years = [], []
    for eff in ("E1", "E2", "E3"):
        for pname, ix in periods.items():
            if eff != "E1" and pname.startswith("E1"):
                continue
            if eff == "E3":
                d, t = paired((on - intra).loc[ix])
                n_in = len(ix)
            else:
                w = sets[eff].loc[ix]
                d, t = welch(cc.loc[ix][w], cc.loc[ix][~w])
                n_in = int(w.sum())
            rows.append({"asset": sym, "effect": eff, "period": pname, "metric (daily, %)": d * 100,
                         "t": t, "effect days": n_in, "all days": len(ix)})
        for y in sorted(set(idx.year)):
            ix = idx[idx.year == y]
            if eff == "E3":
                d = (on - intra).loc[ix].mean()
            else:
                w = sets[eff].loc[ix]
                d = cc.loc[ix][w].mean() - cc.loc[ix][~w].mean() if w.any() else np.nan
            years.append({"asset": sym, "effect": eff, "year": y, "metric (daily, %)": d * 100})
    return pd.DataFrame(rows), pd.DataFrame(years)


# --------------------------------------------------------------------------- trading
def simulate(p: pd.DataFrame, cash_r: pd.Series, o: pd.Series, d: pd.Series, cost: float) -> pd.DataFrame:
    """Daily strategy returns. o_t: holds the asset overnight (close t-1 -> open t); d_t: holds it during day t.
    A switch between asset and cash costs `cost` of equity. Cash earns BIL's daily return, split equally
    between the overnight and daytime halves when only one half is in cash."""
    on = (p["open"] / p["close"].shift(1) - 1).fillna(0.0)
    intra = (p["close"] / p["open"] - 1).fillna(0.0)
    half = (1 + cash_r) ** 0.5 - 1
    # sequence of holdings: ..., d_{t-1}, o_t, d_t, ...  each change is one trade
    seq_prev_d = d.shift(1).fillna(0.0)
    sw_open = (o != seq_prev_d).astype(float)          # trade at the close before t (or at day-1 start)
    sw_mid = (d != o).astype(float)                    # trade at the open of t
    g_on = np.where(o > 0, 1 + on, 1 + half)
    g_in = np.where(d > 0, 1 + intra, 1 + half)
    gross = (1 - cost * sw_open) * g_on * (1 - cost * sw_mid) * g_in
    return pd.DataFrame({"r": gross - 1, "trades": sw_open + sw_mid, "invested": (o + d) / 2})


def perf(df: pd.DataFrame, cost: float) -> dict:
    r = df["r"]
    eq = CAPITAL * (1 + r).cumprod()
    yrs = len(r) / 252
    dd = (eq / eq.cummax() - 1).min()
    return {"annual return": (eq.iloc[-1] / CAPITAL) ** (1 / yrs) - 1, "volatility": r.std() * math.sqrt(252),
            "Sharpe": r.mean() / r.std() * math.sqrt(252) if r.std() > 0 else 0.0, "worst drop": dd,
            "days invested": df["invested"].mean(), "trades / yr": df["trades"].sum() / yrs,
            "costs paid $": float((cost * df["trades"] * CAPITAL * (1 + r).cumprod().shift(1).fillna(1.0)).sum())}


def trading(sym: str, fomc: pd.Series) -> pd.DataFrame:
    p = prices(sym)
    cash = data.load(CASH)["close"].pct_change(fill_method=None).reindex(p.index).fillna(0.0)
    p = p.iloc[1:]
    cash = cash.loc[p.index]
    sets = day_sets(p.index, fomc)
    one = pd.Series(1.0, index=p.index)
    zero = pd.Series(0.0, index=p.index)
    strategies = {"Buy & hold": (one, one)}
    for eff in ("E1", "E2"):
        w = sets[eff].astype(float)
        strategies[f"{eff} at the close"] = (w, w)                       # bought at close t-1, sold at close t
        strategies[f"{eff} next open (sensitivity)"] = (w.shift(1).fillna(0.0), w)  # bought at open t, sold next open
    strategies["E3 overnight only"] = (one, zero)
    rows = []
    for mult, label in ((1, "1x"), (2, "2x")):
        c = COST * mult
        for name, (o, d) in strategies.items():
            df = simulate(p, cash, o, d, c)
            for pname, m in (("full", df.index >= df.index[0]), ("dev (<2017)", df.index < DEV_END),
                             ("check (2017+)", df.index >= DEV_END)):
                rows.append({"asset": sym, "costs": label, "strategy": name, "period": pname, **perf(df[m], c)})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- report
def verdict(sk: pd.DataFrame, tr: pd.DataFrame) -> pd.DataFrame:
    out = []
    s = sk[sk.asset == PRIMARY].set_index(["effect", "period"])
    t = tr[(tr.asset == PRIMARY) & (tr.costs == "1x")].set_index(["strategy", "period"])
    for eff, strat in (("E1", "E1 at the close"), ("E2", "E2 at the close"), ("E3", "E3 overnight only")):
        full, chk = s.loc[(eff, "full")], s.loc[(eff, "check (2017+)")]
        r1 = full["metric (daily, %)"] > 0 and full["t"] >= T_MIN
        r2 = chk["metric (daily, %)"] > 0
        if eff == "E1":
            r2 = r2 and s.loc[(eff, "E1 after publication (2015-03+)")]["metric (daily, %)"] > 0
        r3 = all(t.loc[(strat, per)]["Sharpe"] >= t.loc[("Buy & hold", per)]["Sharpe"]
                 for per in ("full", "check (2017+)"))
        status = ("CANDIDATE" if r1 and r2 and r3 else
                  "real but not worth trading at our costs" if r1 and r2 else "not a candidate")
        out.append({"effect": eff, "1 real (t>=2.4)": r1, "2 still alive": r2, "3 worth trading": r3, "verdict": status})
    return pd.DataFrame(out)


def md(df: pd.DataFrame, pct=(), num=()) -> str:
    d = df.copy()
    for c in d.columns:
        if c in pct:
            d[c] = d[c].map(lambda v: f"{v:+.2%}" if pd.notna(v) else "")
        elif c in num or d[c].dtype.kind == "f":
            d[c] = d[c].map(lambda v: f"{v:,.3f}" if pd.notna(v) else "")
    return d.to_markdown(index=False)


def main() -> None:
    if "--fetch" in sys.argv or not FOMC_CSV.exists():
        fetch_fomc()
    fomc_df = pd.read_csv(FOMC_CSV, parse_dates=["date"])
    fomc = fomc_df["date"]
    OUT.mkdir(exist_ok=True)
    syms = (PRIMARY, *ROBUST)
    sk, yr = zip(*(skill(s, fomc) for s in syms))
    sk, yr = pd.concat(sk), pd.concat(yr)
    tr = pd.concat(trading(s, fomc) for s in syms)
    v = verdict(sk, tr)
    sk.to_csv(OUT / "effects.csv", index=False)
    yr.to_csv(OUT / "effects_by_year.csv", index=False)
    tr.to_csv(OUT / "trading.csv", index=False)
    v.to_csv(OUT / "verdict.csv", index=False)

    p = prices(PRIMARY)
    in_range = fomc[(fomc >= p.index[1]) & (fomc <= p.index[-1])]
    not_trading = [str(d.date()) for d in in_range if d not in p.index]
    files = [data._path(s) for s in (*syms, CASH)] + [FOMC_CSV]
    yp = yr[yr.asset == PRIMARY].pivot(index="year", columns="effect", values="metric (daily, %)")
    pct_cols = ("annual return", "volatility", "worst drop", "days invested")
    tsel = tr[(tr.asset == PRIMARY) & (tr.costs == "1x")].drop(columns=["asset", "costs"])
    t2 = tr[(tr.asset == PRIMARY) & (tr.costs == "2x") & (tr.period == "full")].drop(columns=["asset", "costs", "period"])
    rob = tr[(tr.asset != PRIMARY) & (tr.costs == "1x") & (tr.period != "dev (<2017)")][
        ["asset", "strategy", "period", "annual return", "Sharpe"]]
    L = ["# Calendar effects: results", "",
         "Implements `research/CALENDAR_PLAN.md` (committed before this code). Historical test only; the live trial "
         "is unchanged.", "",
         "## Sample", "",
         f"- SPY daily returns {p.index[1].date()} to {p.index[-1].date()} ({len(p) - 1} days); development "
         f"(<2017) and check (2017+) as in the plan.",
         f"- Scheduled Fed statement days in range: {len(in_range)} (unscheduled meetings, conference calls and "
         f"notation votes excluded). Not trading days: {not_trading or 'none'}.",
         "- Data files (SHA-256, first 16): " + ", ".join(f"{f.name} {sha(f)}" for f in files), "",
         "## 1. Are the effects real? (SPY; daily %, metric as defined in the plan)", "",
         md(sk[sk.asset == PRIMARY].drop(columns="asset"), num=("metric (daily, %)", "t")), "",
         "### By calendar year (SPY, daily %)", "", yp.round(3).to_markdown(), "",
         "### Robustness: IWM and EFA", "", md(sk[sk.asset != PRIMARY], num=("metric (daily, %)", "t")), "",
         "## 2. Simulated trading (SPY, US$5,000, 0.08% per side per switch)", "",
         md(tsel, pct=pct_cols), "",
         "### At 2x costs (full sample)", "", md(t2, pct=pct_cols), "",
         "### Robustness: IWM and EFA (1x costs)", "", md(rob, pct=("annual return",)), "",
         "## 3. Decision rules (SPY)", "", v.to_markdown(index=False), ""]
    (OUT / "REPORT.md").write_text("\n".join(L))
    print(OUT / "REPORT.md")


if __name__ == "__main__":
    main()
