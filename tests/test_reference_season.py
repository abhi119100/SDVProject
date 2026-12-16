import copy
import unittest

from part_2 import ROOT, SEASON, build, player_key, read_sources


class ReferenceSeasonTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = read_sources(ROOT / "data/raw" / SEASON)
        cls.tables, cls.summary = build(cls.sources)
        cls.players = {row["Player_Key"]: row for row in cls.tables["player_seasons"]}

    def test_season_stints_have_distinct_grains(self):
        self.assertEqual(len(self.players), len(self.tables["player_seasons"]))
        stints = self.tables["player_team_stints"]
        self.assertEqual(len(stints), len({(r["Player_Key"], r["Team"]) for r in stints}))
        self.assertTrue(all("Salary_USD" not in row for row in stints))
        luka = self.players["lukadoncic"]
        self.assertTrue(luka["Traded"])
        self.assertEqual(luka["Team"], "")
        self.assertEqual(luka["G"], "50")
        self.assertEqual(luka["PER"], "24.1")
        self.assertTrue(luka["Eligible"])
        self.assertEqual(luka["Salary_USD"], 43_031_940)
        self.assertEqual({(r["Team"], r["G"]) for r in stints if r["Player_Key"] == "lukadoncic"},
                         {("DAL", "22"), ("LAL", "28")})

    def test_availability_boundary_and_trade_recovery(self):
        self.assertEqual(self.summary["minimum_games"], 50)
        portis = self.players["bobbyportis"]
        self.assertEqual(portis["G"], "49")
        self.assertIn("below_60_percent_availability", portis["Exclusion_Reasons"])
        dfs = self.players["dorianfinneysmith"]
        self.assertEqual(dfs["G"], "63")
        self.assertEqual(dfs["PER"], "10.1")
        self.assertTrue(dfs["Eligible"])
        self.assertTrue(all(int(row["G"]) >= 50 for row in self.tables["valuation_baseline"]))

    def test_repeated_salary_rows_reconcile_without_summing(self):
        row = self.players["russellwestbrook"]
        self.assertEqual(row["Salary_Source_Rows"], 2)
        self.assertEqual(row["Salary_USD"], 5_631_296)
        self.assertEqual(row["Salary_Source_Teams"], "DEN|UTA")
        modified = copy.deepcopy(self.sources)
        modified["salary.csv"].append({"Player": "Luka Doncic", "Team": "DAL", "Salary": "$1"})
        tables, _ = build(modified)
        luka = next(r for r in tables["excluded_players"] if r["Player_Key"] == "lukadoncic")
        self.assertEqual(luka["Exclusion_Reasons"], "conflicting_salary_amounts")
        self.assertIsNone(luka["Salary_USD"])

    def test_reports_reconcile_both_join_directions(self):
        unmatched = self.tables["unmatched_players"]
        available = self.tables["valuation_baseline"]
        excluded = self.tables["excluded_players"]
        self.assertEqual(len(self.players), len(available) + len(excluded))
        self.assertEqual({r["Player_Key"] for r in unmatched if r["Direction"] == "stats_without_salary"},
                         {r["Player_Key"] for r in excluded if "missing_salary" in r["Exclusion_Reasons"]})
        self.assertEqual({r["Player_Key"] for r in unmatched if r["Direction"] == "salary_without_stats"},
                         {r["Player_Key"] for r in self.tables["salary_source_rows"]} - set(self.players))
        self.assertEqual((len(self.players), len(available), len(excluded), len(unmatched)),
                         (569, 292, 277, 108))

    def test_unicode_names_and_advanced_source_order(self):
        self.assertEqual(player_key("Nikola Jović"), "nikolajovic")
        self.assertTrue(self.players["nikolajovic"]["PER"])
        self.assertTrue(self.players["tidjanesalaun"]["PER"])
        modified = copy.deepcopy(self.sources)
        rows = modified["advanced.csv"]
        luka_indices = [i for i, row in enumerate(rows) if row["Player"] == "Luka Doncic"]
        first, second = luka_indices[:2]
        rows[first], rows[second] = rows[second], rows[first]
        with self.assertRaisesRegex(ValueError, "TS% reconciliation: Luka Doncic"):
            build(modified)


if __name__ == "__main__":
    unittest.main()
