"""Week 2: percentiles within position, a performance score, and JSON for the website.
Run after run_all.py:   python analyze.py"""
import json
import shutil
from pathlib import Path
import numpy as np
import pandas as pd
from config import CLEAN, SEASON_LABEL
import enrich

# Radar metrics per position (all per-90). Keep 6 per position so charts look consistent.
RADAR = {
    "FW": ["xg_p90", "goals_p90", "xa_p90", "assists_p90", "threat_p90", "creativity_p90"],
    "MF": ["xa_p90", "creativity_p90", "xg_p90", "assists_p90", "tackles_p90", "recoveries_p90"],
    "DF": ["cbi_p90", "tackles_p90", "recoveries_p90", "xa_p90", "creativity_p90", "threat_p90"],
}
LABELS = {
    "xg_p90": "Expected goals", "goals_p90": "Goals", "xa_p90": "Expected assists",
    "assists_p90": "Assists", "threat_p90": "Attacking threat", "creativity_p90": "Creativity",
    "tackles_p90": "Tackles", "recoveries_p90": "Ball recoveries",
    "cbi_p90": "Clearances/blocks/interceptions",
}
LOW_MINUTES = 900  # flag players with less than ~10 full matches


def main():
    df = pd.read_csv(CLEAN / "players_clean.csv")
    n_all = len(df)
    # Goalkeepers need keeper-specific stats (saves, clean sheets); they are added in a later step.
    df = df[df["position"].isin(RADAR)].reset_index(drop=True)
    print(f"Outfield players: {len(df)} (excluded {n_all - len(df)} goalkeepers for now)")

    # percentile of each metric within the player's own position (0-100)
    for pos, metrics in RADAR.items():
        idx = df["position"] == pos
        for m in metrics:
            df.loc[idx, f"{m}_pct"] = df.loc[idx, m].rank(pct=True) * 100
        df.loc[idx, "performance_score"] = df.loc[idx, [f"{m}_pct" for m in metrics]].mean(axis=1)

    df["low_minutes"] = df["minutes"] < LOW_MINUTES
    df = enrich.add_similar(df, RADAR, LOW_MINUTES)
    df, model_info = enrich.add_valuation(df)
    print(f"\nValuation model (5-fold cross-validated, {model_info['players']} players): "
          f"typical error {model_info['typicalErrorPct']}%, "
          f"{model_info['within50Pct']}% of players within 50%, R-squared {model_info['r2']}")
    df.drop(columns=["similar"]).to_csv(CLEAN / "players_percentiles.csv", index=False)

    # ---- sanity checks: do the rankings look right to a football fan? ----
    print("\nTop 5 performance score by position (check these look sensible):")
    for pos in RADAR:
        top = df[df.position == pos].nlargest(5, "performance_score")
        for _, r in top.iterrows():
            print(f"  {pos}  {r.player:<28} {r.squad:<14} score {r.performance_score:5.1f}  "
                  f"value EUR {r.market_value_eur/1e6:6.1f}m  age {int(r.age)}")
        print()

    reliable = df[~df["low_minutes"]]
    for title, rows in (("Most undervalued (model estimate above market value)", reliable.nlargest(5, "value_ratio")),
                        ("Most overvalued (model estimate below market value)", reliable.nsmallest(5, "value_ratio"))):
        print(title + ":")
        for _, r in rows.iterrows():
            print(f"  {r.player:<30} {r.squad:<14} market EUR {r.market_value_eur/1e6:6.1f}m   model EUR {r.predicted_value_eur/1e6:6.1f}m")
        print()

    # how strongly do score and age relate to market value? (Spearman = rank correlation)
    lv = np.log(df["market_value_eur"].clip(lower=1))
    def spearman(a, b):
        return a.rank().corr(b.rank())
    print("Spearman correlation with log(market value):")
    print(f"  performance_score: {spearman(df['performance_score'], lv):+.2f}")
    print(f"  age:               {spearman(df['age'], lv):+.2f}")
    print(f"  minutes:           {spearman(df['minutes'], lv):+.2f}")

    # ---- JSON for the website (radar-ready) ----
    players = []
    for i, r in df.iterrows():
        metrics = RADAR[r["position"]]
        players.append({
            "id": int(i),
            "player": r["player"], "squad": r["squad"], "position": r["position"],
            "age": int(r["age"]) if pd.notna(r["age"]) else None,
            "minutes": int(r["minutes"]),
            "marketValueEur": float(r["market_value_eur"]),
            "performanceScore": round(float(r["performance_score"]), 1),
            "lowMinutes": bool(r["low_minutes"]),
            "predictedValueEur": round(float(r["predicted_value_eur"])),
            "valueGapEur": round(float(r["value_gap_eur"])),
            "valueRatio": round(float(r["value_ratio"]), 2),
            "similar": [int(i) for i in r["similar"]],
            "radar": [{"metric": m, "label": LABELS[m],
                       "per90": round(float(r[m]), 3),
                       "percentile": round(float(r[f"{m}_pct"]), 1)} for m in metrics],
        })
    with open(CLEAN / "players.json", "w", encoding="utf-8") as f:
        json.dump({"season": SEASON_LABEL, "model": model_info, "players": players}, f, ensure_ascii=False)
    web_public = Path(__file__).resolve().parent / "web" / "public"
    web_public.mkdir(parents=True, exist_ok=True)
    shutil.copy(CLEAN / "players.json", web_public / "players.json")
    print(f"\nSaved: data/clean/players_percentiles.csv and data/clean/players.json ({len(players)} players)")
    print("Copied players.json to web/public/ for the website")


if __name__ == "__main__":
    main()
