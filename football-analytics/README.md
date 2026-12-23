# Football Scouting & Valuation Platform (Premier League)

A website that shows, for every Premier League player: how good he is compared with players in the same
position (percentile radar chart), which players are similar to him, and whether his Transfermarkt market value
looks high or low compared with what a model predicts from his performance.

Data (downloaded automatically):
- Player stats incl. xG / xA: the community dataset built from the official Fantasy Premier League data
  (github.com/vaastav/Fantasy-Premier-League). Two seasons are combined (2025-26 + the current 2026-27 season).
- Market values: the dcaribou/transfermarkt-datasets project (Transfermarkt-derived, updated weekly).
Check each source's licence and credit them if you publish the site.

FBref is not used: it removed its xG / advanced stats in January 2026.

## Setup (Windows, VS Code)
1. Install Python (python.org, tick "Add python.exe to PATH") and Node.js LTS (nodejs.org). Reopen VS Code.
2. Open the folder that contains `run_all.py`. Open a terminal (Ctrl+`). Once only:
   `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`
3. `py -m venv .venv`
4. `.venv\Scripts\activate`          (the prompt now starts with (.venv))
5. `python -m pip install -r requirements.txt`      (installs pandas, rapidfuzz, scikit-learn)

## Run the data pipeline
    python run_all.py
    python analyze.py

`run_all.py` prints 4 numbered steps (the last shows how many players were matched to a market value; 90%+ is
the goal). `analyze.py` prints top players per position, the valuation model's accuracy, and the most
undervalued / overvalued players, then writes `data/clean/players.json` and copies it to `web/public/`.

If the market value download fails, the script prints a link: open it in a browser, save the file as
`data/raw/tm_players.csv.gz` (do not unzip), and run `python run_all.py` again.

## Run the website
    cd web
    npm install
    npm run dev
Open the address it prints (usually http://localhost:5173). Stop with Ctrl+C.

Features: search, position / club / age filters, sorting, "Value check" filter (undervalued / overvalued),
radar-chart profile, value check (market value vs model estimate), five similar players you can click through.

## Which seasons? (live mode)
`config.py` combines the seasons in `SEASONS` (default `2025-26,2026-27`). Per-90 rates are computed over both
seasons together, i.e. weighted by minutes, so early in a season a player's profile is still stable, and it
moves toward current form as matches are played. Only players registered in the latest season are kept.
To use a single season:  PowerShell  `$env:SEASONS="2025-26"`  then run the two commands again.

## What each file does
- `config.py`        seasons, minimum minutes, URLs, file paths
- `fetch_stats.py`   downloads and combines player stats
- `fetch_values.py`  downloads and tidies market values
- `clean.py`         keeps players with 450+ minutes, adds per-90 columns
- `match.py`         joins stats and values (exact, fuzzy within club, unique name)
- `run_all.py`       runs the four steps above
- `analyze.py`       percentiles, performance score, JSON for the website
- `enrich.py`        similar players (5 closest in the same position) and the valuation model
- `web/`             the React + Vite website
- `.github/workflows/refresh.yml`   daily automatic refresh (see below)

## How the valuation model works
Gradient boosting predicts log(market value) from age, minutes, position and per-90 stats. Predictions are
5-fold cross-validated, so every player is predicted by a model that never saw him. The website shows the model's
typical error; a player is labelled "undervalued" only if the estimate is at least 50% above his market value,
"overvalued" if at least a third below. The model cannot see injuries, contract length, hype or potential.

## Deploy and automate (free)
1. Put this folder on GitHub as a repository.
2. Vercel (vercel.com): Add New > Project > import the repository.
   Root Directory: `web`   Framework: Vite   Build command: `npm run build`   Output directory: `dist`.
   `web/public/players.json` must be committed (run `python analyze.py` and commit it before the first deploy).
3. GitHub: Settings > Actions > General > Workflow permissions > "Read and write permissions".
   The workflow in `.github/workflows/refresh.yml` then refreshes `players.json` daily (or press "Run workflow"
   in the Actions tab). Vercel redeploys when the file changes.
The workflow and the Vercel steps could not be run from the build environment, so test them once and check
the Actions tab for errors.

## Limitations
Stats come from Fantasy Premier League data (no progressive passes etc.); positions are the game's positions;
the performance score weights six metrics equally; goalkeepers are excluded; name matching is imperfect
(see `data/clean/unmatched_for_review.csv`); market values are the latest values.
