"""Export the archived 200-player salary and PER sample for the site's value map."""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/archive/nba_stats_salaries_merged_with_pvi.csv"
SNAPSHOT = ROOT / "src/data/value-map.json"


def main():
    with SOURCE.open(encoding="utf-8", newline="") as stream:
        rows = [{
            "name": row["Player"], "team": row["Team"], "pos": row["Pos"],
            "salary": round(float(row["Salary_Millions"]), 2), "per": float(row["PER"]),
            "expected": round(float(row["Expected_PER"]), 1),
            "surplus": round(float(row["Efficiency_Surplus"]), 2),
        } for row in csv.DictReader(stream)]
    rows.sort(key=lambda row: -row["surplus"])
    SNAPSHOT.write_text("[\n" + ",\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n]\n",
                        encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
