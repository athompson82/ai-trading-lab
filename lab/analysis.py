"""Report-only comparisons (addendum A1, section 6). They never affect trading.

1. Pure-AI shadow: replays the AI trader's raw choices (as logged in the
   ledger) with only the hard limits (per-asset caps, no leverage) and the same
   costs and timing, but without the drawdown brake. This shows what the AI's
   own judgement was worth.

2. Random-guessing baseline: 1,000 portfolios that pick random weights on the
   same assets, rebalance weekly under the same band, caps and costs. Each
   real portfolio is ranked against them: a result inside the random spread is
   indistinguishable from luck.
"""
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from . import data
from .config import CostModel, SLEEVES, SleeveConfig
from .engine import Portfolio, apply_risk, is_rebalance_day, step

N_RANDOM = 1000
# Report-only extra data (not part of the frozen config): managed-futures ETFs,
# i.e. professionally run, diversified trend following you can simply buy.
REPORT_ONLY_ETFS = ("DBMF", "KMLM")

# Cost scenarios for re-pricing the SAME decisions (per side, all-in).
COST_SCENARIOS = {
    "etf_trend": {"modelled (0.08%)": 0.0008, "low-cost broker (0.03%)": 0.0003},
    "crypto_trend": {"modelled: Coinbase taker (0.75%)": 0.0075, "Coinbase limit order (~0.45%)": 0.0045,
                     "Kraken maker (~0.30%)": 0.0030, "spot crypto ETF (~0.10%)": 0.0010},
}
SEED = 20261123  # fixed so the baseline is reproducible


def _prices(cfg: SleeveConfig, start: str):
    assets = list(cfg.assets)
    opens, closes = data.panel(assets, "open"), data.panel(assets, "close")
    m = closes.index >= pd.Timestamp(start)
    cash = None
    if cfg.cash_proxy:
        cash = data.load(cfg.cash_proxy)["close"].pct_change(fill_method=None).reindex(closes.index).fillna(0.0)
    return opens[m], closes[m], closes.ffill().fillna(0.0)[m], (cash[m] if cash is not None else None)


def _simulate(cfg, opens, closes, marks, cash, decisions: dict[pd.Timestamp, tuple[dict, pd.Timestamp]]):
    """decisions: {decision_date: (weights, first_execution_date)}. Returns an equity Series."""
    pf = Portfolio(cash=cfg.capital, peak_equity=cfg.capital)
    eq_hist, queue = [], []  # [(decision_date, not_before or None, weights)], as in live (D-037, D-039)
    idx = closes.index
    for i, d in enumerate(idx):
        due = [o for o in queue if (o[1] is None and d > o[0]) or (o[1] is not None and d >= o[1])]
        queue = [o for o in queue if all(o is not x for x in due)]
        pending = due[-1][2] if due else None
        step(pf, pending, d, opens.iloc[i].to_dict(),
             marks.iloc[i - 1].to_dict() if i else {}, marks.iloc[i].to_dict(), closes.iloc[i].to_dict(),
             {}, float(cash.iloc[i]) if cash is not None else 0.0, cfg, eq_hist, decide=False)
        if d in decisions:
            w, nb = decisions[d]
            queue.append((d, nb, w))
    return pd.Series(eq_hist, index=idx)


# --------------------------------------------------------------------------- 1. pure-AI shadow
def pure_ai_shadow(events: list[dict], arm: str) -> pd.Series | None:
    sleeve = "etf_trend" if arm.startswith("etf") else "crypto_trend"
    cfg = SLEEVES[sleeve]
    decs = [e["data"] for e in events if e["type"] == "decision" and e["data"]["arm"] == arm]
    timing = {e["data"]["date"]: e["data"]["executes_from"] for e in events
              if e["type"] == "decision_timing" and e["data"]["arm"] == arm}
    if not decs:
        return None
    opens, closes, marks, cash = _prices(cfg, decs[0]["date"])
    decisions = {}
    for x in decs:
        raw = {k: float(v) for k, v in x["signal"].items()}          # the AI's own choice, pre-risk-manager
        hard = apply_risk(raw, cfg, drawdown=0.0, data_ok={a: True for a in raw}).weights  # caps + no leverage only
        nb = timing.get(x["date"])
        decisions[pd.Timestamp(x["date"])] = (hard, pd.Timestamp(nb) if nb else None)
    return _simulate(cfg, opens, closes, marks, cash, decisions)


