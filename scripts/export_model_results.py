"""Export aggregate Phase 2 results for the React site. Contains no player-level rows."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PHASE1 = ROOT / "data/output/phase1/player_seasons.csv"
EVALUATION = ROOT / "data/output/phase2/evaluation.json"
SNAPSHOT = ROOT / "src/data/model-results.json"


def main():
    import pandas as pd

    report = json.loads(EVALUATION.read_text(encoding="utf-8"))
    seasons = pd.read_csv(PHASE1, usecols=["season", "eligible"])
    models = {}
    for name, model in report["models"].items():
        test = model["candidates"][model["selected"]]["test"]
        models[name] = {
            "mae": test["mae"], "r2": test["r2"],
            "baseline_mae": model["candidates"]["median"]["test"]["mae"],
            "coverage": model["test_interval_coverage"],
            "tiers": {tier: {key: row[key] for key in ("n", "mae", "mean_actual_minus_prediction")}
                      for tier, row in model["test_by_actual_salary_tier"].items()},
        }
    models["M2"]["mae_usd"] = report["models"]["M2"]["test_usd"]["mae"]
    payload = {
        "source_sha256": report["source_sha256"],
        "coverage": {"player_seasons": len(seasons), "eligible": int(seasons.eligible.sum())},
        "split": report["split_rows"],
        "models": models,
    }
    SNAPSHOT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
