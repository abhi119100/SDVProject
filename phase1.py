"""Build and validate the five-season NBA analytical dataset."""

import argparse
import io
import re
from zipfile import ZipFile

import pandas as pd
from bs4 import BeautifulSoup

from part_2 import AGGREGATE, fetch as fetch_reference, player_key, read_sources, team_code
from phase1_sources import CAPS, ESPN_YEARS, OUTPUT, RAW, YEARS, espn_pages, fetch, manifest, save_json

REFERENCE_RAW = RAW.parent / "2024-25"
STATS_KEY = ["season", "player_id", "team"]
PLAYER_KEY = ["season", "player_id"]
COUNTS = ["g", "gs", "mp", "pts", "trb", "ast", "stl", "blk", "fga", "fta", "tov"]
ADVANCED = ["per", "ts_percent", "usg_percent", "bpm", "dbpm", "ws"]
ALIASES = {
    "adamabal": "adamaalphabal", "bobbyportisjr": "bobbyportis",
    "brandonboston": "brandonbostonjr", "daronholmesii": "daronholmes",
    "cuicui": "cuiyongxi", "derrickwaltonjr": "derrickwalton",
    "egordеmin": "egordemin",  # Cyrillic е in the reference spelling of Dёmin.
    "ggjackson": "ggjacksonii", "harrygilesiii": "harrygiles",
    "jeffdowtinjr": "jeffdowtin", "jermainesamuelsjr": "jermainesamuels",
    "jimmybutleriii": "jimmybutler", "kevinknoxii": "kevinknox",
    "johnbutlerjr": "johnbutler", "matthurt": "matthewhurt",
    "marcusmorrissr": "marcusmorris", "melvinfrazierjr": "melvinfrazier",
    "reggiebullockjr": "reggiebullock",
    "natewilliams": "jeenathanwilliams", "rubennembhardjr": "rjnembhardjr",
    "robertwilliamsiii": "robertwilliams", "ronaldhollandii": "ronholland",
    "treyjemisoniii": "treyjemison",
    "trevonscott": "trescott", "walterclaytonjr": "walterclayton",
    "xaviertillman": "xaviertillmansr",
}


def assert_unique(frame, key, label):
    if frame[key].isna().any().any() or frame.duplicated(key).any():
        raise ValueError(f"Missing or duplicate {label} key: {key}")


def money(series):
    values = pd.to_numeric(series.astype("string").str.replace(r"[$,]", "", regex=True),
                           errors="coerce")
    return values.where(values.gt(0)).astype("Int64")


def names(series):
    return series.map(player_key).replace(ALIASES)


def read_regular(raw):
    with ZipFile(raw / "history.zip") as archive:
        totals = pd.read_csv(archive.open("Player Totals.csv"))
        metrics = pd.read_csv(archive.open("Advanced.csv"))
        teams = pd.read_csv(archive.open("Team Summaries.csv"))
    totals = totals.loc[totals.season.isin(YEARS) & totals.lg.eq("NBA")].copy()
    metrics = metrics.loc[metrics.season.isin(YEARS) & metrics.lg.eq("NBA")].copy()
    totals["team"] = totals.team.map(team_code)
    metrics["team"] = metrics.team.map(team_code)
    assert_unique(totals, STATS_KEY, "regular stats")
    assert_unique(metrics, STATS_KEY, "advanced stats")
    joined = totals[STATS_KEY + ["player", "pos"] + COUNTS].merge(
        metrics[STATS_KEY + ADVANCED], on=STATS_KEY, how="outer", indicator=True,
        validate="one_to_one",
    )
    if not joined["_merge"].eq("both").all():
        raise ValueError("Regular totals and advanced metrics do not reconcile")
    joined = joined.drop(columns="_merge")
    aggregate = joined.team.str.fullmatch(AGGREGATE)
    stints = joined.loc[~aggregate].copy()
    season = joined.loc[aggregate | ~joined.duplicated(PLAYER_KEY, keep=False)].copy()
    assert_unique(season, PLAYER_KEY, "player season")
    counts = stints.groupby(PLAYER_KEY, as_index=False).agg(
        stint_games=("g", "sum"), team_count=("team", "size"),
        stint_teams=("team", lambda values: "|".join(sorted(values))),
    )
    season = season.drop(columns="team").merge(counts, on=PLAYER_KEY, validate="one_to_one")
    if len(season) != len(counts) or not season.g.eq(season.stint_games).all():
        raise ValueError("Player-season and team-stint games do not reconcile")
    return season.drop(columns="stint_games"), stints, teams