# --------------------------------------------------------------------------- 2. random baseline
def random_baseline(sleeve: str, start: str, n: int = N_RANDOM) -> pd.DataFrame:
    """Final return and Sharpe for n random-weight portfolios from `start` to the latest data."""
    cfg = SLEEVES[sleeve]
    opens, closes, marks, cash = _prices(cfg, start)
    if len(closes) < 3:
        return pd.DataFrame(columns=["return", "sharpe"])
    rng = np.random.default_rng(SEED)
    k = len(cfg.assets)
    idx = closes.index
    rows = []
    for _ in range(n):
        decisions = {}
        for i, d in enumerate(idx[:-1]):
            if i == 0 or is_rebalance_day(idx, i, "weekly"):
                w = rng.dirichlet(np.ones(k + 1))[:k]               # uniform over assets + cash
                w = np.minimum(w, cfg.max_weight)
                decisions[d] = (dict(zip(cfg.assets, w)), None)
        eq = _simulate(cfg, opens, closes, marks, cash, decisions)
        r = eq.pct_change().dropna()
        sharpe = float(r.mean() / r.std() * np.sqrt(cfg.periods_per_year)) if r.std() > 0 else 0.0
        rows.append({"return": eq.iloc[-1] / eq.iloc[0] - 1, "sharpe": sharpe})
    return pd.DataFrame(rows)


def percentile_rank(baseline: pd.DataFrame, value: float, col: str = "return") -> float:
    """Share of random portfolios this result beat (0-100)."""
    if baseline.empty or not np.isfinite(value):
        return float("nan")
    return float((baseline[col] < value).mean() * 100)


# --------------------------------------------------------------------------- 2b. exposure-matched random baseline
# Report-only (D-041, addendum A3). Separate from the frozen random baseline above, which it does not change.
MATCHED_SEED = 20261214


def _random_matched(rng, target: dict, cap: float) -> dict:
    """Random weights on the same tradable assets with the same total invested exposure.
    Frozen assets (None/NaN in the real target) stay frozen. Caps are respected by water-filling."""
    live = [a for a, v in target.items() if v is not None and np.isfinite(v)]
    out = {a: np.nan for a in target if a not in live}
    expo = float(sum(target[a] for a in live))
    if not live or expo <= 1e-12:
        out.update({a: 0.0 for a in live})
        return out
    expo = min(expo, cap * len(live))
    w = rng.dirichlet(np.ones(len(live))) * expo
    for _ in range(len(live)):  # move any excess over the cap to the uncapped assets
        over = np.maximum(w - cap, 0.0)
        if over.sum() <= 1e-12:
            break
        w = np.minimum(w, cap)
        room = (w < cap - 1e-12)
        w[room] += over.sum() * w[room] / w[room].sum() if w[room].sum() > 0 else over.sum() / room.sum()
    out.update(dict(zip(live, w)))
    return out


def matched_random_baseline(events: list[dict], arm: str, start: str, n: int = N_RANDOM) -> pd.DataFrame | None:
    """n portfolios that trade on the arm's own decision dates and timing, hold the same total
    exposure at every decision, but pick the assets at random. Same costs, caps and band."""
    sleeve = "etf_trend" if arm.startswith("etf") else "crypto_trend"
    cfg = SLEEVES[sleeve]
    decs = [e["data"] for e in events if e["type"] == "decision" and e["data"]["arm"] == arm
            and e["data"]["date"] >= start]
    if not decs:
        return None
    timing = {e["data"]["date"]: e["data"]["executes_from"] for e in events
              if e["type"] == "decision_timing" and e["data"]["arm"] == arm}
    opens, closes, marks, cash = _prices(cfg, start)
    if len(closes) < 3:
        return None
    rng = np.random.default_rng(MATCHED_SEED)
    rows = []
    for _ in range(n):
        decisions = {pd.Timestamp(x["date"]): (_random_matched(rng, x["target"], cfg.max_weight),
                                               pd.Timestamp(timing[x["date"]]) if x["date"] in timing else None)
                     for x in decs}
        eq = _simulate(cfg, opens, closes, marks, cash, decisions)
        rows.append({"return": eq.iloc[-1] / eq.iloc[0] - 1})
    return pd.DataFrame(rows)


