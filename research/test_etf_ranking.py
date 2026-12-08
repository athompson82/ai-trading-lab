"""Checks for research/etf_ranking.py: no future data in signals; windows non-overlapping."""
import pandas as pd

from lab import data
from research import etf_ranking as er


def test_signals_use_no_future_data():
    closes = data.panel(er.UNIVERSE, "close")
    full = er.signals(closes)
    for cut in (len(closes) // 2, len(closes) - 40):
        part = er.signals(closes.iloc[:cut])
        for k in full:
            pd.testing.assert_frame_equal(part[k], full[k].iloc[:cut], check_freq=False)


def test_windows_non_overlapping_and_20_days():
    closes = data.panel(er.UNIVERSE, "close")
    t0, wins, _ = er.windows(closes, er.signals(closes))
    starts = [i for i, _, _ in wins]
    assert all(b - a >= er.H for a, b in zip(starts, starts[1:]))
    assert all((b - a) % er.H == 0 for a, b in zip(starts, starts[1:]))
    assert wins[0][1] >= t0
