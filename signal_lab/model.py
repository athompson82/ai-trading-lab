"""Learning model M (pre-registration §6): walk-forward HistGradientBoostingRegressor, retrained from scratch
each formation month on rows whose label window ended before that month. Settings are fixed; the model never
changes its own features, settings, label or schedule."""
from __future__ import annotations

import hashlib
import pickle

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from .features import FEATURES

PARAMS = dict(max_iter=200, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=50, l2_regularization=1.0,
              random_state=20261215)
FIRST_PICK = pd.Timestamp("2009-01-01")
TOP = 20


def walk_forward(feat: pd.DataFrame, dates) -> tuple[dict, pd.DataFrame]:
    """Returns {formation: [symbols]} and a log of every retraining (date, rows, model hash, picks)."""
    picks, log = {}, []
    for f in dates:
        if f < FIRST_PICK:
            continue
        pool = feat[feat.formation == f]
        train = feat[(feat.label_end < f) & feat.label.notna()]       # outcomes known before f only
        if pool.empty or len(train) < 2 * PARAMS["min_samples_leaf"]:
            picks[f] = []
            log.append({"formation": f, "train_rows": len(train), "model_sha256": "", "picks": ""})
            continue
        m = HistGradientBoostingRegressor(**PARAMS).fit(train[FEATURES], train["label"])
        pred = m.predict(pool[FEATURES])
        order = pool.assign(pred=pred).sort_values(["pred", "symbol"], ascending=[False, True])
        picks[f] = list(order.symbol.head(TOP))
        log.append({"formation": f, "train_rows": len(train),
                    "model_sha256": hashlib.sha256(pickle.dumps(m)).hexdigest()[:16], "picks": " ".join(picks[f])})
    return picks, pd.DataFrame(log)


def simple_rule(feat: pd.DataFrame, dates, min_buyers: int = 2, top: int = TOP) -> dict:
    """S: at least 2 distinct buyers in 30 days; rank by buyers, then dollars, then ticker."""
    out = {}
    for f in dates:
        if f < FIRST_PICK:
            continue
        p = feat[(feat.formation == f) & (feat.n_buyers >= min_buyers)]
        p = p.sort_values(["n_buyers", "log_dollars", "symbol"], ascending=[False, False, True])
        out[f] = list(p.symbol.head(top))
    return out


def random_picks(feat: pd.DataFrame, counts: dict, rng: np.random.Generator) -> dict:
    """R: same number of picks per month as the system it is compared with, drawn from the >=1-buyer pool."""
    out = {}
    for f, k in counts.items():
        pool = sorted(feat.loc[feat.formation == f, "symbol"])
        out[f] = list(rng.choice(pool, size=min(k, len(pool)), replace=False)) if k and pool else []
    return out