def matched_random(events: list[dict], state_dir: Path, start: str) -> dict:
    """For each strategy arm: where its real return ranks among exposure-matched random portfolios."""
    out = {}
    for f in sorted(state_dir.glob("*.json")):
        st = json.loads(f.read_text())
        arm = st["arm"]
        if "_bench" in arm:
            continue
        decs = [e["data"] for e in events if e["type"] == "decision" and e["data"]["arm"] == arm
                and e["data"]["date"] >= start]
        avg_expo = float(np.mean([sum(v for v in x["target"].values() if v is not None) for x in decs])) if decs else 0.0
        if avg_expo < 0.01:
            out[arm] = {"status": "no_exposure", "avg_exposure": avg_expo}
            continue
        base = matched_random_baseline(events, arm, start)
        eq = pd.Series([v for _, v in st["equity"]], index=pd.to_datetime([d for d, _ in st["equity"]]))
        eq = eq[eq.index >= pd.Timestamp(start)]
        # Rank the arm's own decisions replayed through the SAME simulator as the random portfolios,
        # so accounting differences (e.g. dividends lost before D-040) cannot favour either side.
        rp = replay(events, arm, start=start)
        if base is None or base.empty or len(eq) < 2 or rp is None or len(rp) < 2:
            continue
        ret = float(rp.iloc[-1] / rp.iloc[0] - 1)
        out[arm] = {"status": "ok", "return": ret, "live_return": float(eq.iloc[-1] / eq.iloc[0] - 1),
                    "avg_exposure": avg_expo, "n": len(base),
                    "beats_pct_of_matched": percentile_rank(base, ret),
                    "pct": {str(p): float(np.percentile(base["return"], p)) for p in (5, 50, 95)}}
    return out

# --------------------------------------------------------------------------- 3. cost sensitivity
def _cfg_with_cost(cfg: SleeveConfig, per_side: float) -> SleeveConfig:
    return replace(cfg, costs=CostModel(fee=per_side, half_spread=0.0, slippage=0.0,
                                        min_trade_usd=cfg.costs.min_trade_usd))


def replay(events: list[dict], arm: str, per_side: float | None = None, start: str | None = None):
    """Re-run an arm's logged decisions (post-risk targets, same timing) under another cost level.
    With per_side=None it uses the modelled costs and should reproduce the live equity (sanity check)."""
    sleeve = "etf_trend" if arm.startswith("etf") else "crypto_trend"
    cfg = SLEEVES[sleeve]
    if arm.split("_", 1)[1].startswith("bench"):
        return None  # benchmarks barely trade; not informative
    decs = [e["data"] for e in events if e["type"] == "decision" and e["data"]["arm"] == arm]
    if not decs:
        return None
    timing = {e["data"]["date"]: e["data"]["executes_from"] for e in events
              if e["type"] == "decision_timing" and e["data"]["arm"] == arm}
    if per_side is not None:
        cfg = _cfg_with_cost(cfg, per_side)
    opens, closes, marks, cash = _prices(cfg, start or decs[0]["date"])
    decisions = {pd.Timestamp(x["date"]): ({k: (np.nan if v is None else v) for k, v in x["target"].items()},
                                           pd.Timestamp(timing[x["date"]]) if x["date"] in timing else None)
                 for x in decs}
    return _simulate(cfg, opens, closes, marks, cash, decisions)


def cost_sensitivity(events: list[dict]) -> dict:
    out = {}
    arms = sorted({e["data"]["arm"] for e in events if e["type"] == "decision"})
    for arm in arms:
        sleeve = "etf_trend" if arm.startswith("etf") else "crypto_trend"
        rows = {}
        for label, c in COST_SCENARIOS[sleeve].items():
            eq = replay(events, arm, c)
            if eq is None or len(eq) < 2:
                break
            rows[label] = float(eq.iloc[-1] / eq.iloc[0] - 1)
        if rows:
            out[arm] = rows
    return out


# --------------------------------------------------------------------------- 4. buy-the-pros benchmark
def managed_futures(start: str) -> dict:
    """Buy-and-hold return of each managed-futures ETF since `start`, after one ETF-cost purchase."""
    out = {}
    for sym in REPORT_ONLY_ETFS:
        try:
            px = data.load(sym)["close"]
        except data.DataError:
            continue
        px = px[px.index >= pd.Timestamp(start)]
        if len(px) > 1:
            out[sym] = float(px.iloc[-1] / px.iloc[0] * (1 - SLEEVES["etf_trend"].costs.per_side) - 1)
    return out