def salary_observations(raw):
    espn = []
    for year in ESPN_YEARS:
        rows = []
        for _, url, table in espn_pages(raw, year):
            for row in table.select("tr"):
                cells = row.find_all("td")
                if not cells or not cells[0].get_text(strip=True).isdigit():
                    continue
                player = cells[1].find("a")
                match = re.search(r"/id/(\d+)/", player["href"]) if player else None
                if not match:
                    raise ValueError(f"Unrecognized ESPN player row in {url}")
                rows.append({"season": year, "salary_name": player.get_text(strip=True),
                             "salary_usd": cells[3].get_text(strip=True),
                             "source_team": cells[2].get_text(strip=True), "salary_source": "espn",
                             "espn_player_id": match[1]})
        frame = pd.DataFrame(rows)
        if len(frame) < 400:
            raise ValueError(f"Incomplete ESPN salary coverage for {year}: {len(frame)}")
        assert_unique(frame, ["espn_player_id"], "ESPN salary")
        espn.append(frame)
    reference = pd.DataFrame(read_sources(REFERENCE_RAW)["salary.csv"]).rename(
        columns={"Player": "salary_name", "Salary": "salary_usd", "Team": "source_team"},
    ).assign(season=2025, salary_source="ratin21_reference")
    fields = ["season", "salary_name", "salary_usd", "source_team", "salary_source", "espn_player_id"]
    rows = pd.concat([reference, *espn], ignore_index=True)[fields]
    rows = rows.dropna(subset=["salary_name"])
    rows["salary_usd"] = money(rows.salary_usd)
    rows["name_key"] = names(rows.salary_name)
    return rows


def add_salary(players, observations):
    players = players.assign(name_key=names(players.player))
    name_index = ["season", "name_key"]
    assert_unique(players, name_index, "salary match name")
    grouped = observations.groupby(name_index, as_index=False).agg(
        salary_name=("salary_name", "first"), salary_usd=("salary_usd", "first"),
        salary_values=("salary_usd", "nunique"), salary_source=("salary_source", "first"),
        salary_rows=("salary_name", "size"),
        salary_identities=("espn_player_id", "nunique"),
    )
    ambiguous = ~grouped.salary_values.eq(1) | grouped.salary_identities.gt(1)
    grouped.loc[ambiguous, "salary_usd"] = pd.NA
    coverage = players[name_index + ["player", "player_id"]].merge(
        grouped, on=name_index, how="outer", validate="one_to_one", indicator=True,
    )
    audit = coverage.loc[~coverage["_merge"].eq("both") | coverage.salary_usd.isna()].copy()
    audit["reason"] = audit["_merge"].map({
        "left_only": "missing_salary_record", "right_only": "salary_without_regular_stats",
        "both": "ambiguous_or_empty_salary",
    })
    return players.merge(grouped, on=name_index, how="left", validate="one_to_one"), audit.drop(columns="_merge")


def read_postseason(raw, players):
    frames = [pd.read_parquet(raw / f"nba_players_{year}.parquet") for year in YEARS]
    frame = pd.concat(frames, ignore_index=True)
    if not frame.per_mode.eq("Totals").all():
        raise ValueError("NBA player data must be totals")
    assert_unique(frame, ["season", "season_type", "player_id"], "NBA player-season")
    frame["name_key"] = names(frame.player_name)
    regular = frame.loc[frame.season_type.eq("Regular Season"), [
        "season", "name_key", "player_id", "player_name", "gp", "pts",
    ]].rename(columns={"player_id": "nba_player_id", "gp": "nba_games", "pts": "nba_points"})
    assert_unique(regular, ["season", "name_key"], "NBA regular-season name")
    official = players[["season", "name_key", "player_id", "player", "g", "pts"]].merge(
        regular, on=["season", "name_key"], how="outer", indicator=True, validate="one_to_one",
    )
    official["reason"] = official["_merge"].map({
        "left_only": "missing_nba_match", "right_only": "missing_reference_match",
        "both": "games_or_points_disagree",
    })
    regular_audit = official.loc[
        ~official["_merge"].eq("both") | ~official.g.eq(official.nba_games)
        | ~official.pts.eq(official.nba_points)
    ].drop(columns="_merge")
    identities = official.loc[official["_merge"].eq("both"), ["season", "player_id", "nba_player_id"]]
    identities["nba_player_id"] = identities.nba_player_id.astype("Int64")
    playoffs = frame.loc[frame.season_type.eq("Playoffs"), [
        "season", "name_key", "player_id", "player_name", "team_abbreviation",
        "gp", "min", "pts", "reb", "ast", "fga", "fta", "tov",
    ]].rename(columns={"player_id": "nba_player_id", "team_abbreviation": "team", "gp": "g",
                       "min": "mp", "reb": "trb"})
    playoffs["team"] = playoffs.team.map(team_code)
    playoffs = playoffs.merge(identities, on=["season", "nba_player_id"], how="left", validate="one_to_one")
    audit = playoffs.loc[playoffs.player_id.isna(), ["season", "nba_player_id", "player_name"]]
    assert_unique(playoffs, ["season", "nba_player_id"], "playoff player")
    return playoffs, audit, identities, regular_audit


