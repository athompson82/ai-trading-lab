"""Account, tax and currency setup for the pilot (docs/LIVE_PILOT_PLAN.md, D-043). Report-only modelling.

Not tax advice: every number below is an estimate to take to an accountant.
Run:  python -m research.account_setup
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from lab import data, research as lab_research
from lab.config import ETF_SLEEVE, HOLDOUT_START
from lab.engine import run_backtest
from lab.strategies import trend_weights

OUT = Path(__file__).resolve().parent / "results_account"

# ----------------------------------------------------------------- assumptions (inputs, stated in the report)
PILOT_CAD = 5000.0
BANK_FX = 0.015            # per conversion, typical bank spread (same as the CAD mirror)
NORBERT_SPREAD = 0.0005    # DLR / DLR.U bid-ask, both legs together (approx.)
COMMISSIONS = {"commission-free broker": 0.0, "typical bank broker": 9.95}   # C$ per trade
WITHHOLD = 0.15            # US withholding on distributions to Canadian residents
CASH_YIELD = 0.025         # assumed yield of a CAD high-interest savings ETF (input; check the current rate)
MARGINAL = 0.40            # illustrative combined Quebec + federal marginal rate (actual range ~27.5%-53.3%)
INCLUSION = 0.50           # capital gains inclusion rate
SUPERFICIAL_DAYS = 30
US_STOCK_FUNDS = ("SPY", "IWM", "VNQ")   # Canadian-listed equivalents hold US stocks directly -> 15% lost inside
NO_CAD_EQUIV = ("DBC",)                  # bought in US$ in every setup


def trailing_yields(assets) -> pd.Series:
    """Trailing-12-month distributions / latest unadjusted close, from Tiingo (divCash)."""
    end = pd.Timestamp.today().normalize()
    out = {}
    for a in assets:
        rows = data._get(f"https://api.tiingo.com/tiingo/daily/{a}/prices",
                         params={"startDate": str((end - pd.Timedelta(days=380)).date()), "format": "json"},
                         headers={"Authorization": "Token proxy-injected"})
        df = pd.DataFrame(rows)
        df["date"] = pd.to_datetime(df["date"]).dt.tz_localize(None)
        last = df["date"].max()
        div = df.loc[df["date"] > last - pd.Timedelta(days=365), "divCash"].sum()
        out[a] = float(div / df["close"].iloc[-1])
    return pd.Series(out)


def acb_realised(fills: pd.DataFrame) -> pd.DataFrame:
    """Realised gains/losses on sells using Canada's average-cost (ACB) method, plus whether a loss would be
    'superficial' (same fund bought within 30 days before or after the sale). Prices are adjusted, so this
    approximates total-return gains."""
    rows, units, cost = [], {}, {}
    f = fills.sort_values("date")
    buys = f[f["units"] > 0]
    for r in f.itertuples():
        a, q, px = r.asset, r.units, r.fill_price
        if q > 0:
            units[a] = units.get(a, 0.0) + q
            cost[a] = cost.get(a, 0.0) + q * px + r.fee
        elif units.get(a, 0) > 1e-12:
            sold = min(-q, units[a])
            avg = cost[a] / units[a]
            gain = sold * (px - avg) - r.fee
            units[a] -= sold
            cost[a] -= sold * avg
            near = buys[(buys["asset"] == a) & ((buys["date"] - r.date).abs() <= pd.Timedelta(days=SUPERFICIAL_DAYS))
                        & (buys["date"] != r.date)]
            rows.append({"date": r.date, "asset": a, "gain": gain, "superficial": gain < 0 and len(near) > 0})
    return pd.DataFrame(rows)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    cfg = ETF_SLEEVE
    assets = list(cfg.assets)
    opens, closes, cash_r = lab_research.load_prices(cfg)
    bt = run_backtest("trend", opens[assets], closes[assets], trend_weights(closes[assets], cfg), cfg,
                      cash_returns=cash_r, start=HOLDOUT_START)
    years = len(bt.equity) / 252
    w = bt.weights.reindex(columns=assets).fillna(0.0)
    avg_w = w.mean()
    cash_share = float(1 - w.sum(axis=1).mean())
    fills = bt.fills.copy()
    fills["date"] = pd.to_datetime(fills["date"])
    trades_yr = len(fills) / years
    real = acb_realised(fills)
    gains_yr = real.loc[real.gain > 0, "gain"].sum() / years
    losses_yr = -real.loc[real.gain < 0, "gain"].sum() / years
    superficial_yr = -real.loc[real.superficial, "gain"].sum() / years
    us_capital = cfg.capital
    scale = PILOT_CAD / us_capital            # backtest US$ -> share of a C$5,000 account (ratios only)

    usdcad = float(data.load("FX_USDCAD")["close"].dropna().iloc[-1])
    y = trailing_yields(assets)
    dist = avg_w * y                                       # distribution yield contributed by each holding
    dist_total = float(dist.sum())

    # ----------------------------------------------------------------- annual costs per setup (C$)
    def withholding(setup: str) -> float:
        if setup == "RRSP, US-listed funds":
            return 0.0
        if setup == "TFSA, US-listed funds":
            return WITHHOLD * dist_total * PILOT_CAD
        if setup == "Non-registered, US-listed funds":
            return 0.0  # withheld but recoverable as a foreign tax credit (if Canadian tax is payable)
        # Canadian-listed equivalents (any account): lost inside funds holding US stocks; DBC still US-listed
        lost = sum(dist[a] for a in US_STOCK_FUNDS) * WITHHOLD
        dbc = dist[list(NO_CAD_EQUIV)].sum() * WITHHOLD * (0.0 if "RRSP" in setup else 1.0)
        return (lost + dbc) * PILOT_CAD

    def cap_gains_tax(setup: str) -> tuple[float, float]:
        if not setup.startswith("Non-registered"):
            return 0.0, 0.0
        allowed_losses = losses_yr - superficial_yr
        net = max(gains_yr - allowed_losses, 0.0) * scale
        net_if_all_losses = max(gains_yr - losses_yr, 0.0) * scale
        return net * INCLUSION * MARGINAL, net_if_all_losses * INCLUSION * MARGINAL

    dbc_share = float(avg_w[list(NO_CAD_EQUIV)].sum())
    setups = ["RRSP, US-listed funds", "TFSA, US-listed funds", "Non-registered, US-listed funds",
              "TFSA or RRSP, Canadian-listed equivalents"]
    rows = []
    for s in setups:
        us_listed = "US-listed" in s
        fx_bank = 2 * BANK_FX * PILOT_CAD * (1.0 if us_listed else dbc_share)      # in and out, one time
        for broker, comm in COMMISSIONS.items():
            fx_norbert = 2 * NORBERT_SPREAD * PILOT_CAD * (1.0 if us_listed else dbc_share) + 4 * comm
            tax, tax_ideal = cap_gains_tax(s)
            rows.append({
                "setup": s, "broker": broker,
                "one-time FX, bank (C$)": fx_bank,
                "one-time FX, Norbert's Gambit (C$)": fx_norbert,
                "US tax withheld / yr (C$)": withholding(s),
                "commissions / yr (C$)": trades_yr * comm,
                "capital-gains tax / yr (C$)": tax,
                "idle cash: HISA ETF gain / yr (C$)": -cash_share * CASH_YIELD * PILOT_CAD,
            })
    t = pd.DataFrame(rows)
    t["yearly total (C$, Norbert, with HISA)"] = (t["one-time FX, Norbert's Gambit (C$)"] / 3 + t["US tax withheld / yr (C$)"]
                                                 + t["commissions / yr (C$)"] + t["capital-gains tax / yr (C$)"]
                                                 + t["idle cash: HISA ETF gain / yr (C$)"])
    t["% of account / yr"] = t["yearly total (C$, Norbert, with HISA)"] / PILOT_CAD
    t = t.sort_values("yearly total (C$, Norbert, with HISA)")
    t.to_csv(OUT / "setups.csv", index=False)

    hold = pd.DataFrame({"average weight": avg_w, "trailing 12m yield": y, "distribution yield contributed": dist})
    hold.to_csv(OUT / "holdings.csv")

    def fmt(df):
        d = df.copy()
        for c in d.columns:
            if d[c].dtype.kind == "f":
                d[c] = d[c].map(lambda v: f"{v:.2%}" if "%" in c or "yield" in c or "weight" in c else f"{v:,.0f}")
        return d

    L = ["# Account, tax and currency setup: model results", "",
         "Implements the plan in `docs/LIVE_PILOT_PLAN.md` (D-043). **Not tax advice: estimates to take to an "
         "accountant.** Report-only; nothing in the trial changes.", "",
         "## Inputs", "",
         f"- Pilot size C${PILOT_CAD:,.0f}; US$/C$ {usdcad:.4f} (latest Tiingo rate).",
         f"- ETF Trend Follower backtest {bt.equity.index[0].date()} to {bt.equity.index[-1].date()} "
         f"({years:.1f} years, the holdout period): average {1 - cash_share:.0%} invested, "
         f"{cash_share:.0%} cash; {trades_yr:.0f} trades a year.",
         f"- Its average distribution yield: {dist_total:.2%} a year (trailing-12-month distributions from Tiingo).",
         f"- Assumptions: bank FX {BANK_FX:.1%} per conversion; Norbert's Gambit {NORBERT_SPREAD:.2%} spread plus "
         f"2 trades each way; US withholding {WITHHOLD:.0%}; high-interest savings ETF yield {CASH_YIELD:.1%} "
         f"(check the current rate); illustrative marginal tax rate {MARGINAL:.0%} (Quebec combined rates run "
         f"about 27.5%–53.3%); capital-gains inclusion {INCLUSION:.0%}.",
         f"- One-time FX costs are spread over 3 years in the yearly total. A negative number is a gain.", "",
         "## Setups ranked (cheapest first)", "", fmt(t).to_markdown(index=False), "",
         "## Holdings behind the dividend numbers", "", fmt(hold).to_markdown(), "",
         "## Non-registered account: the superficial-loss problem", "",
         f"- Realised gains about US${gains_yr:,.0f}/yr and losses US${losses_yr:,.0f}/yr on a US$5,000 account "
         f"(Canadian average-cost method, adjusted prices).",
         f"- **US${superficial_yr:,.0f}/yr of those losses ({superficial_yr / losses_yr:.0%} of them) would be "
         f"'superficial'**: the weekly system re-buys the same fund within 30 days, so the loss can't be claimed "
         f"then (it is added to the cost base instead and deferred).",
         f"- Fixing this would need a swap rule (sell SPY, buy a similar but not identical S&P 500 fund). That "
         f"changes the strategy, so it is a design question for the pilot, not for the trial.", "",
         ]
    (OUT / "REPORT.md").write_text("\n".join(L))
    print(OUT / "REPORT.md")


if __name__ == "__main__":
    main()
