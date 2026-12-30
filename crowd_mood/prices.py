"""Price cache for Crowd Mood. Stocks from Tiingo (cached in Actions, never committed), crypto from Coinbase.

Tiingo's free tier allows 500 distinct symbols a month and 50 requests an hour, shared with the main trial and
Signal Lab. This module allows at most MONTHLY_CAP new symbols a month and MAX_REQUESTS requests per run (kept small so the main trial never meets the hourly limit).
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from lab import data as lab_data

ROOT = Path(__file__).resolve().parent / "data"
PRICES = ROOT / "prices"
USAGE = ROOT / "tiingo_usage.json"
MONTHLY_CAP = 150
MAX_REQUESTS = 12
_requests = 0


class Budget(RuntimeError):
    pass


def _usage() -> dict:
    return json.loads(USAGE.read_text()) if USAGE.exists() else {}


def path(sym: str) -> Path:
    return PRICES / f"{sym.replace('/', '_').replace('.', '-')}.csv"


def cached(sym: str) -> pd.DataFrame | None:
    p = path(sym)
    return pd.read_csv(p, index_col=0, parse_dates=True) if p.exists() else None


def get(sym: str, start: str = "2015-01-01", need_through: str | None = None) -> pd.DataFrame:
    """Cached prices; downloads only if missing or older than need_through (YYYY-MM-DD)."""
    global _requests
    df = cached(sym)
    if df is not None and (need_through is None or (len(df) and df.index[-1] >= pd.Timestamp(need_through))):
        return df
    if sym.endswith("-USD"):
        df = lab_data.fetch_coinbase(sym, start)
    else:
        month = datetime.now(timezone.utc).strftime("%Y-%m")
        u = _usage(); used = set(u.get(month, []))
        if sym not in used and len(used) >= MONTHLY_CAP:
            raise Budget(f"Tiingo monthly cap of {MONTHLY_CAP} new symbols reached")
        if _requests >= MAX_REQUESTS:
            raise Budget("request limit for this run reached")
        _requests += 1
        df = lab_data.fetch_tiingo(sym, start)
        used.add(sym); u[month] = sorted(used)
        ROOT.mkdir(parents=True, exist_ok=True); USAGE.write_text(json.dumps(u, indent=1))
    PRICES.mkdir(parents=True, exist_ok=True)
    df.to_csv(path(sym))
    return df