def payroll(raw, year, teams):
    file = raw / f"payroll_{year}.html"
    if year == 2022:
        text = BeautifulSoup(file.read_bytes(), "html.parser").get_text(" ", strip=True)
        block = text.split("Dollar figures as of April 11 following end of 2021-22 regular season.", 1)[1]
        block = block.split("2021-22 NBA Team Salary Spending Per Win", 1)[0]
        pattern = r"\b(?:[1-9]|[12][0-9]|30)\.\s+([A-Za-z0-9 .]+?)\s*:\s*(\$[\d,]+)"
        pairs = dict(re.findall(pattern, block))
        pairs["LA Clippers"] = pairs.pop("Los Angeles Clippers")
        rows = pd.DataFrame({"team": teams.team, "payroll_usd": teams.team_name.map(pairs)})
        measure = "spotrac_team_salary_via_boardroom"
    else:
        label = f"{year - 1}-{str(year)[-2:]} NBA Team Payrolls"
        html = file.read_text(encoding="utf-8")
        if label not in html:
            raise ValueError(f"Payroll page does not identify the requested season: {year}")
        table = pd.read_html(io.StringIO(html), match="Cap Hit")[0]
        rows = pd.DataFrame({"team": table.Team.str[-3:].map(team_code), "payroll_usd": table["Cap Hit"]})
        measure = "salaryswish_cap_hit"
    rows["payroll_usd"] = money(rows.payroll_usd)
    assert_unique(rows, ["team"], "team payroll")
    if len(rows) != 30 or rows.payroll_usd.isna().any() or set(rows.team) != set(teams.team):
        raise ValueError(f"Incomplete team payroll for {year}")
    return rows.assign(payroll_measure=measure)


def read_team_seasons(raw, team_reference):
    results = []
    for year in YEARS:
        team_map = team_reference.loc[
            team_reference.season.eq(year) & team_reference.lg.eq("NBA"),
            ["team", "abbreviation"],
        ].dropna().copy()
        team_map["abbreviation"] = team_map.abbreviation.map(team_code)
        aliases = {"Los Angeles Clippers": "LA Clippers"}
        team_map["team"] = team_map.team.replace(aliases)
        data = pd.read_parquet(raw / f"nba_teams_{year}.parquet")
        cols = ["season", "team_id", "team_name", "gp", "w", "l", "off_rating", "def_rating", "net_rating"]
        regular = data.loc[data.season_type.eq("Regular Season"), cols].merge(
            team_map, left_on="team_name", right_on="team", validate="one_to_one",
        ).drop(columns="team").rename(columns={"abbreviation": "team"})
        playoffs = data.loc[data.season_type.eq("Playoffs"), ["team_id", "gp", "w"]].rename(
            columns={"gp": "playoff_games", "w": "playoff_wins"},
        )
        if (len(regular) != 30 or len(playoffs) != 16 or not regular.gp.eq(82).all()
                or not (regular.w + regular.l).eq(82).all()):
            raise ValueError(f"Team season counts do not reconcile: {year}")
        teams = regular.merge(payroll(raw, year, regular), on="team", validate="one_to_one")
        teams = teams.merge(playoffs, on="team_id", how="left", validate="one_to_one")
        teams[["playoff_games", "playoff_wins"]] = teams[["playoff_games", "playoff_wins"]].fillna(0).astype(int)
        teams["cap_usd"] = CAPS[year]
        teams["win_pct"] = teams.w / teams.gp
        teams["payroll_cap_ratio"] = teams.payroll_usd / teams.cap_usd
        teams["payroll_per_win"] = teams.payroll_usd / teams.w
        results.append(teams)
    return pd.concat(results, ignore_index=True)


