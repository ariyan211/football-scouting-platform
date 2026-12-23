"""Run the whole Week 1 pipeline:  python run_all.py"""
import fetch_stats
import fetch_values
import clean
import match

if __name__ == "__main__":
    fetch_stats.main()
    fetch_values.main()
    match.match(clean.clean_stats())
    print("\nDone. Open data/clean/players_clean.csv")
