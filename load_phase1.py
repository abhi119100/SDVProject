"""Load validated Phase 1 exports into PostgreSQL in one transaction."""

import argparse
import csv
import io
import json
import os

import psycopg
from psycopg import sql

from phase1_sources import CAPS, OUTPUT, ROOT

FIELDS = {
    "player_seasons": ("season player_id pos g gs mp pts trb ast per ts_percent usg_percent bpm dbpm ws "
                       "team_count stint_teams scheduled_games availability salary_usd salary_source salary_cap_pct "
                       "minutes_per_game points_per_game start_rate eligible exclusion_reasons playoff_g "
                       "playoff_points_per_game playoff_ts_pct playoff_ts_change_pp nba_player_id"),
    "team_seasons": ("season team_id gp w l off_rating def_rating net_rating payroll_usd payroll_measure "
                     "playoff_games playoff_wins win_pct payroll_cap_ratio payroll_per_win "
                     "players_used top_three_minutes_share"),
    "team_stints": "season player_id team_code g mp pts per ts_percent usg_percent",
    "playoff_players": "season nba_player_id player_id player_name team_code g mp pts trb ast fga fta tov",
}


def read_csv(name):
    with (OUTPUT / f"{name}.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    for row in rows:
        if "team" in row:
            row["team_code"] = row["team"]
    return rows


def copy_table(cursor, table, fields, rows):
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    for row in rows:
        writer.writerow([row[field] for field in fields])
    query = sql.SQL("COPY sdv_phase1.{} ({}) FROM STDIN WITH (FORMAT CSV)").format(
        sql.Identifier(table), sql.SQL(", ").join(map(sql.Identifier, fields)),
    )
    with cursor.copy(query) as copy:
        copy.write(buffer.getvalue())


def load(dsn):
    tables = {name: read_csv(name) for name in FIELDS}
    coverage = json.loads((OUTPUT / "coverage.json").read_text(encoding="utf-8"))
    players = {row["player_id"]: {"player_id": row["player_id"], "player_name": row["player"]}
               for row in tables["player_seasons"]}
    teams = {row["team_id"]: row for row in tables["team_seasons"]}
    with psycopg.connect(dsn) as connection, connection.cursor() as cursor:
        cursor.execute((ROOT / "sql/phase1.sql").read_text(encoding="utf-8"))
        cursor.execute("""TRUNCATE sdv_phase1.playoff_players, sdv_phase1.team_stints,
                          sdv_phase1.player_seasons, sdv_phase1.team_seasons,
                          sdv_phase1.players, sdv_phase1.teams, sdv_phase1.seasons""")
        copy_table(cursor, "seasons", ["season", "salary_cap_usd"],
                   [{"season": year, "salary_cap_usd": cap} for year, cap in CAPS.items()])
        copy_table(cursor, "players", ["player_id", "player_name"], players.values())
        copy_table(cursor, "teams", ["team_id", "team_code", "team_name"], teams.values())
        for name, fields in FIELDS.items():
            copy_table(cursor, name, fields.split(), tables[name])
        cursor.execute("SELECT season, count(*) FROM sdv_phase1.valuation_cohort GROUP BY season ORDER BY season")
        actual = dict(cursor.fetchall())
        expected = {int(year): row["valuation_eligible"] for year, row in coverage.items()}
        if actual != expected:
            raise ValueError(f"PostgreSQL valuation row counts differ from CSV: {actual}")
        print("PostgreSQL eligible valuations by season:", actual)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dsn", default=os.environ.get("SDV_PHASE1_DSN"))
    args = parser.parse_args()
    if not args.dsn:
        parser.error("Set SDV_PHASE1_DSN or pass --dsn for your PostgreSQL database.")
    load(args.dsn)


if __name__ == "__main__":
    main()