def build(raw, output):
    players, stints, team_reference = read_regular(raw)
    observations = salary_observations(raw)
    players, salary_audit = add_salary(players, observations)
    playoffs, playoff_audit, identities, regular_audit = read_postseason(raw, players)
    players = players.merge(identities, on=PLAYER_KEY, how="left", validate="one_to_one")
    teams = read_team_seasons(raw, team_reference)
    minutes = stints.sort_values("mp", ascending=False).copy()
    minutes["top_three_minutes"] = minutes.mp.where(
        minutes.groupby(["season", "team"]).cumcount().lt(3), 0,
    )
    minutes = minutes.groupby(["season", "team"], as_index=False).agg(
        roster_minutes=("mp", "sum"), top_three_minutes=("top_three_minutes", "sum"),
        players_used=("player_id", "nunique"),
    )
    minutes["top_three_minutes_share"] = minutes.top_three_minutes / minutes.roster_minutes
    teams = teams.merge(minutes, on=["season", "team"], validate="one_to_one")
    if len(teams) != 150:
        raise ValueError("Roster and team-season records do not reconcile")
    schedule = teams.groupby("season").gp.first()
    players["scheduled_games"] = players.season.map(schedule)
    if not players.g.gt(0).all() or (
        (players.g > players.scheduled_games) & players.team_count.eq(1)
    ).any():
        raise ValueError("Invalid regular-season player games")
    players["availability"] = (players.g / players.scheduled_games).clip(upper=1)
    players["cap_usd"] = players.season.map(CAPS)
    players["salary_cap_pct"] = 100 * players.salary_usd / players.cap_usd
    players["minutes_per_game"] = players.mp / players.g
    players["points_per_game"] = players.pts / players.g
    players["start_rate"] = players.gs / players.g
    players["eligible"] = (players.g * 5 >= players.scheduled_games * 3) & players.salary_usd.notna() & (
        players.per.notna() & players.usg_percent.notna()
    )
    players["exclusion_reasons"] = [
        "|".join(reason for flag, reason in zip(flags, [
            "below_60_percent", "missing_or_ambiguous_salary", "missing_per_or_usage",
        ]) if flag)
        for flags in zip(players.g * 5 < players.scheduled_games * 3, players.salary_usd.isna(),
                         players.per.isna() | players.usg_percent.isna())
    ]
    playoff_matched = playoffs.loc[playoffs.player_id.notna()].copy()
    assert_unique(playoff_matched, PLAYER_KEY, "matched playoff season")
    playoff_metrics = playoff_matched[PLAYER_KEY + ["g", "pts", "fga", "fta"]].rename(
        columns={c: f"playoff_{c}" for c in ["g", "pts", "fga", "fta"]},
    )
    players = players.merge(playoff_metrics, on=PLAYER_KEY, how="left", validate="one_to_one")
    players["playoff_points_per_game"] = players.playoff_pts / players.playoff_g
    attempts = 2 * (players.playoff_fga + 0.44 * players.playoff_fta)
    players["playoff_ts_pct"] = 100 * players.playoff_pts / attempts.where(attempts.gt(0))
    players["playoff_ts_change_pp"] = players.playoff_ts_pct - 100 * players.ts_percent
    assert_unique(players, PLAYER_KEY, "analysis")
    assert_unique(teams, ["season", "team_id"], "team season")
    checks = {}
    for year in YEARS:
        year_players = players.loc[players.season.eq(year)]
        if len(year_players) < 450 or not year_players.eligible.any():
            raise ValueError(f"Suspect player or salary coverage for {year}")
        checks[str(year)] = {
            "player_seasons": len(year_players),
            "matched_annual_salaries": int(year_players.salary_usd.notna().sum()),
            "valuation_eligible": int(year_players.eligible.sum()),
            "traded_players": int(year_players.team_count.gt(1).sum()),
            "team_stints": int(stints.season.eq(year).sum()),
            "team_seasons": int(teams.season.eq(year).sum()),
            "playoff_players": int(playoffs.season.eq(year).sum()),
            "unmatched_playoff_players": int(playoff_audit.season.eq(year).sum()),
            "regular_source_discrepancies": int(regular_audit.season.eq(year).sum()),
        }
    output.mkdir(parents=True, exist_ok=True)
    tables = {
        "player_seasons": (players, PLAYER_KEY), "team_stints": (stints, STATS_KEY),
        "team_seasons": (teams, ["season", "team_id"]),
        "playoff_players": (playoffs, ["season", "nba_player_id"]),
        "salary_observations": (observations, ["season", "name_key", "source_team"]),
        "salary_join_audit": (salary_audit, ["season", "name_key"]),
        "playoff_join_audit": (playoff_audit, ["season", "nba_player_id"]),
        "regular_source_audit": (regular_audit, ["season", "name_key"]),
        "valuation_exclusions": (players.loc[~players.eligible, PLAYER_KEY + [
            "player", "g", "availability", "exclusion_reasons",
        ]], PLAYER_KEY),
    }
    for name, (data, keys) in tables.items():
        data.sort_values(keys, kind="stable").to_csv(output / f"{name}.csv", index=False, lineterminator="\n")
    save_json(output / "coverage.json", checks)
    save_json(output / "sources.json", manifest(raw))
    print(pd.DataFrame(checks).to_string())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    if args.fetch:
        fetch(RAW)
        fetch_reference(REFERENCE_RAW)
    build(RAW, OUTPUT)


if __name__ == "__main__":
    main()
