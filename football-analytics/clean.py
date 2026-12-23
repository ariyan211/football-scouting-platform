"""Step 3: filter by minutes and add per-90 stats."""
import pandas as pd
from config import STATS_FILE, CLEAN, MIN_MINUTES, COUNTING_STATS


def clean_stats() -> pd.DataFrame:
    df = pd.read_csv(STATS_FILE)
    df["minutes"] = pd.to_numeric(df["minutes"], errors="coerce")
    df = df[df["minutes"] >= MIN_MINUTES].dropna(subset=["position"]).copy()
    for c in COUNTING_STATS:
        df[f"{c}_p90"] = pd.to_numeric(df[c], errors="coerce") / (df["minutes"] / 90)
    CLEAN.mkdir(parents=True, exist_ok=True)
    df.to_csv(CLEAN / "stats_clean.csv", index=False)
    print(f"[3/4] Stats cleaned: {len(df)} players with >= {MIN_MINUTES} minutes")
    return df


if __name__ == "__main__":
    clean_stats()