# --------------------------------------------------------------------------- 5. Canadian mirror (addendum A2)
# Unhedged Canadian-listed funds tracking the same index behave like the US fund
# converted to CAD daily. Category -> example Canadian-listed funds (verify the
# exact fund, its currency hedging and fees before any real trade).
CAD_MAP = {
    "SPY": ("US large companies (S&P 500), unhedged", "e.g. VFV, XUS, ZSP"),
    "IWM": ("US small companies, unhedged", "limited choice; verify"),
    "EFA": ("International developed markets", "e.g. XEF"),
    "EEM": ("Emerging markets", "e.g. XEC, ZEM"),
    "TLT": ("Long-term US Treasuries, unhedged", "verify availability and hedging"),
    "IEF": ("Intermediate US Treasuries, unhedged", "verify availability and hedging"),
    "GLD": ("Gold, unhedged", "verify; several gold-bullion funds exist"),
    "DBC": ("Broad commodities", "no close Canadian equivalent: bought in US$ with currency conversion"),
    "VNQ": ("US real estate (REITs), unhedged", "verify"),
}
CAD_COST = 0.0010        # per side: $0 commission at many Canadian discount brokers + wider CAD spreads
FX_CONVERSION = 0.015    # per side on assets with no Canadian equivalent (typical bank FX spread)
NO_CAD_EQUIV = ("DBC",)


def _cad_prices(cfg: SleeveConfig, start: str):
    opens, closes, marks, cash = _prices(cfg, start)
    fx = data.load("FX_USDCAD").reindex(closes.index.union(data.load("FX_USDCAD").index)).ffill()
    fo, fc = fx["open"].reindex(closes.index), fx["close"].reindex(closes.index)
    return opens.mul(fo, axis=0), closes.mul(fc, axis=0), marks.mul(fc, axis=0), cash


def _simulate_cost_by_asset(cfg, opens, closes, marks, cash, decisions, per_asset_cost: dict) -> tuple:
    """Like _simulate, but each asset can carry its own per-side cost. Returns (equity, costs_paid)."""
    from .engine import execute
    pf = Portfolio(cash=cfg.capital, peak_equity=cfg.capital)
    eq, paid, queue = [], 0.0, []
    idx = closes.index
    for i, d in enumerate(idx):
        due = [o for o in queue if d > o[0]]
        queue = [o for o in queue if all(o is not x for x in due)]
        pending = due[-1][1] if due else None
        if pending is not None:
            for a, c in per_asset_cost.items():   # trade asset groups at their own cost
                sub = {k: v for k, v in pending.items() if per_asset_cost.get(k, CAD_COST) == c and k == a}
                if sub:
                    fills = execute(pf, sub, opens.iloc[i].to_dict(), d, _cfg_with_cost(cfg, c),
                                    ref_prices=marks.iloc[i - 1].to_dict() if i else {})
                    paid += sum(f.cost_usd for f in fills)
        if cash is not None and pf.cash > 0:
            pf.cash *= 1 + float(cash.iloc[i])
        eq.append(pf.equity(marks.iloc[i].to_dict()))
        if d in decisions:
            queue.append((d, decisions[d]))
    return pd.Series(eq, index=idx), paid


