"""Signal Lab engine checks on synthetic prices (no real data, no results)."""
import numpy as np
import pandas as pd
import pytest

pytest.importorskip("sklearn")

from signal_lab import backtest as B  # noqa: E402
from signal_lab.model import random_picks, simple_rule  # noqa: E402


def _market(n_days=700, n_sym=30, seed=1, delist=None):
    rng = np.random.default_rng(seed)
    cal = pd.bdate_range("2009-01-01", periods=n_days)
    syms = [f"S{i:02d}" for i in range(n_sym)]
    close = pd.DataFrame(100 * np.exp(np.cumsum(rng.normal(0.0003, 0.02, (n_days, n_sym)), axis=0)),
                         index=cal, columns=syms)
    opn = close.shift(1) * np.exp(rng.normal(0, 0.005, close.shape))
    opn.iloc[0] = close.iloc[0]
    if delist:
        sym, k = delist
        opn.loc[cal[k]:, sym] = np.nan
        close.loc[cal[k]:, sym] = np.nan
    cash_r = pd.Series(0.0001, index=cal)
    return B.Market(opn, close, cash_r, cal), syms


def _month_ends(cal, last=-80):
    s = pd.Series(cal, index=cal)
    return list(s.groupby([cal.year, cal.month]).max())[:-1][: last // 21 or None]


def _picks(dates, syms, seed=2, k=5):
    rng = np.random.default_rng(seed)
    return {f: list(rng.choice(syms, size=k, replace=False)) for f in dates}


def test_schedule_uses_three_sleeves_and_never_overlaps_within_a_sleeve():
    m, _ = _market()
    sch = B.schedule(_month_ends(m.cal), m.cal)
    assert set(sch.sleeve) == {0, 1, 2}
    assert (sch.exit - sch.entry <= B.F.HOLD).all() and (sch.exit > sch.entry).all()
    for _, g in sch.groupby("sleeve"):
        assert (g.entry.iloc[1:].to_numpy() >= g.exit.iloc[:-1].to_numpy()).all()


@pytest.mark.parametrize("delist", [None, ("S03", 400)])
def test_fast_chain_matches_daily_simulator(delist):
    m, syms = _market(delist=delist)
    dates = _month_ends(m.cal)
    sch = B.schedule(dates, m.cal)
    picks = _picks(dates, syms)
    picks[dates[4]] = []                                  # a month with no picks stays in cash
    sim = B.simulate(picks, sch, m)
    chain = B.chain_return(picks, sch, m, B.chain_factors(m))
    assert sim["equity"].iloc[-1] / B.CAPITAL - 1 == pytest.approx(chain, abs=1e-10)
    assert sim["costs"] == pytest.approx(sim["traded"] * B.COST)


def test_costs_scale_and_flat_prices_lose_exactly_the_costs():
    m, syms = _market()
    m.open.loc[:, :] = 50.0
    m.close.loc[:, :] = 50.0
    m = B.Market(m.open, m.close, pd.Series(0.0, index=m.cal), m.cal)
    dates = _month_ends(m.cal)[:3]                        # one cohort per sleeve
    sch = B.schedule(dates, m.cal)
    r = B.chain_return(_picks(dates, syms), sch, m, B.chain_factors(m))
    assert r == pytest.approx((1 - B.COST) / (1 + B.COST) - 1)


def test_random_picks_match_counts_and_come_from_the_pool():
    feat = pd.DataFrame({"formation": [pd.Timestamp("2010-01-29")] * 6, "symbol": list("ABCDEF"),
                         "n_buyers": [1, 2, 3, 2, 1, 4], "log_dollars": [1.0] * 6})
    f = pd.Timestamp("2010-01-29")
    out = random_picks(feat, {f: 3}, np.random.default_rng(0))
    assert len(out[f]) == 3 and set(out[f]) <= set("ABCDEF")
    assert simple_rule(feat, [f]) == {f: ["F", "C", "B", "D"]}


def test_holdout_refuses_to_run_twice(tmp_path, monkeypatch):
    guard = tmp_path / "HOLDOUT_RUN"
    guard.write_text("done")
    monkeypatch.setattr(B, "GUARD", guard)
    monkeypatch.setattr(B, "RES", tmp_path)
    with pytest.raises(SystemExit, match="once only"):
        B.main("holdout")
