"""Step 2: download Transfermarkt market values and keep one row per recent player."""
import shutil
import urllib.request
import pandas as pd
from config import RAW, TM_PLAYERS_URL, TM_PLAYERS_FILE, VALUES_FILE, SEASONS

MANUAL_HELP = f"""
Could not download the market value file automatically.
Do this instead:
  1. Open this link in your browser (it downloads a file):
     {TM_PLAYERS_URL}
  2. Save the file as:  data/raw/tm_players.csv.gz   (do not unzip it)
  3. Run  python run_all.py  again.
"""


def pick(df, options):
    for c in options:
        if c in df.columns:
            return c
    return None


def download():
    RAW.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(TM_PLAYERS_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as r, open(TM_PLAYERS_FILE, "wb") as f:
        shutil.copyfileobj(r, f)


def main():
    if not TM_PLAYERS_FILE.exists():
        try:
            download()
        except Exception as e:
            raise SystemExit(f"Download error: {e}\n{MANUAL_HELP}")

    try:
        df = pd.read_csv(TM_PLAYERS_FILE)
    except Exception as e:
        TM_PLAYERS_FILE.unlink(missing_ok=True)
        raise SystemExit(f"The downloaded file is not valid ({e}).\n{MANUAL_HELP}")

    name_c = pick(df, ["name", "player_name"])
    club_c = pick(df, ["current_club_name", "club_name"])
    val_c = pick(df, ["market_value_in_eur", "market_value_eur"])
    if not (name_c and club_c and val_c):
        raise SystemExit(f"Unexpected columns in market value file: {list(df.columns)}")

    dob_c = pick(df, ["date_of_birth"])
    last_c = pick(df, ["last_season"])

    out = pd.DataFrame({
        "player": df[name_c],
        "club": df[club_c],
        "market_value_eur": pd.to_numeric(df[val_c], errors="coerce"),
    })
    if dob_c:
        out["birth_year"] = pd.to_datetime(df[dob_c], errors="coerce").dt.year
    if last_c:  # keep players who were active in the baseline season or later
        out = out[pd.to_numeric(df[last_c], errors="coerce") >= int(SEASONS[0][:4])]
    out = out.dropna(subset=["player", "market_value_eur"])
    out.to_csv(VALUES_FILE, index=False)
    print(f"[2/4] Market values ready: {len(out)} recent players")


if __name__ == "__main__":
    main()
