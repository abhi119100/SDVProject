import json
import os
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd
import psycopg

from phase1_sources import OUTPUT, YEARS


@unittest.skipUnless((OUTPUT / "coverage.json").exists(), "Run the Phase 1 pipeline first")
class Phase1Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.players = pd.read_csv(OUTPUT / "player_seasons.csv")
        cls.stints = pd.read_csv(OUTPUT / "team_stints.csv")
        cls.teams = pd.read_csv(OUTPUT / "team_seasons.csv")
        cls.coverage = json.loads((OUTPUT / "coverage.json").read_text(encoding="utf-8"))

    def test_complete_seasons_and_grains(self):
        self.assertEqual(sorted(self.players.season.unique()), list(YEARS))
        self.assertEqual(self.teams.groupby("season").size().tolist(), [30] * 5)
        self.assertFalse(self.players.duplicated(["season", "player_id"]).any())
        self.assertFalse(self.stints.duplicated(["season", "player_id", "team"]).any())
        self.assertTrue(self.teams.gp.eq(82).all())
        totals = self.stints.groupby(["season", "player_id"]).g.sum()
        pd.testing.assert_series_equal(totals, self.players.set_index(["season", "player_id"]).g)

    def test_traded_availability_and_salary(self):
        lookup = self.players.set_index(["season", "player_id"])
        luka = lookup.loc[2025, "doncilu01"]
        self.assertEqual(luka.g, 50)
        self.assertEqual(luka.salary_usd, 43_031_940)
        self.assertTrue(luka.eligible)
        hield = lookup.loc[2024, "hieldbu01"]
        self.assertEqual(hield.g, 84)
        self.assertEqual(hield.availability, 1)
        curry = lookup.loc[2024, "curryst01"]
        self.assertEqual(curry.salary_usd, 51_915_615)
        self.assertEqual(curry.salary_source, "espn")

    def test_tableau_source_paths_and_row_counts(self):
        for year in YEARS:
            folder = OUTPUT / "tableau" / str(year)
            workbook = ET.parse(folder / "tableau_performance.twb")
            conn = workbook.find(".//connection[@class='textscan']")
            self.assertEqual(Path(conn.get("directory"), conn.get("filename")),
                             folder / "tableau_performance.csv")
            frame = pd.read_csv(folder / "tableau_performance.csv")
            self.assertEqual(len(frame), self.coverage[str(year)]["player_seasons"])
            self.assertTrue(frame.Player_Key.is_unique)
            self.assertFalse(any("salary" in column.lower() for column in frame))

    @unittest.skipUnless(os.environ.get("SDV_PHASE1_DSN"), "PostgreSQL connection not configured")
    def test_postgres_counts_and_joins(self):
        with psycopg.connect(os.environ["SDV_PHASE1_DSN"]) as conn:
            for table, frame in [("player_seasons", self.players), ("team_stints", self.stints),
                                 ("team_seasons", self.teams)]:
                self.assertEqual(conn.execute(f"SELECT count(*) FROM sdv_phase1.{table}").fetchone()[0], len(frame))
            count = conn.execute("SELECT count(*) FROM sdv_phase1.valuation_cohort").fetchone()[0]
            self.assertEqual(count, self.players.eligible.sum())


if __name__ == "__main__":
    unittest.main()
