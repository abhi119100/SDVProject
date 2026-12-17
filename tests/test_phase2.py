import tempfile
import unittest
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from phase2 import PERFORMANCE, compare, fit, load_cohort, predict, split


def sample():
    rng = np.random.default_rng(42)
    rows = []
    for year in range(2022, 2027):
        for index in range(60):
            cap = 100_000_000 + (year - 2022) * 10_000_000
            salary = 1_000_000 + index * 400_000
            row = dict.fromkeys(PERFORMANCE, 1.0)
            row.update(
                season=year, player_id=f"p{index}", player=f"Player {index}", pos="G", stint_teams="T01",
                cap_usd=cap, salary_usd=salary, salary_cap_pct=100 * salary / cap,
                per=9 + index / 5 + rng.normal(), g=50, scheduled_games=82, eligible=True,
            )
            rows.append(row)
    return pd.DataFrame(rows)


class Phase2Test(unittest.TestCase):
    def test_holdout_cannot_change_choices_calibration_or_predictions(self):
        data = sample()
        splits = split(data)
        self.assertEqual(set(splits["train"].season), {2022, 2023, 2024})
        self.assertEqual(set(splits["test"].season), {2026})
        self.assertFalse(set(splits["selection"].player_id) & set(splits["calibration"].player_id))
        altered = dict(splits)
        altered["test"] = splits["test"].copy()
        # Each target is excluded from its own model's predictors.
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            report, predictions, _ = fit(splits, out)
            self.assertEqual(sum(sum(row.values()) for row in compare(predictions)["test_model_agreement"].values()), 60)
            models = joblib.load(out / "models.joblib")["models"]
            for name in ("M1", "M2"):
                target = models[name]["target"]
                altered["test"] = splits["test"].assign(**{target: splits["test"][target] + 200})
                updated, changed, _ = fit(altered, out)
                self.assertEqual(report[name]["selected"], updated[name]["selected"])
                self.assertEqual(report[name]["radius"], updated[name]["radius"])
                query = "model == @name and split == 'test'"
                actual = predictions.query(query).prediction
                np.testing.assert_allclose(actual, changed.query(query).prediction)
                model = models[name]
                np.testing.assert_allclose(actual, predict(model["estimator"], model["features"],
                                                          splits["test"], target))
                self.assertGreater(updated[name]["candidates"][updated[name]["selected"]]["test"]["mae"], 100)

    def test_rejects_inconsistent_salary_normalization(self):
        cohort = sample()
        cohort.loc[0, "salary_cap_pct"] = 0.01
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "input.csv"
            cohort.to_csv(path, index=False)
            with self.assertRaisesRegex(ValueError, "salary normalization"):
                load_cohort(path)


if __name__ == "__main__":
    unittest.main()
