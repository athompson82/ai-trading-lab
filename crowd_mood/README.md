# Crowd Mood watcher (D-049)

Report-only research: does public crowd mood (crypto Fear & Greed, Wikipedia attention, forum hype) say anything
useful about what prices do next? It never trades and never touches the main trial.

- `PREREGISTRATION.md`: the rules, committed before any data was looked at.
- `snapshots/`: one file per night (forum top 10s, Fear & Greed, Wikipedia views for Bitcoin/Ether, macro odds).
- `results/DEVELOPMENT.md`: historical tests A and B (development periods only).
- `results/forward.json`: forward test C, updated nightly.

Run by `.github/workflows/crowd-mood.yml` on `main` (it checks out this branch). Price files stay in the Actions cache.
Sources: alternative.me Crypto Fear & Greed Index, Wikimedia pageviews, ApeWisdom, Polymarket; prices from Coinbase and Tiingo.
