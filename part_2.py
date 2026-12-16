"""Rebuild the 2024–25 player-season valuation and its coverage audit."""

import argparse
import csv
import hashlib
import io
import json
import math
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from urllib.request import Request, urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
SEASON = "2024-25"
GAMES = 82
MIN_GAMES = math.ceil(GAMES * 0.60)
AGGREGATE = re.compile(r"TOT|[2-9]TM")
TEAM_ALIASES = {"PHO": "PHX", "GS": "GSW", "NO": "NOP", "NY": "NYK", "SA": "SAS",
                "BRK": "BKN", "CHO": "CHA"}
SOURCES = {
    "stats": ("nba-player-stats-2024-25-per-game", {
        "NBA Player Stats_2024-25_2.csv": ("per_game.csv", "422e9c64e2363f66bb8b49b3e682dc14a195bd0df1807283620c81b1a04367b5"),
        "NBA Player Stats_2024-25_Total.csv": ("totals.csv", "06710cd8a29e488939d58cd177b27df028928c90275bbe302dc401a93b821aae"),
        "NBA Player Advanced Stats_2024-25.csv": ("advanced.csv", "82703e430df02f0a0a91307de21536e6cd193c60f6bd712c83eb6ec226fd45f9"),
    }),
    "salary": ("nba-player-salaries-2024-25", {
        "NBA Player Salaries_2024-25_1.csv": ("salary.csv", "b805c98ab37f67d800a395c24675b8281a6765e85666c2ef5455b38724890456"),
    }),
}


def verify(data, expected, name):
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Source checksum mismatch: {name}")
    return data


def fetch(raw, archives=None):
    """Recover the pinned public snapshots, optionally from downloaded ZIPs."""
    raw.mkdir(parents=True, exist_ok=True)
    for group, (slug, files) in SOURCES.items():
        if archives is not None:
            data = (archives / f"sdv-kaggle-{group}.zip").read_bytes()
        else:
            url = f"https://www.kaggle.com/api/v1/datasets/download/ratin21/{slug}"
            with urlopen(Request(url, headers={"User-Agent": "ProjectSDV/1.0"}), timeout=30) as response:
                data = response.read()
        with ZipFile(io.BytesIO(data)) as archive:
            for member, (name, digest) in files.items():
                (raw / name).write_bytes(verify(archive.read(member), digest, name))


def read_sources(raw):
    return {
        name: list(csv.DictReader(io.StringIO(verify(
            (raw / name).read_bytes(), digest, name,
        ).decode("utf-8-sig"), newline="")))
        for _, files in SOURCES.values() for name, digest in files.values()
    }


def player_key(name):
    # Snapshot join key only: the sources do not provide durable player IDs.
    key = "".join(c for c in unicodedata.normalize("NFKD", name).casefold() if c.isalnum())
    if not key:
        raise ValueError("Empty player identity")
    return key


def team_code(code):
    return TEAM_ALIASES.get(code.strip().upper(), code.strip().upper())


