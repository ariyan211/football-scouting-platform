"""Step 1: download player stats for each season in config.SEASONS and combine them by player."""
import pandas as pd
from config import RAW, FPL_BASE, SEASONS, STATS_FILE

ADD_COLS = ["minutes", "goals", "assists", "xg", "xa", "tackles", "cbi", "recoveries", "creativity", "threat"]


def load_season(season: str) -> pd.DataFrame:
    players = pd.read_csv(f"{FPL_BASE}/{season}/players_raw.csv")
    teams = pd.read_csv(f"{FPL_BASE}/{season}/teams.csv")[["id", "name"]]
    teams = teams.rename(columns={"id": "team", "name": "squad"})
    df = players.merge(teams, on="team", how="left")
    return pd.DataFrame({
        "code": df["code"],   # the same player keeps the same code in every season
        "player": (df["first_name"].fillna("") + " " + df["second_name"].fillna("")).str.strip(),
        "squad": df["squad"],
        "position": df["element_type"].map({1: "GK", 2: "DF", 3: "MF", 4: "FW"}),
        "birth_date": pd.to_datetime(df["birth_date"], errors="coerce"),
        "minutes": pd.to_numeric(df["minutes"], errors="coerce"),
        "goals": pd.to_numeric(df["goals_scored"], errors="coerce"),
        "assists": pd.to_numeric(df["assists"], errors="coerce"),
        "xg": pd.to_numeric(df["expected_goals"], errors="coerce"),
        "xa": pd.to_numeric(df["expected_assists"], errors="coerce"),
        "tackles": pd.to_numeric(df["tackles"], errors="coerce"),
        "cbi": pd.to_numeric(df["clearances_blocks_interceptions"], errors="coerce"),
        "recoveries": pd.to_numeric(df["recoveries"], errors="coerce"),
        "creativity": pd.to_numeric(df["creativity"], errors="coerce"),
        "threat": pd.to_numeric(df["threat"], errors="coerce"),
    })


def main():
    frames, used = [], []
    for season in SEASONS:
        try:
            frames.append(load_season(season))
            used.append(season)
        except Exception as e:
            print(f"      Warning: could not load {season} ({e}); continuing without it.")
    if not frames:
        raise SystemExit("No season could be downloaded. Check your internet connection.")

    latest = frames[-1]                       # identity (club, position, birth date) comes from here
    combined = pd.concat(frames)
    totals = combined.groupby("code")[ADD_COLS].sum(min_count=1)   # totals across all seasons
    out = latest.drop(columns=ADD_COLS).merge(totals, left_on="code", right_index=True, how="left")

    season_start = pd.Timestamp(f"{used[-1][:4]}-08-01")
    out["age"] = (season_start - out["birth_date"]).dt.days // 365.25
    out = out.drop(columns=["code", "birth_date"])
    out = out[["player", "squad", "position", "age", "minutes", "goals", "assists", "xg", "xa",
               "tackles", "cbi", "recoveries", "creativity", "threat"]]

    RAW.mkdir(parents=True, exist_ok=True)
    out.to_csv(STATS_FILE, index=False)
    print(f"[1/4] Stats downloaded: {len(out)} players, seasons combined: {' + '.join(used)}")


if __name__ == "__main__":
    main()
