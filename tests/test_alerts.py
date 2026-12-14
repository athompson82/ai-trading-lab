from lab import alerts


def test_alert_conditions(monkeypatch):
    monkeypatch.setattr(alerts, "_crypto_24h", lambda p: -0.12 if p == "BTC-USD" else 0.02)
    monkeypatch.setattr(alerts, "_spy_day", lambda: -0.05)
    monkeypatch.setattr(alerts, "_last_run_age_hours", lambda: 40.0)
    monkeypatch.setattr(alerts, "_last_marks", lambda: {"crypto_trend": {"weights": {"BTC-USD": 0.4}}})
    titles = [t for t, _ in alerts.check()]
    assert any("Bitcoin fell 12%" in t for t in titles)
    assert not any("Ether" in t for t in titles)
    assert any("S&P 500 down 5%" in t for t in titles)
    assert any("overdue" in t for t in titles)
    body = dict(alerts.check())[next(t for t in titles if "Bitcoin" in t)]
    assert "crypto_trend holds 40%" in body and "No action is needed" in body


def test_quiet_market_no_alerts(monkeypatch):
    monkeypatch.setattr(alerts, "_crypto_24h", lambda p: 0.03)
    monkeypatch.setattr(alerts, "_spy_day", lambda: -0.01)
    monkeypatch.setattr(alerts, "_last_run_age_hours", lambda: 5.0)
    assert alerts.check() == []


def test_scored_window_return_starts_at_scored_start():
    """D-044: the scored return is measured from the last value before the scored window."""
    from lab.dashboard import SCORED_START, _stats
    d0 = str(SCORED_START)
    eq = [["2026-12-10", 5200.0], ["2026-12-11", 5000.0], [d0, 5100.0], ["2026-12-15", 5250.0]]
    st = _stats(eq, 252)
    assert abs(st["scored"] - (5250 / 5000 - 1)) < 1e-12
    assert abs(st["ret"] - (5250 / 5000 - 1)) < 1e-12
    assert _stats(eq[:2], 252)["scored"] is None
