"""Crowd Mood (D-049): parsers and test mechanics on synthetic data. No network."""
import json

import numpy as np
import pandas as pd

from crowd_mood import backtest, forward, snapshot, sources


def test_parsers():
    f = sources.parse_fng({"data": [{"value": "20", "timestamp": "1700006400"}, {"value": "80", "timestamp": "1699920000"}]})
    assert list(f.values) == [80.0, 20.0] and f.index.is_monotonic_increasing
    v = sources.parse_pageviews({"items": [{"timestamp": "2020010100", "views": 5}, {"timestamp": "2020010200", "views": 7}]})
    assert v.sum() == 12 and str(v.index[0].date()) == "2020-01-01"
    a = sources.parse_apewisdom({"results": [{"rank": 1, "ticker": "gme", "name": "GameStop", "mentions": "120",
                                              "mentions_24h_ago": "40", "rank_24h_ago": "3", "upvotes": "900"}]})
    assert a[0]["ticker"] == "GME" and a[0]["mentions"] == 120 and a[0]["mentions_24h_ago"] == 40
    pm = sources.parse_polymarket([{"title": "Fed decision in March?", "slug": "fed-march", "markets": [
        {"question": "Fed cuts 25bps?", "outcomes": '["Yes","No"]', "outcomePrices": '["0.31","0.69"]', "volume24hr": "1000"}]},
        {"title": "Who wins the Oscar?", "markets": []}])
    assert len(pm) == 1 and pm[0]["yes"] == 0.31
    assert snapshot.label(20) == "Extreme fear" and snapshot.label(80) == "Extreme greed"


def test_a1_detects_a_planted_contrarian_effect():
    idx = pd.date_range("2017-12-01", "2023-01-31")
    rng = np.random.default_rng(0)
    regimes = np.repeat(rng.choice([15.0, 85.0], 200), rng.integers(5, 40, 200))[: len(idx)]  # irregular, not periodic
    fng = pd.Series(regimes, index=idx)
    drift = np.where(fng.values <= 25, 0.004, -0.004)  # fear followed by gains
    close = pd.Series(100 * np.exp(np.cumsum(np.roll(drift, 0) + rng.normal(0, 0.001, len(idx)))), index=idx)
    r = backtest.a1(fng, close)
    assert r["difference"] > 0 and r["p"] < 0.05


def test_b_events_quiet_period_and_entry_after_spike():
    days = pd.bdate_range("2016-01-01", "2016-06-30")
    v = pd.Series(100.0, index=pd.date_range("2015-11-01", "2016-06-30"))
    v.loc["2016-03-04"] = 1000  # Friday
    v.loc["2016-03-10"] = 1000  # within 20 trading days: ignored
    ev = backtest.b_events(backtest.spikes(v), days)
    assert [str(e.date()) for e in ev] == ["2016-03-07"]


def test_forward_cohort_return_and_readout(tmp_path, monkeypatch):
    days = pd.bdate_range("2027-01-04", periods=40)
    def frame(o, c):
        return pd.DataFrame({"open": o, "close": c}, index=days)
    px = {"SPY": frame(100.0, 100.0)}
    for i in range(6):
        px[f"T{i}"] = frame(10.0, 9.0)  # every stock -10% open-to-close vs flat SPY
    r = forward.cohort_return("2027-01-03", [f"T{i}" for i in range(6)], px, 1)
    assert abs(r - (-0.1)) < 1e-12
    assert forward.cohort_return("2027-01-03", ["T0"], px, 1) is None  # needs at least 5 names
    x = np.full(50, -0.02) + np.random.default_rng(1).normal(0, 0.005, 50)
    assert forward.newey_west_t(x) < -1.96


def test_snapshot_keeps_first_of_day(tmp_path, monkeypatch):
    monkeypatch.setattr(snapshot, "SNAP", tmp_path / "s"); monkeypatch.setattr(snapshot, "HERE", tmp_path)
    p = snapshot.save({"date": "2027-01-01", "x": 1}); snapshot.save({"date": "2027-01-01", "x": 2})
    assert json.loads(p.read_text())["x"] == 1


def test_cohort_skips_index_funds_and_merges_alphabet():
    rows = [{"ticker": t} for t in ["SPY", "MU", "NVDA", "GOOGL", "QQQ", "GOOG", "XRX"]]
    assert forward.companies(rows) == ["MU", "NVDA", "GOOGL", "XRX"]
