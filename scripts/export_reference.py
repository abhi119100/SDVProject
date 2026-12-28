"""Export the repaired season for React and Tableau."""

import argparse
import csv
import json
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data/output/2024-25"
SNAPSHOT = ROOT / "src/data/reference-season.json"


def read_csv(name):
    with (OUTPUT / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def export_tableau_performance(seasons, output=OUTPUT, season_label=None):
    workbook = ET.parse(ROOT / "dashboards/performance-2024-25.twb")
    source = workbook.find("./datasources/datasource")
    connection = source.find(".//connection[@class='textscan']")
    relation = source.find("./connection/relation")
    fields = [column.get("name") for column in relation.findall("./columns/column")]
    # Retain the workbook's field order and add the repaired season identifiers.
    fields += ["Season", "Player_Key", "Stint_Teams", "Traded", "Scheduled_Games", "Availability"]
    csv_name = "tableau_performance.csv"
    with (output / csv_name).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(seasons)

    connection.set("directory", output.as_posix())
    connection.set("filename", csv_name)
    source.remove(source.find("extract"))
    for obj in source.findall(".//object"):
        extract_properties = obj.find("properties[@context='extract']")
        if extract_properties is not None:
            obj.remove(extract_properties)
    for table in source.findall(".//relation[@type='table']"):
        if table.get("name") == "nba_stats_cleaned.csv":
            table.set("name", csv_name)
            table.set("table", "[tableau_performance#csv]")
    for parent_name in source.findall(".//parent-name"):
        if parent_name.text == "[nba_stats_cleaned.csv]":
            parent_name.text = f"[{csv_name}]"
    path = output / "tableau_performance.twb"
    workbook.write(path, encoding="utf-8", xml_declaration=True)
    if season_label:
        # Tableau stores dashboard names in several element and attribute references.
        content = path.read_text(encoding="utf-8")
        content = content.replace("NBA Player Performance Dashboard 2024-25",
                                  f"NBA Player Performance Dashboard {season_label}")
        path.write_text(content, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    report = json.loads((OUTPUT / "audit_summary.json").read_text(encoding="utf-8"))
    seasons = read_csv("player_seasons.csv")
    fields = ["Player_Key", "Player", "Pos", "Stint_Teams", "G", "MP", "PTS", "TRB", "AST", "PER"]
    players = [
        {field: (float(row[field]) if row[field] else None) if field in fields[4:] else row[field]
         for field in fields}
        for row in sorted(seasons, key=lambda row: row["Player"])
    ]
    if len(players) != report["player_seasons"] or len({p["Player_Key"] for p in players}) != len(players):
        raise ValueError("Performance rows do not reconcile with the audit")
    summary = {
        key: report[key] for key in (
            "season", "scheduled_games", "minimum_games", "player_seasons",
            "valuation_eligible", "valuation_excluded", "eligible_traded_players",
            "unmatched_by_direction",
        )
    }
    summary["training_r_squared"] = report["baseline"]["training_r_squared"]
    player_lines = ",\n".join(json.dumps(player, ensure_ascii=False) for player in players)
    payload = '{"summary": ' + json.dumps(summary) + ', "players": [\n' + player_lines + "\n]}\n"
    if args.check:
        if SNAPSHOT.read_text(encoding="utf-8") != payload:
            raise SystemExit("Run python scripts/export_reference.py to refresh the React snapshot.")
    else:
        SNAPSHOT.write_text(payload, encoding="utf-8", newline="\n")
    export_tableau_performance(seasons)


if __name__ == "__main__":
    main()
