"""Week 4: similar players and a valuation model (value gap).
Used by analyze.py. Needs scikit-learn (listed in requirements.txt)."""
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.model_selection import KFold, cross_val_predict

SIMILAR_N = 5
MODEL_STATS = ["goals_p90", "assists_p90", "xg_p90", "xa_p90", "tackles_p90",
               "cbi_p90", "recoveries_p90", "creativity_p90", "threat_p90"]


def add_similar(df: pd.DataFrame, radar: dict, low_minutes: int = 900) -> pd.DataFrame:
    """For each player: the ids of the 5 players in the same position with the closest profile.
    Closeness = Euclidean distance between the six percentile values (so both playing style and
    level count). Players with few minutes are never suggested, because their numbers are unreliable."""
    similar = {}
    for pos, metrics in radar.items():
        sub = df[df["position"] == pos]
        pool = sub[sub["minutes"] >= low_minutes]
        cols = [f"{m}_pct" for m in metrics]
        A, B = sub[cols].to_numpy(float), pool[cols].to_numpy(float)
        dist = np.sqrt(((A[:, None, :] - B[None, :, :]) ** 2).sum(axis=2))   # targets x candidates
        same = sub.index.to_numpy()[:, None] == pool.index.to_numpy()[None, :]
        dist[same] = np.inf                                                  # never suggest yourself
        order = np.argsort(dist, axis=1)[:, :SIMILAR_N]
        pool_ids = pool.index.to_numpy()
        for target, row in zip(sub.index, order):
            similar[target] = [int(pool_ids[k]) for k in row]
    df["similar"] = [similar.get(i, []) for i in df.index]
    return df


def add_valuation(df: pd.DataFrame):
    """Predict log(market value) from age, minutes, position and per-90 stats.
    Predictions are cross-validated: every player is predicted by a model that never saw him."""
    X = df[["age", "minutes"] + MODEL_STATS].copy()
    X["age"] = X["age"].fillna(X["age"].median())
    X = X.join(pd.get_dummies(df["position"], prefix="pos", dtype=float))
    y = np.log(df["market_value_eur"].clip(lower=1))

    model = GradientBoostingRegressor(n_estimators=250, learning_rate=0.04, max_depth=3,
                                      subsample=0.8, min_samples_leaf=5, random_state=42)
    pred_log = cross_val_predict(model, X, y, cv=KFold(5, shuffle=True, random_state=42))

    actual = df["market_value_eur"].to_numpy(float)
    predicted = np.exp(pred_log)
    df["predicted_value_eur"] = predicted
    df["value_gap_eur"] = predicted - actual           # positive = worth more than the market says
    df["value_ratio"] = predicted / np.maximum(actual, 1)

    ss_res = float(np.sum((y - pred_log) ** 2))
    ss_tot = float(np.sum((y - y.mean()) ** 2))
    pct_err = np.abs(predicted - actual) / np.maximum(actual, 1)
    info = {
        "players": int(len(df)),
        "r2": round(1 - ss_res / ss_tot, 2),
        "typicalErrorPct": int(round(100 * float(np.median(pct_err)))),
        "within50Pct": int(round(100 * float(np.mean(pct_err <= 0.5)))),
    }
    return df, info
