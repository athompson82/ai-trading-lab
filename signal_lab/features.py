"""Monthly feature table (pre-registration §5–6): one row per company per formation month with at least one
qualifying officer/director purchase filed in the 30 calendar days up to the formation date.

Everything here uses information public on or before the formation date. The label is computed separately
and only ever used for rows whose label window has ended before a model is trained (see model.py).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
WINDOW_DAYS = 30
HOLD = 63


def load_prices(symbols) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Wide adjusted open, close and volume frames on SPY's trading calendar."""
    o, c, v = {}, {}, {}
    for s in symbols:
        p = DATA / "prices" / f"{s}.csv"
        if not p.exists():
            continue
        df = pd.read_csv(p, index_col=0, parse_dates=True)
        o[s], c[s], v[s] = df["open"], df["close"], df["volume"]
    cal = pd.read_csv(DATA / "prices" / "SPY.csv", index_col=0, parse_dates=True).index
    return (pd.DataFrame(o).reindex(cal), pd.DataFrame(c).reindex(cal), pd.DataFrame(v).reindex(cal))


def formation_dates(cal: pd.DatetimeIndex, first="2006-01-01", last_filing="2026-03-31") -> pd.DatetimeIndex:
    """Last trading day of each month, up to the month of the last available filing."""
    s = pd.Series(cal, index=cal)
    f = s.groupby(cal.to_period("M")).max()
    return pd.DatetimeIndex(f[(f >= pd.Timestamp(first)) & (f <= pd.Timestamp(last_filing) + pd.offsets.MonthEnd(0))])


def universe() -> pd.DataFrame:
    u = pd.read_csv(DATA / "universe.csv")
    u["symbol"] = u["Ticker"].str.replace(".", "-", regex=False)
    return u[u.has_purchase]


def insider_table(ciks) -> pd.DataFrame:
    d = pd.read_csv(DATA / "insider_trades.csv.gz", parse_dates=["filing_date"],
                    dtype={"title": str, "relationship": str})
    d = d[d.cik.isin(set(ciks))]
    t = d["title"].fillna("").str.upper()
    d["is_ceo"] = d.is_officer & (t.str.contains("CEO") | t.str.contains("CHIEF EXECUTIVE"))
    d["is_cfo"] = d.is_officer & (t.str.contains("CFO") | t.str.contains("CHIEF FINANCIAL"))
    d["is_other_officer"] = d.is_officer & ~d.is_ceo & ~d.is_cfo
    return d


def build(cal_open: pd.DataFrame, cal_close: pd.DataFrame, cal_vol: pd.DataFrame, u: pd.DataFrame,
          trades: pd.DataFrame, dates: pd.DatetimeIndex) -> pd.DataFrame:
    sym_of = dict(zip(u.cik, u.symbol))
    buys = trades[(trades.code == "P") & (trades.acq_disp == "A")].copy()
    buys["dollars"] = buys.shares * buys.price
    buys["rel"] = (buys.shares / buys.shares_after.where(buys.shares_after > 0)).clip(upper=10)
    sells = trades[trades.code == "S"][["cik", "filing_date"]]
    cal = cal_close.index
    dvol = (cal_close * cal_vol).rolling(60, min_periods=40).mean()
    rows = []
    for f in dates:
        i = cal.get_loc(f)
        w = buys[(buys.filing_date > f - pd.Timedelta(days=WINDOW_DAYS)) & (buys.filing_date <= f)]
        if w.empty:
            continue
        one = w.drop_duplicates(["accession", "trans_id"])          # joint filings: count each trade once
        g_any = w.groupby("cik")
        g_one = one.groupby("cik")
        feat = pd.DataFrame({
            "ceo": g_any.is_ceo.any(), "cfo": g_any.is_cfo.any(), "other_officer": g_any.is_other_officer.any(),
            "director": g_any.is_director.any(), "n_buyers": g_any.owner_cik.nunique(),
            "log_dollars": np.log1p(g_one.dollars.sum().clip(lower=0)), "rel_size": g_any.rel.max(),
        })
        last_sale = sells[sells.filing_date <= f].groupby("cik").filing_date.max()
        feat["days_since_sale"] = ((f - last_sale.reindex(feat.index)).dt.days).clip(upper=365).fillna(365)
        feat["symbol"] = [sym_of.get(c) for c in feat.index]
        feat = feat.dropna(subset=["symbol"])
        syms = [s for s in feat.symbol if s in cal_close.columns]
        feat = feat[feat.symbol.isin(syms)]
        c = cal_close.iloc
        feat["close"] = [cal_close.at[f, s] for s in feat.symbol]
        feat = feat[feat.close.notna()]                               # must be trading at formation
        feat["mom1"] = [cal_close.at[f, s] / c[i - 21][s] - 1 if i >= 21 else np.nan for s in feat.symbol]
        feat["mom12"] = [c[i - 21][s] / c[i - 252][s] - 1 if i >= 252 else np.nan for s in feat.symbol]
        feat["log_dvol"] = [np.log(dvol.at[f, s]) if dvol.at[f, s] > 0 else np.nan for s in feat.symbol]
        feat["formation"] = f
        rows.append(feat.reset_index())
    out = pd.concat(rows, ignore_index=True)
    out[["ceo", "cfo", "other_officer", "director"]] = out[["ceo", "cfo", "other_officer", "director"]].astype(int)
    return out


def add_labels(feat: pd.DataFrame, cal_open: pd.DataFrame) -> pd.DataFrame:
    """Label: open-to-open return over HOLD days from the next open, minus SPY's. label_end is when it is known."""
    cal = cal_open.index
    pos = {d: k for k, d in enumerate(cal)}
    lab, end = [], []
    for f, s in zip(feat.formation, feat.symbol):
        k = pos[f] + 1
        if k + HOLD >= len(cal):
            lab.append(np.nan); end.append(pd.NaT); continue
        e0, e1 = cal[k], cal[k + HOLD]
        r = cal_open.at[e1, s] / cal_open.at[e0, s] - 1
        b = cal_open.at[e1, "SPY"] / cal_open.at[e0, "SPY"] - 1
        lab.append(r - b); end.append(e1)
    return feat.assign(label=lab, label_end=end)


FEATURES = ["ceo", "cfo", "other_officer", "director", "n_buyers", "log_dollars", "rel_size", "days_since_sale",
            "mom1", "mom12", "log_dvol"]
