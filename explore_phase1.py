"""Generate offline Plotly dashboards and Tableau performance workbooks."""

import html
from zipfile import ZipFile

import pandas as pd
import plotly.express as px

from phase1 import AGGREGATE, PLAYER_KEY, STATS_KEY, assert_unique, team_code
from phase1_sources import OUTPUT, RAW, YEARS, save_json
from scripts.export_reference import export_tableau_performance


def season_label(year):
    return f"{year - 1}–{year % 100:02}"


def dashboard(name, title, note, charts):
    fragments = "".join(chart.to_html(full_html=False, include_plotlyjs=index == 0, div_id=f"{name}-{index}")
                        for index, chart in enumerate(charts))
    (OUTPUT / f"{name}.html").write_text(
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{html.escape(title)}</title><style>body{{font:16px system-ui,sans-serif;'
        'max-width:1150px;margin:auto;padding:20px}p{max-width:75ch}</style></head>'
        f'<body><h1>{html.escape(title)}</h1><p>{html.escape(note)}</p>{fragments}</body></html>',
        encoding="utf-8",
    )


def explore():
    players = pd.read_csv(OUTPUT / "player_seasons.csv")
    teams = pd.read_csv(OUTPUT / "team_seasons.csv")
    for frame in (players, teams):
        frame["Season"] = frame.season.map(season_label)
    eligible = players.loc[players.eligible]
    paired = players.dropna(subset=["playoff_ts_change_pp"]).query("playoff_g >= 5")
    coverage = players.groupby("Season", as_index=False).agg(
        players=("player_id", "size"), eligible=("eligible", "sum"), median_per=("per", "median"),
    )
    coverage.to_csv(OUTPUT / "exploratory_season_summary.csv", index=False)
    dashboard("player_exploration", "Player performance and salary",
              "Salary comparisons use players who met the 60% rule and had a matched salary.", [
        px.bar(coverage, x="Season", y=["players", "eligible"], barmode="group",
               title="Regular-season coverage and valuation eligibility", labels={"value": "Players"}),
        px.box(players, x="Season", y="per", title="Regular-season PER distribution", labels={"per": "PER"}),
        px.scatter(eligible, x="salary_cap_pct", y="per", color="Season", hover_name="player",
                   labels={"salary_cap_pct": "Salary (% of league cap)", "per": "PER"},
                   title="Salary and PER among eligible players"),
        px.scatter(eligible, x="usg_percent", y="per", color="Season", hover_name="player",
                   hover_data=["pos", "start_rate", "minutes_per_game", "dbpm"],
                   labels={"usg_percent": "Usage (%)", "per": "PER"},
                   title="Usage, efficiency and role context"),
    ])
    dashboard("playoff_exploration", "Regular season and playoffs",
              "Paired comparisons use matched players with at least five playoff appearances.", [
        px.box(paired, x="Season", y="playoff_ts_change_pp", hover_name="player",
               title="Playoff change in true shooting", labels={"playoff_ts_change_pp": "Percentage points"}),
        px.scatter(paired, x="points_per_game", y="playoff_points_per_game", color="Season",
                   hover_name="player", hover_data=["playoff_g"],
                   labels={"points_per_game": "Regular-season PPG", "playoff_points_per_game": "Playoff PPG"},
                   title="Scoring before and during the playoffs"),
    ])
    dashboard("team_exploration", "Team results and payroll",
              "Compare payroll within each season. The 2021–22 source reports team salary. "
              "Later years use cap hits. Roster concentration is measured by minutes played.", [
        px.scatter(teams, x="payroll_cap_ratio", y="w", color="Season", hover_name="team_name",
                   hover_data=["payroll_measure", "playoff_wins"], title="Payroll and regular-season wins",
                   labels={"payroll_cap_ratio": "Reported payroll ÷ league cap", "w": "Wins"}),
        px.scatter(teams, x="top_three_minutes_share", y="net_rating", color="Season", hover_name="team_name",
                   hover_data=["players_used", "playoff_wins"], title="Minutes concentration and net rating",
                   labels={"top_three_minutes_share": "Top three players’ share of minutes",
                           "net_rating": "Net rating"}),
    ])
    summary = {}
    for year in YEARS:
        p = eligible.loc[eligible.season.eq(year)]
        t = teams.loc[teams.season.eq(year)]
        post = paired.loc[paired.season.eq(year)]
        summary[str(year)] = {
            "salary_cap_pct_per_pearson": round(p.salary_cap_pct.corr(p.per), 4),
            "payroll_wins_pearson": round(t.payroll_usd.corr(t.w), 4),
            "paired_players_min_5_playoff_games": len(post),
            "median_playoff_true_shooting_change_pp": round(post.playoff_ts_change_pp.median(), 4),
        }
    save_json(OUTPUT / "exploratory_results.json", summary)


def tableau():
    with ZipFile(RAW / "history.zip") as archive:
        per_game = pd.read_csv(archive.open("Player Per Game.csv"))
    per_game = per_game.loc[per_game.season.isin(YEARS) & per_game.lg.eq("NBA")].copy()
    per_game["team"] = per_game.team.map(team_code)
    assert_unique(per_game, STATS_KEY, "Tableau per-game source")
    per_game = per_game.loc[per_game.team.str.fullmatch(AGGREGATE)
                            | ~per_game.duplicated(PLAYER_KEY, keep=False)].copy()
    players = pd.read_csv(OUTPUT / "player_seasons.csv")
    fields = PLAYER_KEY + ["per", "usg_percent", "stint_teams", "team_count", "scheduled_games", "availability"]
    per_game = per_game.merge(players[fields], on=PLAYER_KEY, validate="one_to_one")
    if len(per_game) != len(players):
        raise ValueError("Tableau player-season coverage does not reconcile")
    per_game.loc[per_game.team_count.gt(1), "team"] = ""
    per_game["Traded"] = per_game.team_count.gt(1)
    per_game["Rk"] = per_game.groupby("season").pts_per_game.rank(method="min", ascending=False).astype(int)
    mapping = {
        "player": "Player", "player_id": "Player_Key", "age": "Age", "team": "Team",
        "pos": "Pos", "g": "G", "gs": "GS", "per": "PER", "usg_percent": "USG%",
        "stint_teams": "Stint_Teams", "scheduled_games": "Scheduled_Games", "availability": "Availability",
        "fg_percent": "FG%", "x3p_percent": "3P%", "x2p_percent": "2P%",
        "e_fg_percent": "eFG%", "ft_percent": "FT%",
    }
    mapping.update({f"{field}_per_game": field.upper().removeprefix("X") for field in [
        "mp", "fg", "fga", "x3p", "x3pa", "x2p", "x2pa", "ft", "fta", "orb", "drb",
        "trb", "ast", "stl", "blk", "tov", "pf", "pts",
    ]})
    per_game["Season"] = per_game.season.map(season_label)
    for field in ["age", "gs"]:
        per_game[field] = per_game[field].astype("Int64")
    for year in YEARS:
        folder = OUTPUT / "tableau" / str(year)
        folder.mkdir(parents=True, exist_ok=True)
        rows = per_game.loc[per_game.season.eq(year)].rename(columns=mapping)
        rows = rows.astype(object).where(rows.notna(), None)
        export_tableau_performance(rows.to_dict("records"), folder, season_label(year))


if __name__ == "__main__":
    explore()
    tableau()
