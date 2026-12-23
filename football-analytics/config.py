import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
CLEAN = ROOT / "data" / "clean"

# Seasons to combine, oldest first. The last one is the "current" season: only players registered
# in it are kept, and their club/position come from it. Rates (per 90) are computed over ALL listed
# seasons together, which is a minutes-weighted blend: it stays stable early in a season and
# shifts toward current form as the new season goes on.
# Override without editing code:   set SEASONS=2025-26      (PowerShell: $env:SEASONS="2025-26")
SEASONS = [s.strip() for s in os.environ.get("SEASONS", "2025-26,2026-27").split(",") if s.strip()]
SEASON_LABEL = " + ".join(SEASONS)

MIN_MINUTES = 450           # ~5 full matches; below this per-90 numbers are noisy
FUZZY_CUTOFF = 90           # name-similarity threshold (0-100) for fuzzy matching

# Player stats incl. xG/xA (community dataset built from the official FPL API)
FPL_BASE = "https://raw.githubusercontent.com/vaastav/Fantasy-Premier-League/master/data"

# Transfermarkt-derived market values (dcaribou/transfermarkt-datasets, refreshed weekly)
TM_PLAYERS_URL = "https://pub-e682421888d945d684bcae8890b0ec20.r2.dev/data/players.csv.gz"
TM_PLAYERS_FILE = RAW / "tm_players.csv.gz"

STATS_FILE = RAW / "fpl_stats.csv"
VALUES_FILE = RAW / "market_values.csv"

COUNTING_STATS = ["goals", "assists", "xg", "xa", "tackles", "cbi",
                  "recoveries", "creativity", "threat"]