def cad_mirror(events: list[dict]) -> dict | None:
    """The ETF Trend Follower's own decisions, held as Canadian-listed equivalents, in CAD."""
    decs = [e["data"] for e in events if e["type"] == "decision" and e["data"]["arm"] == "etf_trend"]
    if not decs:
        return None
    try:
        data.load("FX_USDCAD")
    except data.DataError:
        return None
    cfg = replace(SLEEVES["etf_trend"], capital=5000.0)
    start = decs[0]["date"]
    opens, closes, marks, cash = _cad_prices(cfg, start)
    if len(closes) < 2:
        return None
    decisions = {pd.Timestamp(x["date"]): {k: (np.nan if v is None else v) for k, v in x["target"].items()}
                 for x in decs}
    costs = {a: (CAD_COST + FX_CONVERSION if a in NO_CAD_EQUIV else CAD_COST) for a in cfg.assets}
    eq, paid = _simulate_cost_by_asset(cfg, opens, closes, marks, cash, decisions, costs)
    fx = data.load("FX_USDCAD")["close"]
    fx_move = float(fx[fx.index <= closes.index[-1]].iloc[-1] / fx[fx.index <= closes.index[0]].iloc[-1] - 1)
    # Simple CAD benchmarks: buy & hold S&P 500 (unhedged) and 60/40, converted to CAD.
    bench = {}
    for name, spec in {"Buy & Hold: S&P 500 (CAD)": {"SPY": 1.0},
                       "Buy & Hold: 60/40 (CAD)": {"SPY": 0.6, "AGG": 0.4}}.items():
        bcfg = replace(cfg, assets=tuple(spec), max_weight=1.0, rebalance_band=0.10)
        bo, bc, bm, _ = _cad_prices(bcfg, start)
        beq, _ = _simulate_cost_by_asset(bcfg, bo, bc, bm, None, {bc.index[0]: spec}, {a: CAD_COST for a in spec})
        bench[name] = [[str(d.date()), round(float(v), 2)] for d, v in beq.items()]
    return {"series": [[str(d.date()), round(float(v), 2)] for d, v in eq.items()],
            "return": float(eq.iloc[-1] / eq.iloc[0] - 1), "costs_cad": round(paid, 2),
            "usdcad_change": fx_move, "benchmarks": bench,
            "assumptions": {"per_side_cost": CAD_COST, "fx_conversion_per_side_no_equivalent": FX_CONVERSION,
                            "no_canadian_equivalent": list(NO_CAD_EQUIV)},
            "map": {k: {"category": v[0], "examples": v[1]} for k, v in CAD_MAP.items()}}


def build(ledger_path: Path, state_dir: Path, start: str | None) -> dict:
    """Everything the dashboard/report needs, as plain JSON-able data."""
    events = [json.loads(l) for l in ledger_path.read_text().splitlines() if l.strip()] if ledger_path.exists() else []
    out = {"shadow": {}, "random": {}}
    for arm in ("etf_ai_trader", "crypto_ai_trader"):
        s = pure_ai_shadow(events, arm)
        if s is not None and len(s) > 1:
            out["shadow"][arm] = [[str(d.date()), float(v)] for d, v in s.items()]
    out["costs"] = cost_sensitivity(events)
    try:
        out["cad"] = cad_mirror(events)
    except Exception as exc:  # report-only
        out["cad"] = {"error": f"{type(exc).__name__}: {exc}"}
    if not start:
        return out
    for sleeve in SLEEVES:
        base = random_baseline(sleeve, start)
        if base.empty:
            continue
        ranks = {}
        prefix = sleeve.split("_")[0]
        for f in sorted(state_dir.glob(f"{prefix}_*.json")):
            st = json.loads(f.read_text())
            eq = pd.Series([v for _, v in st["equity"]], index=pd.to_datetime([d for d, _ in st["equity"]]))
            eq = eq[eq.index >= pd.Timestamp(start)]
            if len(eq) < 2:
                continue
            ret = eq.iloc[-1] / eq.iloc[0] - 1
            ranks[st["arm"]] = {"return": float(ret), "beats_pct_of_random": percentile_rank(base, ret)}
        shadow = out["shadow"].get(f"{prefix}_ai_trader")
        if shadow:
            ret = shadow[-1][1] / shadow[0][1] - 1
            ranks[f"{prefix}_ai_trader_pure"] = {"return": ret, "beats_pct_of_random": percentile_rank(base, ret)}
        if sleeve == "etf_trend":
            for sym, ret in managed_futures(start).items():
                ranks[f"mf_{sym}"] = {"return": ret, "beats_pct_of_random": percentile_rank(base, ret)}
        out["random"][sleeve] = {
            "n": len(base), "start": start,
            "pct": {str(p): float(np.percentile(base["return"], p)) for p in (5, 25, 50, 75, 95)},
            "ranks": ranks,
        }
    try:  # report-only, additive (D-041); never alters the outputs above
        out["random_matched"] = matched_random(events, state_dir, start)
    except Exception as exc:
        out["random_matched"] = {"error": f"{type(exc).__name__}: {exc}"}
    return out
