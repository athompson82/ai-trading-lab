"""Pre-registered historical tests A1, A2 and B1 (see PREREGISTRATION.md).

`python -m crowd_mood.backtest development` runs the development periods only.
The holdout periods are not reachable from this module.
"""
from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from lab import data as lab_data, metrics
from lab.config import SLEEVES
from lab.engine import run_backtest
from lab.strategies import trend_weights

from . import prices, sources
from .universe import CRYPTO, DOW_2016

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
RESULTS = HERE / "results"

A_START, A_END = "2018-02-01", "2022-12-31"
B_START, B_END = "2015-08-01", "2021-12-31"
SEED = 20261230


# ------------------------------------------------------------------ data (cached in Actions, not git)
def fng_history() -> pd.Series:
    p = DATA / "fng.csv"
    if p.exists():
        return pd.read_csv(p, index_col=0, parse_dates=True)["fng"]
    s = sources.fear_greed(0)
    DATA.mkdir(parents=True, exist_ok=True); s.to_frame().to_csv(p)
    return s


def views_history(key: str, titles: list[str]) -> pd.Series:
    p = DATA / "wiki" / f"{key}.csv"
    if p.exists():
        return pd.read_csv(p, index_col=0, parse_dates=True)["views"]
    v = sources.views_sum(titles, "2015-07-01", B_END)
    p.parent.mkdir(parents=True, exist_ok=True); v.to_frame().to_csv(p)
    return v


# ------------------------------------------------------------------ Test A
def a1(fng: pd.Series, close: pd.Series, horizon: int = 20) -> dict:
    close = close.asfreq("D").ffill()
    fwd = close.shift(-horizon) / close - 1
    df = pd.concat({"f": fng, "r": fwd}, axis=1).loc[A_START:A_END].dropna()
    df = df[df.index + pd.Timedelta(days=horizon) <= pd.Timestamp(A_END)]
    f, r = df["f"].to_numpy(), df["r"].to_numpy()

    def diff(fv):
        fear, greed = r[fv <= 25], r[fv >= 75]
        return (fear.mean() - greed.mean()) if len(fear) and len(greed) else np.nan

    real = diff(f)
    n = len(f)
    null = np.array([diff(np.roll(f, k)) for k in range(30, n - 30)])
    null = null[~np.isnan(null)]
    return {"days": n, "fear_days": int((f <= 25).sum()), "greed_days": int((f >= 75).sum()),
            "mean_after_fear": float(r[f <= 25].mean()), "mean_after_greed": float(r[f >= 75].mean()),
            "mean_all": float(r.mean()), "difference": float(real),
            "p": float((null >= real).mean()), "rotations": int(len(null))}


def _trend_setup():
    cfg = SLEEVES["crypto_trend"]
    assets = list(cfg.assets)
    opens, closes = lab_data.panel(assets, "open"), lab_data.panel(assets, "close")
    w = trend_weights(closes, cfg)
    return cfg, opens, closes, w


def _run(cfg, opens, closes, w):
    r = run_backtest("x", opens, closes, w, cfg, start=A_START, end="2023-01-01")
    return metrics.sharpe(r.returns, cfg.periods_per_year), metrics.max_drawdown(r.equity), r


def a2(fng: pd.Series) -> dict:
    cfg, opens, closes, w = _trend_setup()
    win = closes.loc[A_START:A_END].index
    f = fng.reindex(closes.index).ffill(limit=1)
    fw = f.loc[win].to_numpy()

    def braked(fvals):
        mask = pd.Series(False, index=closes.index)
        mask.loc[win] = np.nan_to_num(fvals, nan=0.0) >= 80
        return w.mul((~mask).astype(float), axis=0)

    s0, dd0, r0 = _run(cfg, opens, closes, w)
    s1, dd1, r1 = _run(cfg, opens, closes, braked(fw))
    n = len(fw)
    gains = []
    for k in range(30, n - 30, 7):
        sk, _, _ = _run(cfg, opens, closes, braked(np.roll(fw, k)))
        gains.append(sk - s0)
    gains = np.array(gains)
    gain = s1 - s0
    eq0, eq1 = r0.equity, r1.equity
    return {"sharpe_plain": float(s0), "sharpe_brake": float(s1), "maxdd_plain": float(dd0), "maxdd_brake": float(dd1),
            "return_plain": float(eq0.iloc[-1] / eq0.iloc[0] - 1), "return_brake": float(eq1.iloc[-1] / eq1.iloc[0] - 1),
            "costs_plain": float(r0.total_costs), "costs_brake": float(r1.total_costs),
            "brake_days": int((fw >= 80).sum()), "p": float((gains >= gain).mean()), "rotations": int(len(gains)),
            "useful": bool(s1 > s0 and dd1 >= dd0 and (gains >= gain).mean() < 0.05)}


