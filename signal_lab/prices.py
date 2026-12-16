"""Fetch Tiingo prices for the Signal Lab universe without crowding out the main trial (amendment A1).

- At most MONTH_CAP distinct symbols per calendar month (counted in prices_manifest.csv).
- At most PER_HOUR requests per hour, and none from 01:00 to 03:30 UTC (the main trial's daily run).
- Idempotent: symbols already saved are skipped, so it can be restarted at any time.

Run:  python -m signal_lab.prices
"""
from __future__ import annotations

import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from lab import data as labdata

ROOT = Path(__file__).resolve().parent
PRICES = ROOT / "data" / "prices"
UNIVERSE = ROOT / "data" / "universe.csv"
LOG = ROOT / "data" / "prices_manifest.csv"
MONTH_CAP = 450
PER_HOUR = 25
START = "2005-01-01"  # 12-month momentum needs a year before the 2006 data starts


def tiingo_symbol(t: str) -> str:
    return t.replace(".", "-")


def wanted() -> list[str]:
    u = pd.read_csv(UNIVERSE).sort_values("Weight", ascending=False)
    return ["SPY", "BIL"] + [tiingo_symbol(t) for t in u.loc[u.has_purchase, "Ticker"]]


def _log() -> pd.DataFrame:
    return pd.read_csv(LOG) if LOG.exists() else pd.DataFrame(columns=["symbol", "fetched_utc", "rows", "status"])


def _quiet_hours(now: datetime) -> bool:
    m = now.hour * 60 + now.minute
    return 60 <= m < 210


def run() -> None:
    PRICES.mkdir(parents=True, exist_ok=True)
    sent: list[float] = []
    for sym in wanted():
        if (PRICES / f"{sym}.csv").exists():
            continue
        log = _log()
        now = datetime.now(timezone.utc)
        month = now.strftime("%Y-%m")
        used = log[log.fetched_utc.astype(str).str[:7] == month].symbol.nunique()
        if used >= MONTH_CAP:
            print(f"monthly cap reached ({used}); remaining symbols wait for next month")
            return
        while _quiet_hours(datetime.now(timezone.utc)):
            time.sleep(300)
        sent = [t for t in sent if time.time() - t < 3600]
        if len(sent) >= PER_HOUR:
            time.sleep(3600 - (time.time() - sent[0]) + 5)
            sent = sent[1:]
        sent.append(time.time())
        try:
            df = labdata.fetch_tiingo(sym, START)
            df.to_csv(PRICES / f"{sym}.csv")
            status, rows = "ok", len(df)
        except Exception as exc:  # recorded, not retried in this pass
            status, rows = f"error: {type(exc).__name__}: {exc}"[:200], 0
        row = pd.DataFrame([{"symbol": sym, "fetched_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                             "rows": rows, "status": status}])
        pd.concat([log, row]).to_csv(LOG, index=False)
        print(sym, status, rows, flush=True)
    print("all symbols fetched")


if __name__ == "__main__":
    run()
