"""Step 4: attach market values to players (exact -> fuzzy within club -> unique name)."""
import re
import unicodedata
import pandas as pd
from rapidfuzz import process, fuzz
from config import VALUES_FILE, CLEAN, FUZZY_CUTOFF
from club_aliases import CLUB_ALIASES

CLUB_NOISE = {"fc", "afc", "football", "club"}


def norm(text) -> str:
    text = str(text).replace("'", "").replace("\u2019", "")
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z ]", " ", text.lower())).strip()


def norm_club(text) -> str:
    n = " ".join(t for t in norm(text).split() if t not in CLUB_NOISE)
    return CLUB_ALIASES.get(n, n)


def match(stats: pd.DataFrame) -> pd.DataFrame:
    values = pd.read_csv(VALUES_FILE)
    stats = stats.copy()
    stats["pkey"], stats["ckey"] = stats["player"].map(norm), stats["squad"].map(norm_club)
    values["pkey"], values["ckey"] = values["player"].map(norm), values["club"].map(norm_club)
    values = (values.sort_values("market_value_eur", ascending=False)
                    .drop_duplicates(["pkey", "ckey"]))

    # 1) exact: same name + same club
    merged = stats.merge(values[["pkey", "ckey", "market_value_eur"]],
                         on=["pkey", "ckey"], how="left")
    merged["match_type"] = merged["market_value_eur"].notna().map({True: "exact", False: None})

    # 2) fuzzy name, restricted to the same club
    by_club = {c: g for c, g in values.groupby("ckey")}
    for i in merged.index[merged["market_value_eur"].isna()]:
        pool = by_club.get(merged.at[i, "ckey"])
        if pool is None:
            continue
        hit = process.extractOne(merged.at[i, "pkey"], pool["pkey"].tolist(),
                                 scorer=fuzz.token_set_ratio)
        if hit and hit[1] >= FUZZY_CUTOFF:
            merged.at[i, "market_value_eur"] = pool[pool["pkey"] == hit[0]].iloc[0]["market_value_eur"]
            merged.at[i, "match_type"] = "fuzzy"

    # 3) exact name anywhere, only if that name is unique (covers players who changed club)
    counts = values.groupby("pkey").size()
    unique = values[values["pkey"].map(counts) == 1].set_index("pkey")["market_value_eur"]
    for i in merged.index[merged["market_value_eur"].isna()]:
        k = merged.at[i, "pkey"]
        if k in unique.index:
            merged.at[i, "market_value_eur"] = unique[k]
            merged.at[i, "match_type"] = "name_only"

    ok = merged["market_value_eur"].notna()
    merged[ok].drop(columns=["pkey", "ckey"]).to_csv(CLEAN / "players_clean.csv", index=False)
    merged[~ok][["player", "squad", "position", "age", "minutes"]].to_csv(
        CLEAN / "unmatched_for_review.csv", index=False)
    types = merged["match_type"].value_counts().to_dict()
    print(f"[4/4] Matched {ok.sum()}/{len(merged)} ({ok.mean():.1%})  {types}")
    print("      Results: data/clean/players_clean.csv")
    print("      To review: data/clean/unmatched_for_review.csv")
    return merged


if __name__ == "__main__":
    from clean import clean_stats
    match(clean_stats())