# ------------------------------------------------------------------ Test B
def spikes(v: pd.Series) -> pd.Series:
    v = v.asfreq("D").fillna(0)
    med = v.shift(1).rolling(28, min_periods=28).median()
    return (v >= 3 * med) & (med > 0)


def excess_table(close: pd.Series, spy: pd.Series, h: int) -> pd.Series:
    """Excess return from close of trading day i to close of i+h, indexed by entry day."""
    c = pd.concat({"a": close, "m": spy}, axis=1).dropna()
    return (c["a"].shift(-h) / c["a"] - c["m"].shift(-h) / c["m"]).dropna()


def b_events(spk: pd.Series, trade_days: pd.DatetimeIndex, gap: int = 20) -> list[pd.Timestamp]:
    """Entry dates (first trading day after each spike day), with a 20-trading-day quiet period per name."""
    out, last_i = [], -10**9
    for t in spk[spk].index:
        if not (pd.Timestamp(B_START) <= t <= pd.Timestamp(B_END)):
            continue
        i = trade_days.searchsorted(t, side="right")
        if i >= len(trade_days) or i - last_i < gap:
            continue
        out.append(trade_days[i]); last_i = i
    return out


def b1(views: dict[str, pd.Series], closes: dict[str, pd.Series], spy: pd.Series, draws: int = 2000) -> dict:
    rng = np.random.default_rng(SEED)
    rows, dropped, pools = [], [], {}
    for tk, v in views.items():
        if (v.loc[:B_END] > 0).sum() < 3 * 365 or tk not in closes:
            dropped.append(tk); continue
        ex20, ex5 = excess_table(closes[tk], spy, 20), excess_table(closes[tk], spy, 5)
        days = closes[tk].dropna().index
        for e in b_events(spikes(v), days):
            if e in ex20.index:
                rows.append({"ticker": tk, "entry": str(e.date()), "ex20": float(ex20[e]),
                             "ex5": float(ex5.get(e, np.nan))})
        first_ok = v.index[0] + pd.Timedelta(days=29)
        pool = ex20.loc[max(first_ok, pd.Timestamp(B_START)):B_END]
        pools[tk] = pool.to_numpy()
    ev = pd.DataFrame(rows)
    if ev.empty:
        return {"events": 0, "dropped": dropped}
    real = float(ev["ex20"].mean())
    counts = ev["ticker"].value_counts()
    placebo = np.zeros(draws)
    for tk, c in counts.items():
        pool = pools[tk]
        placebo += rng.choice(pool, size=(draws, c), replace=True).sum(axis=1)
    placebo /= len(ev)
    return {"events": int(len(ev)), "names": int(ev["ticker"].nunique()), "dropped": dropped,
            "mean_ex20": real, "mean_ex5": float(ev["ex5"].mean()), "share_negative_20": float((ev["ex20"] < 0).mean()),
            "placebo_mean": float(placebo.mean()), "p": float((placebo <= real).mean()), "draws": draws,
            "top_events": ev.sort_values("ex20").head(5).to_dict("records")}


def crypto_spikes(views: dict[str, pd.Series]) -> dict:
    out = {}
    for sym, v in views.items():
        c = prices.get(sym, "2015-07-01").loc[:, "close"].asfreq("D").ffill()
        fwd = (c.shift(-20) / c - 1)
        ent = [t + pd.Timedelta(days=1) for t in spikes(v)[spikes(v)].index if pd.Timestamp(B_START) <= t <= pd.Timestamp(B_END)]
        kept, last = [], pd.Timestamp("1900-01-01")
        for t in ent:
            if (t - last).days >= 20:
                kept.append(t); last = t
        r = fwd.reindex(kept).dropna()
        base = fwd.loc[B_START:B_END].dropna()
        out[sym] = {"events": int(len(r)), "mean_fwd20_after_spike": float(r.mean()) if len(r) else None,
                    "mean_fwd20_all_days": float(base.mean())}
    return out


# ------------------------------------------------------------------ run + write
def pct(x, d=1):
    return "n/a" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x * 100:+.{d}f}%"


