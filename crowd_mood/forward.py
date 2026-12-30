"""Forward test C: do the forums' most-mentioned stocks beat or trail the S&P 500 afterwards? (PREREGISTRATION.md)"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from . import prices

HERE = Path(__file__).resolve().parent
SNAP, RESULTS = HERE / "snapshots", HERE / "results"
HORIZONS = (1, 5, 20)
READOUTS = (40, 90)


INDEX_FUNDS = {"SPY", "QQQ", "VOO", "IVV", "VTI", "DIA", "IWM", "SPX", "NDX", "SPXL", "TQQQ", "SQQQ", "UVXY", "VIX"}
ALIASES = {"GOOG": "GOOGL"}


def companies(rows: list[dict], n: int = 10) -> list[str]:
    """Top n single companies from a forum list (pre-registration change log, 30 Dec 2026)."""
    out = []
    for r in rows:
        t = ALIASES.get(r["ticker"], r["ticker"])
        if t and t not in INDEX_FUNDS and t not in out:
            out.append(t)
    return out[:n]


def cohorts() -> list[tuple[str, list[str]]]:
    out = []
    for p in sorted(SNAP.glob("*.json")):
        s = json.loads(p.read_text())
        tks = companies(s.get("forum_stocks") or [])
        if tks:
            out.append((s["date"], tks))
    return out


def cohort_return(date: str, tickers: list[str], px: dict[str, pd.DataFrame], h: int) -> float | None:
    """Equal-weight excess return vs SPY: open of first trading day >= date to close h-1 trading days later."""
    spy = px.get("SPY")
    if spy is None:
        return None
    days = spy.index
    i = days.searchsorted(pd.Timestamp(date), side="left")
    if i + h - 1 >= len(days):
        return None
    d0, d1 = days[i], days[i + h - 1]
    m = spy.at[d1, "close"] / spy.at[d0, "open"] - 1
    rs = []
    for t in tickers:
        df = px.get(t)
        if df is None or d0 not in df.index or d1 not in df.index:
            continue
        rs.append(df.at[d1, "close"] / df.at[d0, "open"] - 1 - m)
    return float(np.mean(rs)) if len(rs) >= 5 else None


def newey_west_t(x: np.ndarray, lags: int = 20) -> float:
    x = np.asarray(x, float); n = len(x); e = x - x.mean()
    s = e @ e / n
    for l in range(1, min(lags, n - 1) + 1):
        s += 2 * (1 - l / (lags + 1)) * (e[l:] @ e[:-l]) / n
    return float(x.mean() / np.sqrt(s / n)) if s > 0 else float("nan")


def load_prices(cs, need_through: str, today: str) -> tuple[dict, list[str]]:
    """Refresh only names in cohorts that can still finish (last 45 days), stalest first, within the request cap."""
    px, skipped = {}, []
    recent = {t for d, tk in cs if pd.Timestamp(d) >= pd.Timestamp(today) - pd.Timedelta(days=45) for t in tk}
    names = sorted({t for _, tk in cs for t in tk})

    def staleness(t):
        df = prices.cached(t)
        return pd.Timestamp("1900-01-01") if df is None or not len(df) else df.index[-1]

    order = ["SPY"] + sorted(names, key=staleness)
    for t in order:
        try:
            px[t] = prices.get(t, "2026-11-01", need_through=need_through if (t == "SPY" or t in recent) else None)
        except Exception:
            df = prices.cached(t)
            if df is not None:
                px[t] = df
            skipped.append(t)
    return px, skipped


def evaluate(today: str) -> dict:
    cs = cohorts()
    if not cs:
        return {"cohorts": 0}
    last_trading = (pd.Timestamp(today) - pd.tseries.offsets.BDay(1)).strftime("%Y-%m-%d")
    px, skipped = load_prices(cs, last_trading, today)
    res = {"cohorts": len(cs), "first": cs[0][0], "last": cs[-1][0], "skipped_prices": skipped}
    for h in HORIZONS:
        x = np.array([v for d, tk in cs if (v := cohort_return(d, tk, px, h)) is not None])
        res[f"h{h}"] = {"n": int(len(x)), "mean": float(x.mean()) if len(x) else None,
                        "t": newey_west_t(x) if len(x) >= 10 else None}
    n20 = res["h20"]["n"]
    t = res["h20"]["t"]
    if n20 < READOUTS[0]:
        res["verdict"] = f"collecting: {n20} of {READOUTS[0]} finished 20-day cohorts before the first read-out"
    else:
        res["verdict"] = ("hype predicts a drop" if t is not None and t < -1.96 else
                          "hype predicts a rise" if t is not None and t > 1.96 else "no usable signal")
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "forward.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    import sys
    from datetime import datetime, timezone
    r = evaluate(datetime.now(timezone.utc).strftime("%Y-%m-%d"))
    print(json.dumps(r, indent=1))
    sys.exit(0)
