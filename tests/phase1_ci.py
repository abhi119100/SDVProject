"""Exercise Phase 1 on generated provider-format files without network access."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import pandas as pd
import psycopg

import explore_phase1
import load_phase1
import phase1
from phase1_sources import ESPN_YEARS, YEARS


def make_sources(raw):
    totals, advanced, per_game, summaries, reference = [], [], [], [], []
    codes = [f"T{i:02}" for i in range(30)]
    codes[0] = "LAC"
    for year in YEARS:
        nba_players, nba_teams, salary_rows = [], [], []
        for index, code in enumerate(codes):
            name = "LA Clippers" if index == 0 else f"Fixture Team {index}"
            team = dict(season=year, team_id=index + 1, team_name=name, gp=82,
                        w=27 + index, l=55 - index, off_rating=110,
                        def_rating=110, net_rating=0, season_type="Regular Season")
            nba_teams.append(team)
            if index < 16:
                nba_teams.append(dict(team, gp=5, w=1, l=4, season_type="Playoffs"))
            summaries.append(dict(season=year, lg="NBA", team=name, abbreviation=code))
        for index in range(451):
            player = f"Fixture Player {index}"
            code = codes[index % 30]
            games = 49 if index == 1 else 50
            base = dict(season=year, lg="NBA", player=player, player_id=f"p{index}",
                        team=code, pos="G")
            segments = [(code, games)] if index else [("2TM", 50), ("LAC", 22), ("T01", 28)]
            for team, g in segments:
                stats = {k: g for k in phase1.COUNTS}
                stats.update(g=g, gs=0, mp=20 * g, pts=(10 + index % 7) * g,
                             fga=10 * g, fta=g)
                row = dict(base, team=team)
                totals.append(dict(row, **stats))
                advanced.append(dict(row, per=10 + index % 9, ts_percent=.55, usg_percent=20,
                                     bpm=0, dbpm=0, ws=1))
                per_game.append(dict(
                    row, g=g, gs=0, age=25, pts_per_game=stats["pts"] / g,
                    **{field: .5 for field in ("fg_percent", "x3p_percent", "x2p_percent",
                                               "e_fg_percent", "ft_percent")},
                    **{f"{field}_per_game": 1 for field in (
                        "mp", "fg", "fga", "x3p", "x3pa", "x2p", "x2pa", "ft", "fta",
                        "orb", "drb", "trb", "ast", "stl", "blk", "tov", "pf",
                    )},
                ))
            nba = dict(season=year, season_type="Regular Season", per_mode="Totals",
                       player_id=index + 1, player_name=player, team_abbreviation=code,
                       gp=games, min=20 * games, pts=(10 + index % 7) * games,
                       reb=games, ast=games, fga=10 * games, fta=games, tov=games)
            nba_players.append(nba)
            if index < 20:
                nba_players.append(dict(nba, season_type="Playoffs", gp=5, min=100,
                                        pts=50, reb=10, ast=10, fga=40, fta=10, tov=2))
            if index == 450:
                continue
            salary = f"${1_000_000 + index * 100_000:,}"
            if year in ESPN_YEARS:
                salary_rows.append(
                    f'<tr><td>{index + 1}</td><td><a href="/id/{index + 1}/fixture">'
                    f'{player}</a></td><td>{code}</td><td>{salary}</td></tr>',
                )
            else:
                reference.append(dict(Player=player, Salary=salary, Team=code))
        if year in ESPN_YEARS:
            for page, page_rows in enumerate((salary_rows[:225], salary_rows[225:]), 1):
                link = f'<a href="/nba/salaries/_/year/{year}/page/2">Next</a>' if page == 1 else ""
                (raw / f"espn_salary_{year}_{page}.html").write_text(
                    '<table class="tablehead">' + "".join(page_rows) + "</table>" + link,
                    encoding="utf-8",
                )
        pd.DataFrame(nba_players).to_parquet(raw / f"nba_players_{year}.parquet")
        pd.DataFrame(nba_teams).to_parquet(raw / f"nba_teams_{year}.parquet")
        if year == 2022:
            payrolls = " ".join(
                f"{i + 1}. {'Los Angeles Clippers' if i == 0 else f'Fixture Team {i}'}: ${100_000_000 + i:,}"
                for i in range(30)
            )
            payroll = ("Dollar figures as of April 11 following end of 2021-22 regular season. "
                       + payrolls + " 2021-22 NBA Team Salary Spending Per Win")
        else:
            payroll = f"{year - 1}-{year % 100:02} NBA Team Payrolls" + pd.DataFrame({
                "Team": codes, "Cap Hit": [f"${100_000_000 + i * 100_000:,}" for i in range(30)],
            }).to_html(index=False)
        (raw / f"payroll_{year}.html").write_text(payroll, encoding="utf-8")
    with ZipFile(raw / "history.zip", "w") as archive:
        for filename, rows in (("Player Totals.csv", totals), ("Advanced.csv", advanced),
                               ("Player Per Game.csv", per_game), ("Team Summaries.csv", summaries)):
            archive.writestr(filename, pd.DataFrame(rows).to_csv(index=False))
    return reference


class Phase1CITest(unittest.TestCase):
    def test_five_seasons_with_postgres_and_exports(self):
        dsn = os.environ["SDV_PHASE1_DSN"]
        with tempfile.TemporaryDirectory() as directory:
            raw = Path(directory)
            output = raw / "output"
            reference = make_sources(raw)
            # The separate Pages job verifies the checksummed 2024–25 source files.
            with patch.object(phase1, "read_sources", return_value={"salary.csv": reference}):
                phase1.build(raw, output)
            with patch.object(load_phase1, "OUTPUT", output):
                load_phase1.load(dsn)
            with patch.object(explore_phase1, "OUTPUT", output), patch.object(explore_phase1, "RAW", raw):
                explore_phase1.explore()
                explore_phase1.tableau()
            with psycopg.connect(dsn) as conn:
                self.assertEqual(conn.execute("SELECT count(*) FROM sdv_phase1.valuation_cohort").fetchone()[0],
                                 449 * 5)
                self.assertEqual(conn.execute("SELECT count(*) FROM sdv_phase1.team_seasons").fetchone()[0], 150)
                games = conn.execute(
                    "SELECT g FROM sdv_phase1.valuation_cohort WHERE season=2025 AND player_id='p0'",
                ).fetchone()[0]
                self.assertEqual(games, 50)
            self.assertEqual(len(list(output.glob("tableau/*/tableau_performance.twb"))), 5)
