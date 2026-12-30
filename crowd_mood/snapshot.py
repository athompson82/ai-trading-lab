"""Nightly Crowd Mood snapshot -> crowd_mood/snapshots/YYYY-MM-DD.json and crowd_mood/latest.json.

Each source fails on its own: a failure is recorded in the snapshot and the others still run.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import sources
from .universe import CRYPTO

HERE = Path(__file__).resolve().parent
SNAP = HERE / "snapshots"


def label(v: float | None) -> str | None:
    if v is None:
        return None
    return ("Extreme fear" if v <= 25 else "Fear" if v < 45 else "Neutral" if v <= 55 else
            "Greed" if v < 75 else "Extreme greed")


def take() -> dict:
    now = datetime.now(timezone.utc)
    snap: dict = {"date": now.strftime("%Y-%m-%d"), "fetched_at": sources.now_utc(), "errors": {}}

    def attempt(key, fn):
        try:
            snap[key] = fn()
        except Exception as exc:  # each source is independent
            snap[key] = None
            snap["errors"][key] = str(exc)[:300]

    def fng():
        s = sources.fear_greed(limit=8)
        v = float(s.iloc[-1])
        return {"value": v, "label": label(v), "as_of": str(s.index[-1].date()),
                "week_ago": float(s.iloc[0]) if len(s) >= 8 else None}

    def wiki():
        end = (now - timedelta(days=1)).strftime("%Y-%m-%d"); start = (now - timedelta(days=29)).strftime("%Y-%m-%d")
        out = {}
        for sym, titles in CRYPTO.items():
            v = sources.views_sum(titles, start, end)
            if len(v) >= 2:
                med = float(v.iloc[:-1].tail(28).median())
                out[sym] = {"date": str(v.index[-1].date()), "views": int(v.iloc[-1]), "median_28d": med,
                            "ratio": round(float(v.iloc[-1]) / med, 2) if med else None}
        return out

    attempt("fear_greed", fng)
    attempt("forum_stocks", lambda: sources.apewisdom("all-stocks", top=30))
    attempt("wallstreetbets", lambda: sources.apewisdom("wallstreetbets"))
    attempt("forum_crypto", lambda: sources.apewisdom("all-crypto"))
    attempt("wikipedia", wiki)
    attempt("prediction_markets", sources.polymarket_macro)
    return snap


def save(snap: dict) -> Path:
    SNAP.mkdir(exist_ok=True)
    p = SNAP / f"{snap['date']}.json"
    if p.exists():  # keep the first snapshot of a day (the cohort is defined by it)
        return p
    text = json.dumps(snap, indent=1, sort_keys=True)
    p.write_text(text)
    (HERE / "latest.json").write_text(text)
    return p


def main() -> int:
    snap = take()
    p = save(snap)
    ok = [k for k in ("fear_greed", "forum_stocks", "wallstreetbets", "forum_crypto", "wikipedia",
                      "prediction_markets") if snap.get(k)]
    print(f"{p.name}: ok={ok} errors={list(snap['errors'])}")
    for k, e in snap["errors"].items():
        print(f"  {k}: {e}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