def write(res: dict) -> None:
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "development.json").write_text(json.dumps(res, indent=1, default=str))
    A1, A1e, A2, B, C = res["A1_btc"], res["A1_eth"], res["A2"], res["B1"], res["B_crypto"]
    v1 = A1["difference"] > 0 and A1["p"] < 0.05
    vb = B.get("events", 0) and B["mean_ex20"] < 0 and B["p"] < 0.05
    L = ["# Crowd Mood: development results", "",
         f"_Run {res['run_at']}. Rules: PREREGISTRATION.md (committed before any data). Holdout periods not touched._", "",
         "## Verdicts in plain English", "",
         f"- **A1, buy when others are scared (Bitcoin):** {'SUPPORTED' if v1 else 'NOT SUPPORTED'}. "
         f"Bitcoin's average next-20-day return was {pct(A1['mean_after_fear'])} after Extreme Fear days and "
         f"{pct(A1['mean_after_greed'])} after Extreme Greed days (all days: {pct(A1['mean_all'])}). "
         f"Chance of a gap this big by luck: {A1['p']:.0%}.",
         f"- **A2, a 'greed brake' for our crypto Trend Follower:** {'USEFUL' if A2['useful'] else 'NOT USEFUL'}. "
         f"Sharpe {A2['sharpe_plain']:.2f} → {A2['sharpe_brake']:.2f}; worst drop {pct(A2['maxdd_plain'], 0)} → "
         f"{pct(A2['maxdd_brake'], 0)}; return {pct(A2['return_plain'], 0)} → {pct(A2['return_brake'], 0)} "
         f"({A2['brake_days']} brake days). Luck check p = {A2['p']:.0%}.",
         (f"- **B1, Wikipedia attention spikes are followed by drops (stocks):** {'SUPPORTED' if vb else 'NOT SUPPORTED'}. "
          f"{B['events']} spikes in {B['names']} companies; average return versus the S&P 500 over the next 20 trading days "
          f"{pct(B['mean_ex20'], 2)} (random dates for the same companies: {pct(B['placebo_mean'], 2)}). "
          f"Chance by luck: {B['p']:.0%}." if B.get("events") else "- **B1:** no events (data problem; see JSON)."),
         "", "## Details", "",
         f"- A1 Ether (reported, not decisive): fear {pct(A1e['mean_after_fear'])}, greed {pct(A1e['mean_after_greed'])}, p = {A1e['p']:.0%}.",
         f"- A1 Bitcoin 5-day (reported): fear {pct(res['A1_btc_5d']['mean_after_fear'])}, greed {pct(res['A1_btc_5d']['mean_after_greed'])}, p = {res['A1_btc_5d']['p']:.0%}.",
         f"- A2 costs: {A2['costs_plain']:.0f} → {A2['costs_brake']:.0f} dollars on $5,000; {A2['rotations']} rotations in the luck check.",
         f"- B1 5-day average excess {pct(B.get('mean_ex5'), 2)}; share of spikes followed by underperformance {pct(B.get('share_negative_20'), 0)}; dropped names: {B.get('dropped') or 'none'}.",
         ]
    for sym, c in C.items():
        L.append(f"- {sym} Wikipedia spikes (description only): {c['events']} events, next 20 days {pct(c['mean_fwd20_after_spike'])} "
                 f"vs {pct(c['mean_fwd20_all_days'])} on all days.")
    L += ["", "_Next: the holdout periods run once, only with the owner's go-ahead. A supported claim becomes a candidate "
          "for the day-60 review, never an automatic change._", "",
          "Data: Crypto Fear & Greed Index by alternative.me; Wikimedia pageviews; prices from Coinbase and Tiingo."]
    (RESULTS / "DEVELOPMENT.md").write_text("\n".join(L) + "\n")


def development() -> dict:
    prices.MAX_REQUESTS = 35  # one-off download of 28 stocks; a manual run, away from the nightly trial
    fng = fng_history()
    btc, eth = prices.get("BTC-USD", "2015-07-20")["close"], prices.get("ETH-USD", "2016-05-01")["close"]
    res = {"run_at": sources.now_utc(), "A1_btc": a1(fng, btc), "A1_eth": a1(fng, eth), "A1_btc_5d": a1(fng, btc, 5),
           "A2": a2(fng)}
    views = {tk: views_history(tk, t) for tk, t in DOW_2016.items()}
    closes = {}
    for tk in DOW_2016:
        try:
            closes[tk] = prices.get(tk, "2015-06-01")["close"]
        except prices.Budget as exc:
            print(f"skip {tk}: {exc}")
    spy = lab_data.load("SPY")["close"]
    res["B1"] = b1(views, closes, spy)
    res["B_crypto"] = crypto_spikes({s: views_history(s, t) for s, t in CRYPTO.items()})
    write(res)
    return res


if __name__ == "__main__":
    if sys.argv[1:] != ["development"]:
        sys.exit("usage: python -m crowd_mood.backtest development  (the holdout is not available here)")
    out = development()
    print((RESULTS / "DEVELOPMENT.md").read_text())
