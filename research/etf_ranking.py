"""ETF ranking backtest, implementing research/PLAN.md exactly (option B, historical only).

Run from the repository root:  python -m research.etf_ranking
Writes research/results/REPORT.md and CSV tables. Reads only data/raw and the trial's
engine/config; changes nothing in lab/ or ledger/.
"""
from __future__ import annotations

import hashlib
import math
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from lab import data
from lab.config import ETF_SLEEVE
from lab.engine import Portfolio, run_backtest, step
from lab.strategies import trend_weights

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent / "results"
UNIVERSE = list(ETF_SLEEVE.assets)
H = 20                 # window length, trading days
SKIP, LOOK = 21, 252   # 12-1 month momentum
SEED, N_PERM = 20261208, 1000
SPLIT = pd.Timestamp("2017-01-01")
MAX_MOVE = 0.60


# --------------------------------------------------------------------------- signals (data <= t only)
def signals(closes: pd.DataFrame) -> dict[str, pd.DataFrame]:
    s0 = closes.shift(SKIP) / closes.shift(LOOK) - 1
    vol = closes.pct_change(fill_method=None).rolling(LOOK, min_periods=250).std() * math.sqrt(252)
    return {"S0 12-1 momentum": s0, "S1 vol-adjusted momentum": s0 / vol}


def rank_rows(df: pd.DataFrame) -> np.ndarray:
    """Rank 1..n per row, ties broken alphabetically (columns are sorted)."""
    cols = sorted(df.columns)
    return df[cols].rank(axis=1, method="first").to_numpy()


def spearman_from_ranks(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    n = a.shape[1]
    d2 = ((a - b) ** 2).sum(axis=1)
    return 1 - 6 * d2 / (n * (n * n - 1))


# --------------------------------------------------------------------------- windows
def windows(closes: pd.DataFrame, sigs: dict[str, pd.DataFrame]):
    idx = closes.index
    valid_now = closes.notna().all(axis=1)
    ok = (valid_now & closes.shift(SKIP).notna().all(axis=1) & closes.shift(LOOK).notna().all(axis=1)
          & sigs["S1 vol-adjusted momentum"].notna().all(axis=1))
    t0 = int(np.argmax(ok.to_numpy()))
    rets = closes.pct_change(fill_method=None)
    rows, excluded = [], []
    for i in range(t0, len(idx) - H, H):
        t, e = idx[i], idx[i + H]
        reason = None
        if not (closes.loc[t].notna().all() and closes.loc[e].notna().all()):
            reason = "missing close"
        elif (rets.iloc[i + 1:i + H + 1].abs() > MAX_MOVE).any().any():
            reason = f"daily move > {MAX_MOVE:.0%}"
        elif not ok.iloc[i]:
            reason = "signal history incomplete"
        if reason:
            excluded.append((t, reason))
            continue
        rows.append((i, t, e))
    return idx[t0], rows, excluded


# --------------------------------------------------------------------------- trading
def simulate(opens, closes, cash_r, decisions: dict, cfg) -> tuple[pd.Series, pd.DataFrame]:
    """Decisions at a close execute at the next trading day's open, via the trial's engine.step."""
    idx = closes.index
    last = closes.ffill()
    pf = Portfolio(cash=cfg.capital, peak_equity=cfg.capital)
    eq, fills, pending = [], [], None
    for i, d in enumerate(idx):
        res = step(pf, pending, d, opens.iloc[i].to_dict(), last.iloc[i - 1].to_dict() if i else {},
                   last.iloc[i].to_dict(), closes.iloc[i].to_dict(), {}, float(cash_r.iloc[i]), cfg, eq,
                   decide=False)
        fills += res.fills
        pending = decisions.get(d)
    return pd.Series(eq, index=idx), pd.DataFrame([f.__dict__ for f in fills])


def perf(eq: pd.Series, fills: pd.DataFrame | None = None) -> dict:
    r = eq.pct_change().dropna()
    yrs = len(r) / 252
    out = {"annual return": (eq.iloc[-1] / eq.iloc[0]) ** (1 / yrs) - 1 if yrs > 0 else np.nan,
           "volatility": r.std() * math.sqrt(252),
           "Sharpe": r.mean() / r.std() * math.sqrt(252) if r.std() > 0 else np.nan,
           "worst drop": (eq / eq.cummax() - 1).min()}
    if fills is not None:
        traded = (fills["units"].abs() * fills["price"]).sum() if len(fills) else 0.0
        out["turnover / yr"] = traded / eq.mean() / yrs if yrs > 0 else np.nan
        out["costs paid $"] = fills["cost_usd"].sum() if len(fills) else 0.0
    return out


def fmt_pct(x):
    return "—" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:+.2%}"