def group_players(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[player_key(row["Player"])].append(row)
    for key, group in groups.items():
        if len({r["Player"] for r in group}) != 1:
            raise ValueError(f"Multiple names normalize to {key}; resolve identity explicitly")
    return groups


def records_by_team(rows):
    result = {}
    for row in rows:
        key = (player_key(row["Player"]), team_code(row["Team"]))
        if key in result:
            raise ValueError(f"Duplicate performance record: {key}")
        result[key] = row
    return result


def season_record(rows):
    totals = [r for r in rows if AGGREGATE.fullmatch(r["Team"])]
    if len(rows) == 1 and not totals:
        return rows[0]
    if len(totals) != 1 or sum(int(r["G"]) for r in rows if r not in totals) != int(totals[0]["G"]):
        raise ValueError(f"Cannot reconcile season and stint games: {rows[0]['Player']}")
    return totals[0]


def advanced_season(candidates, total, expected_rows):
    # The pinned provider export lists the season row first within each player.
    # Independently check its TS% against the totals file before using any metrics.
    if len(candidates) != expected_rows:
        raise ValueError(f"Advanced row count mismatch: {total['Player']}")
    row = candidates[0]
    attempts = int(total["FGA"]) + 0.44 * int(total["FTA"])
    ts = int(total["PTS"]) / (2 * attempts) if attempts else None
    recorded = float(row["TS%"]) if row["TS%"] else None
    if (ts is None) != (recorded is None) or (
        ts is not None and abs(ts - recorded) > 0.000501
    ):
        raise ValueError(f"Season advanced row fails TS% reconciliation: {total['Player']}")
    return row


def salary_value(raw):
    cleaned = raw.strip().removeprefix("$").replace(",", "")
    if not re.fullmatch(r"[0-9]+", cleaned) or int(cleaned) <= 0:
        raise ValueError(f"Invalid salary: {raw!r}")
    return int(cleaned)


def build(sources):
    per_game = sources["per_game.csv"]
    stats = group_players(per_game)
    advanced = group_players(sources["advanced.csv"])
    salaries = group_players(sources["salary.csv"])
    totals = records_by_team(sources["totals.csv"])
    if set(records_by_team(per_game)) != set(totals) or set(stats) != set(advanced):
        raise ValueError("Performance source identities or team rows do not reconcile")

    season, stints, salary_source, unmatched, excluded = [], [], [], [], []
    reasons = Counter()
    for key, rows in sorted(salaries.items()):
        for row in rows:
            salary_source.append({"Season": SEASON, "Player_Key": key, "Player": row["Player"],
                                  "Source_Team": team_code(row["Team"]),
                                  "Salary_USD": salary_value(row["Salary"])})
        if key not in stats:
            unmatched.append({"Player_Key": key, "Player": rows[0]["Player"],
                              "Direction": "salary_without_stats", "Source_Rows": len(rows)})

    for key, rows in sorted(stats.items()):
        row = season_record(rows)
        total = totals[key, team_code(row["Team"])]
        if any(r["G"] != totals[key, team_code(r["Team"])]["G"] for r in rows):
            raise ValueError(f"Games mismatch with totals file for {row['Player']}")
        metrics = advanced_season(advanced[key], total, len(rows))
        team_rows = [r for r in rows if not AGGREGATE.fullmatch(r["Team"])]
        for stint in team_rows:
            stints.append({"Season": SEASON, "Player_Key": key,
                           **stint, "Team": team_code(stint["Team"])})
        salary_rows = salaries.get(key, [])
        amounts = {salary_value(s["Salary"]) for s in salary_rows}
        salary = next(iter(amounts)) if len(amounts) == 1 else None
        games = int(row["G"])
        if not 0 <= games <= GAMES:
            raise ValueError(f"Out-of-range availability for {row['Player']}: {games}")
        why = []
        if games < MIN_GAMES:
            why.append("below_60_percent_availability")
        if not salary_rows:
            why.append("missing_salary")
            unmatched.append({"Player_Key": key, "Player": row["Player"],
                              "Direction": "stats_without_salary", "Source_Rows": len(rows)})
        elif len(amounts) != 1:
            why.append("conflicting_salary_amounts")
        if not metrics["PER"] or not metrics["USG%"]:
            why.append("missing_valuation_metrics")
        reasons.update(why)
        result = {
            "Season": SEASON, "Player_Key": key, **row,
            "Team": "" if len(team_rows) > 1 else team_code(row["Team"]),
            "Stint_Teams": "|".join(team_code(r["Team"]) for r in team_rows),
            "Traded": len(team_rows) > 1,
            "Total_Minutes": total["MP"],
            **{k: v for k, v in metrics.items() if k != "Player"},
            "Scheduled_Games": GAMES, "Availability": round(games / GAMES, 8),
            "Salary_USD": salary, "Salary_Millions": salary / 1e6 if salary else None,
            "Salary_Source_Teams": "|".join(sorted({team_code(s["Team"]) for s in salary_rows})),
            "Salary_Source_Rows": len(salary_rows), "Eligible": not why,
            "Exclusion_Reasons": "|".join(why),
        }
        season.append(result)
        if why:
            excluded.append({k: result[k] for k in (
                "Season", "Player_Key", "Player", "G", "Scheduled_Games", "Availability",
                "Traded", "Stint_Teams", "Salary_USD", "Exclusion_Reasons",
            )})

    eligible = [dict(r) for r in season if r["Eligible"]]
    model = fit_baseline(eligible)
    summary = {
        "season": SEASON, "scheduled_games": GAMES, "minimum_games": MIN_GAMES,
        "performance_source_rows": len(per_game), "player_seasons": len(season),
        "player_team_stints": len(stints), "traded_player_seasons": sum(r["Traded"] for r in season),
        "salary_source_rows": len(salary_source), "salary_source_players": len(salaries),
        "salary_repeated_players": sum(len(rows) > 1 for rows in salaries.values()),
        "matched_player_names": len(set(stats) & set(salaries)),
        "unmatched_by_direction": dict(Counter(r["Direction"] for r in unmatched)),
        "valuation_eligible": len(eligible), "valuation_excluded": len(excluded),
        "eligible_traded_players": sum(r["Traded"] for r in eligible),
        "exclusion_counts_overlap": dict(reasons), "baseline": model,
    }
    return {
        "player_seasons": season, "player_team_stints": stints, "salary_source_rows": salary_source,
        "valuation_baseline": eligible, "unmatched_players": unmatched, "excluded_players": excluded,
    }, summary


def fit_baseline(rows):
    import numpy as np

    x = np.array([r["Salary_Millions"] for r in rows], dtype=float)
    y = np.array([float(r["PER"]) for r in rows], dtype=float)
    design = np.vander(x, 3, increasing=True)
    coefficients, _, rank, _ = np.linalg.lstsq(design, y, rcond=None)
    if rank != 3 or np.var(y) == 0:
        raise ValueError("Insufficient independent observations for historical baseline")
    fitted = design @ coefficients
    for row, prediction in zip(rows, fitted):
        row["Expected_PER"] = round(float(prediction), 8)
        row["Efficiency_Surplus"] = round(float(row["PER"]) - float(prediction), 2)
    return {"model": "legacy_quadratic_salary_millions_to_per",
            "evaluation": "in_sample_descriptive_only",
            "coefficients_intercept_linear_quadratic": [round(float(c), 12) for c in coefficients],
            "training_r_squared": round(float(1 - np.sum((y - fitted)**2) / np.sum((y - y.mean())**2)), 10)}


def write_outputs(output, tables, summary):
    output.mkdir(parents=True, exist_ok=True)
    schemas = {
        "unmatched_players": ("Player_Key", "Player", "Direction", "Source_Rows"),
        "excluded_players": ("Season", "Player_Key", "Player", "G", "Scheduled_Games",
                             "Availability", "Traded", "Stint_Teams", "Salary_USD", "Exclusion_Reasons"),
    }
    for name, rows in tables.items():
        fields = list(rows[0]) if rows else schemas[name]
        with (output / f"{name}.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    (output / "audit_summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=ROOT / "data/raw" / SEASON)
    parser.add_argument("--output", type=Path, default=ROOT / "data/output" / SEASON)
    parser.add_argument("--fetch", action="store_true", help="Recover the pinned source files first")
    parser.add_argument("--archives", type=Path, help="Use locally downloaded source ZIPs with --fetch")
    args = parser.parse_args()
    if args.archives and not args.fetch:
        parser.error("--archives requires --fetch")
    if args.fetch:
        fetch(args.raw, args.archives)
    tables, summary = build(read_sources(args.raw))
    write_outputs(args.output, tables, summary)
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
