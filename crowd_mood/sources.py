"""Fetchers for public crowd-mood data. Each returns plain Python/pandas objects and raises SourceError on failure."""
from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from urllib.parse import quote

import pandas as pd
import requests

UA = "ai-trading-lab-crowd-mood/0.1 (+https://github.com/athompson82/ai-trading-lab)"
_s = requests.Session()
_s.headers["User-Agent"] = UA


class SourceError(RuntimeError):
    pass


def _get(url: str, params: dict | None = None, tries: int = 4, ok404: bool = False):
    for attempt in range(tries):
        try:
            r = _s.get(url, params=params, timeout=30)
            if ok404 and r.status_code == 404:
                return None
            if r.status_code == 429 or r.status_code >= 500:
                raise SourceError(f"HTTP {r.status_code}")
            r.raise_for_status()
            return r.json()
        except (requests.RequestException, SourceError, ValueError) as exc:
            if attempt == tries - 1:
                raise SourceError(f"GET {url} failed: {exc}") from exc
            time.sleep(2 ** attempt * 2)


def _num(x, default=None):
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


# ------------------------------------------------------------------ Fear & Greed
def parse_fng(payload: dict) -> pd.Series:
    rows = payload.get("data") or []
    if not rows:
        raise SourceError("Fear & Greed: empty data")
    idx = pd.to_datetime([int(r["timestamp"]) for r in rows], unit="s", utc=True).tz_localize(None).normalize()
    s = pd.Series([float(r["value"]) for r in rows], index=idx, name="fng").sort_index()
    return s[~s.index.duplicated(keep="last")]


def fear_greed(limit: int = 0) -> pd.Series:
    """Daily index, indexed by UTC date. limit=0 = full history."""
    return parse_fng(_get("https://api.alternative.me/fng/", {"limit": limit, "format": "json"}))


# ------------------------------------------------------------------ Wikipedia
def parse_pageviews(payload: dict | None) -> pd.Series:
    items = (payload or {}).get("items") or []
    if not items:
        return pd.Series(dtype=float, name="views")
    idx = pd.to_datetime([i["timestamp"][:8] for i in items], format="%Y%m%d")
    return pd.Series([float(i["views"]) for i in items], index=idx, name="views").sort_index()


def pageviews(title: str, start: str, end: str) -> pd.Series:
    """Daily user views of one English Wikipedia article (start/end as YYYY-MM-DD, inclusive)."""
    t = quote(title.replace(" ", "_"), safe="")
    url = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/"
           f"{t}/daily/{start.replace('-', '')}00/{end.replace('-', '')}00")
    return parse_pageviews(_get(url, ok404=True))


def views_sum(titles: list[str], start: str, end: str) -> pd.Series:
    parts = [pageviews(t, start, end) for t in titles]
    parts = [p for p in parts if len(p)]
    if not parts:
        return pd.Series(dtype=float, name="views")
    return pd.concat(parts, axis=1).fillna(0).sum(axis=1).rename("views")


# ------------------------------------------------------------------ ApeWisdom (forum mentions)
def parse_apewisdom(payload: dict, top: int = 10) -> list[dict]:
    out = []
    for r in (payload or {}).get("results", [])[:top]:
        m, m0 = _num(r.get("mentions"), 0), _num(r.get("mentions_24h_ago"))
        out.append({"rank": int(_num(r.get("rank"), len(out) + 1)), "ticker": str(r.get("ticker", "")).upper(),
                    "name": str(r.get("name", ""))[:80], "mentions": int(m),
                    "mentions_24h_ago": None if m0 is None else int(m0),
                    "rank_24h_ago": None if _num(r.get("rank_24h_ago")) is None else int(_num(r.get("rank_24h_ago"))),
                    "upvotes": None if _num(r.get("upvotes")) is None else int(_num(r.get("upvotes")))})
    if not out:
        raise SourceError("ApeWisdom: no results")
    return out


def apewisdom(filt: str, top: int = 10) -> list[dict]:
    return parse_apewisdom(_get(f"https://apewisdom.io/api/v1.0/filter/{filt}/page/1"), top)


# ------------------------------------------------------------------ Polymarket (context only)
MACRO_WORDS = ("fed ", "fed?", "fomc", "interest rate", "rate cut", "rate hike", "recession", "inflation", "cpi",
               "unemployment", "gdp", "s&p", "nasdaq", "bitcoin", "ethereum", "tariff", "treasury", "powell")


def parse_polymarket(events: list, top: int = 8) -> list[dict]:
    out = []
    for e in events or []:
        title = str(e.get("title", ""))
        if not any(w in (title.lower() + " ") for w in MACRO_WORDS):
            continue
        for m in e.get("markets") or []:
            try:
                outcomes = m.get("outcomes"); prices = m.get("outcomePrices")
                outcomes = json.loads(outcomes) if isinstance(outcomes, str) else outcomes
                prices = json.loads(prices) if isinstance(prices, str) else prices
                yes = float(prices[[o.lower() for o in outcomes].index("yes")])
            except Exception:
                continue
            if m.get("closed") or not (0.02 <= yes <= 0.98):
                continue
            out.append({"event": title[:120], "question": str(m.get("question", ""))[:160], "yes": round(yes, 4),
                        "volume24h": round(_num(m.get("volume24hr"), 0) or 0, 0), "slug": e.get("slug")})
    out.sort(key=lambda r: -r["volume24h"])
    return out[:top]


def polymarket_macro(top: int = 8) -> list[dict]:
    ev = _get("https://gamma-api.polymarket.com/events",
              {"closed": "false", "active": "true", "order": "volume24hr", "ascending": "false", "limit": 200})
    return parse_polymarket(ev, top)


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