# --------------------------------------------------------------------------- main
def main() -> str:
    OUT.mkdir(parents=True, exist_ok=True)
    closes = data.panel(UNIVERSE, "close").sort_index()
    opens = data.panel(UNIVERSE, "open").reindex(closes.index)
    cash_r = data.load("BIL")["close"].pct_change(fill_method=None).reindex(closes.index).fillna(0.0)
    hashes = {f"{s}.csv": hashlib.sha256((data.DATA_DIR / f"{s}.csv").read_bytes()).hexdigest()[:16]
              for s in UNIVERSE + ["BIL"]}
    sigs = signals(closes)
    t0, wins, excluded = windows(closes, sigs)
    cols = sorted(UNIVERSE)
    n = len(wins)
    fwd = pd.DataFrame([(closes.loc[e, cols] / closes.loc[t, cols] - 1).to_numpy() for _, t, e in wins],
                       index=[t for _, t, _ in wins], columns=cols)
    fwd_rank = rank_rows(fwd)
    is_dev = fwd.index < SPLIT

    # ---------------- ranking skill
    rng = np.random.default_rng(SEED)
    rand_means = []
    for _ in range(N_PERM):
        perm = np.argsort(rng.random((n, len(cols))), axis=1).argsort(axis=1) + 1.0
        rand_means.append(spearman_from_ranks(perm, fwd_rank).mean())
    rand_means = np.array(rand_means)

    rank_rows_out, per_window, yearly_ic, loo_rows, contrib_rows = [], {}, {}, [], []
    for name, s in sigs.items():
        sv = s.loc[fwd.index, cols]
        ic = spearman_from_ranks(rank_rows(sv), fwd_rank)
        top = sv.rank(axis=1, method="first", ascending=False) <= 3
        bot = sv.rank(axis=1, method="first", ascending=True) <= 3
        top_ret = (fwd * top).sum(axis=1) / 3
        bot_ret = (fwd * bot).sum(axis=1) / 3
        ew = fwd.mean(axis=1)
        excess = top_ret - ew
        per_window[name] = pd.DataFrame({"IC": ic, "top3": top_ret, "bottom3": bot_ret, "equal weight": ew,
                                         "top3 - EW": excess,
                                         "top3 ETFs": top.apply(lambda r: " ".join(c for c in cols if r[c]), axis=1)},
                                        index=fwd.index)
        p_perm = float((rand_means >= ic.mean()).mean())
        tstat = ic.mean() / (ic.std(ddof=1) / math.sqrt(n))
        yearly = pd.Series(ic, index=fwd.index).groupby(fwd.index.year).mean()
        yearly_ic[name] = yearly
        ex_year = excess.groupby(excess.index.year).mean()
        best_year = int(ex_year.idxmax())
        rank_rows_out.append({
            "signal": name, "windows": n, "mean IC (primary)": ic.mean(), "t-stat": tstat,
            "permutation p": p_perm, "IC dev (<2017)": ic[is_dev].mean(), "IC check (2017+)": ic[~is_dev].mean(),
            "% windows IC>0": (ic > 0).mean(), "top3 - bottom3 / window": (top_ret - bot_ret).mean(),
            "top3 beats EW (hit rate)": (excess > 0).mean(), "top3 - EW / window": excess.mean(),
            "best year": best_year, "top3 - EW / window, best year removed":
                excess[excess.index.year != best_year].mean(),
            "years with IC>0": f"{int((yearly > 0).sum())}/{len(yearly)}"})
        # leave one ETF out
        for drop in cols:
            keep = [c for c in cols if c != drop]
            ic_l = spearman_from_ranks(rank_rows(sv[keep]), rank_rows(fwd[keep]))
            top_l = sv[keep].rank(axis=1, method="first", ascending=False) <= 3
            ex_l = (fwd[keep] * top_l).sum(axis=1) / 3 - fwd[keep].mean(axis=1)
            loo_rows.append({"signal": name, "ETF removed": drop, "mean IC": ic_l.mean(),
                             "top3 - EW / window": ex_l.mean()})
        # which ETFs supplied the top-3 excess
        for c in cols:
            contrib_rows.append({"signal": name, "ETF": c, "times in top 3": int(top[c].sum()),
                                 "share of windows": top[c].mean(),
                                 "contribution to top3 - EW / window": ((fwd[c] - ew) * top[c]).sum() / 3 / n})
    ranking = pd.DataFrame(rank_rows_out).set_index("signal")
    loo = pd.DataFrame(loo_rows)
    contrib = pd.DataFrame(contrib_rows)

    # ---------------- trading (same dates; next-open execution; ETF cost model)
    cfg_rank = replace(ETF_SLEEVE, rebalance_band=0.0, max_weight=1.0)
    sim_closes, sim_opens, sim_cash = closes.loc[t0:], opens.loc[t0:], cash_r.loc[t0:]
    curves, fills_by = {}, {}
    for name, s in sigs.items():
        dec = {}
        for _, t, _ in wins:
            top = s.loc[t, cols].rank(method="first", ascending=False) <= 3
            dec[t] = {c: (1 / 3 if top[c] else 0.0) for c in cols}
        curves[f"Top-3 by {name}"], fills_by[f"Top-3 by {name}"] = simulate(sim_opens, sim_closes, sim_cash, dec, cfg_rank)
    dec_ew = {t: {c: 1 / 9 for c in cols} for _, t, _ in wins}
    curves["Equal weight (9 ETFs)"], fills_by["Equal weight (9 ETFs)"] = simulate(sim_opens, sim_closes, sim_cash,
                                                                                 dec_ew, cfg_rank)
    tw = trend_weights(closes, ETF_SLEEVE)
    bt = run_backtest("trend", opens, closes, tw, ETF_SLEEVE, cash_returns=cash_r, start=str(t0.date()))
    curves["Current Trend Follower"], fills_by["Current Trend Follower"] = bt.equity, bt.fills

    def period(eq, lo=None, hi=None):
        e = eq
        if lo is not None:
            e = e[e.index >= lo]
        if hi is not None:
            e = e[e.index < hi]
        return e

    trade_rows = []
    for k, eq in curves.items():
        f = fills_by[k]
        for label, lo, hi in [("full", None, None), ("dev (<2017)", None, SPLIT), ("check (2017+)", SPLIT, None)]:
            e = period(eq, lo, hi)
            ff = f[(f["date"] >= (lo or e.index[0])) & (f["date"] < (hi or e.index[-1] + pd.Timedelta(days=1)))] \
                if len(f) else f
            trade_rows.append({"strategy": k, "period": label, **perf(e, ff)})
    trading = pd.DataFrame(trade_rows)
    yearly_ret = pd.DataFrame({k: eq.resample("YE").last().pct_change() for k, eq in curves.items()})
    first_year = pd.DataFrame({k: [eq.resample("YE").last().iloc[0] / eq.iloc[0] - 1] for k, eq in curves.items()},
                              index=[yearly_ret.index[0]])
    yearly_ret.iloc[0] = first_year.iloc[0]
    yearly_ret.index = yearly_ret.index.year

    # ---------------- write outputs
    ranking.to_csv(OUT / "ranking_skill.csv")
    trading.to_csv(OUT / "trading.csv", index=False)
    yearly_ret.to_csv(OUT / "trading_by_year.csv")
    pd.DataFrame(yearly_ic).to_csv(OUT / "ic_by_year.csv")
    loo.to_csv(OUT / "leave_one_etf_out.csv", index=False)
    contrib.to_csv(OUT / "etf_contributions.csv", index=False)
    pd.concat(per_window, axis=1).to_csv(OUT / "windows.csv")

    L = ["# ETF ranking backtest: results", "",
         "Implements `research/PLAN.md` (committed before this code). Historical test only; nothing in the live "
         "trial was changed.", "",
         "## Sample", "",
         f"- First eligible formation date t0: **{t0.date()}** (all 9 ETFs with 252 days of history; DBC starts 2006-02-03).",
         f"- Eligible non-overlapping 20-day windows: **{n}** (formation dates {fwd.index[0].date()} to "
         f"{fwd.index[-1].date()}); development (<2017): {int(is_dev.sum())}, check (2017+): {int((~is_dev).sum())}.",
         f"- Excluded windows: {len(excluded)}" + (": " + "; ".join(f"{t.date()} ({r})" for t, r in excluded)
                                                 if excluded else " (none failed the data checks)."),
         f"- Data files (SHA-256, first 16): " + ", ".join(f"{k} {v}" for k, v in hashes.items()), "",
         "## 1. Ranking skill", "",
         f"Primary metric: mean Spearman rank correlation (IC). Random rankings: {N_PERM} draws, "
         f"mean IC {rand_means.mean():+.3f}, 95th percentile {np.percentile(rand_means, 95):+.3f}.", ""]
    show = ranking.copy()
    for c in show.columns:
        if c in ("windows", "best year", "years with IC>0"):
            continue
        if c in ("t-stat",):
            show[c] = show[c].map(lambda x: f"{x:+.2f}")
        elif c in ("permutation p",):
            show[c] = show[c].map(lambda x: f"{x:.3f}")
        elif "IC" in c and "%" not in c:
            show[c] = show[c].map(lambda x: f"{x:+.3f}")
        else:
            show[c] = show[c].map(fmt_pct)
    L += [show.T.to_markdown(), "", "### IC by calendar year", "",
          pd.DataFrame(yearly_ic).map(lambda x: f"{x:+.2f}").to_markdown(), "",
          "### Leave one ETF out (mean IC; top-3 minus EW per window)", "",
          loo.pivot(index="ETF removed", columns="signal", values="mean IC").map(lambda x: f"{x:+.3f}").to_markdown(),
          "", "### Which ETFs supplied the top-3 excess", "",
          contrib.pivot(index="ETF", columns="signal", values="contribution to top3 - EW / window")
          .map(lambda x: f"{x:+.3%}").to_markdown(), "",
          "## 2. Simulated trading (same dates, next-open execution, 0.08%/side costs)", ""]
    tshow = trading.copy()
    for c in ("annual return", "volatility", "worst drop"):
        tshow[c] = tshow[c].map(fmt_pct)
    tshow["Sharpe"] = tshow["Sharpe"].map(lambda x: f"{x:.2f}")
    tshow["turnover / yr"] = tshow["turnover / yr"].map(lambda x: f"{x:.1f}x")
    tshow["costs paid $"] = tshow["costs paid $"].map(lambda x: f"${x:,.0f}")
    L += [tshow.to_markdown(index=False), "", "### Calendar-year returns", "",
          yearly_ret.map(fmt_pct).to_markdown(), ""]
    (OUT / "REPORT.md").write_text("\n".join(L) + "\n")
    return str(OUT / "REPORT.md")


if __name__ == "__main__":
    print(main())
