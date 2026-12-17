"""Train and evaluate the Phase 2 player-season valuation models."""

import argparse
import hashlib
import json
import math
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import TransformedTargetRegressor
from sklearn.dummy import DummyRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler

from phase1_sources import OUTPUT as PHASE1_OUTPUT

OUTPUT = PHASE1_OUTPUT.parent / "phase2"
TRAIN = (2022, 2023, 2024)
VALIDATION = 2025
TEST = 2026
COVERAGE = 0.90
SALARY = ["salary_cap_pct"]
PERFORMANCE = [
    "per", "ts_percent", "usg_percent", "bpm", "dbpm", "ws",
    "minutes_per_game", "points_per_game", "start_rate", "availability",
]


def load_cohort(path):
    data = pd.read_csv(path)
    if data.duplicated(["season", "player_id"]).any():
        raise ValueError("Duplicate player-season keys")
    if set(data.season) != {*TRAIN, VALIDATION, TEST}:
        raise ValueError("Expected exactly the five completed seasons")
    if not data.eligible.isin([True, False]).all():
        raise ValueError("Expected boolean eligibility from Phase 1")
    data = data.loc[data.eligible].sort_values(["season", "player_id"]).copy()
    numeric = set(SALARY + PERFORMANCE + ["cap_usd", "g", "scheduled_games", "salary_usd"])
    if np.isinf(data[list(numeric)].to_numpy(dtype=float)).any():
        raise ValueError("Cohort contains infinite values")
    if (data[["per", "salary_cap_pct", "cap_usd", "salary_usd", "g", "scheduled_games"]].isna().any().any()
            or (data[["salary_cap_pct", "cap_usd", "salary_usd", "scheduled_games"]] <= 0).any().any()
            or (data.g * 5 < data.scheduled_games * 3).any()
            or not np.allclose(data.salary_cap_pct, 100 * data.salary_usd / data.cap_usd)):
        raise ValueError("Cohort does not satisfy Phase 1 eligibility and salary normalization")
    return data


def split(data):
    train = data.loc[data.season.isin(TRAIN)]
    validation = data.loc[data.season.eq(VALIDATION)]
    # Stable player split within validation keeps selection and calibration separate.
    ids = sorted(validation.player_id, key=lambda key: (
        hashlib.sha256(key.encode("utf-8")).digest(), key,
    ))
    choose = validation.loc[validation.player_id.isin(ids[::2])]
    calibrate = validation.loc[~validation.player_id.isin(ids[::2])]
    test = data.loc[data.season.eq(TEST)]
    if any(len(frame) < 20 for frame in (train, choose, calibrate, test)):
        raise ValueError("Insufficient eligible players in a model split")
    return {"train": train, "selection": choose, "calibration": calibrate, "test": test}


def candidates():
    return {
        "M1": (SALARY, "per", {
            "median": DummyRegressor(strategy="median"),
            "linear": LinearRegression(),
            "quadratic": make_pipeline(PolynomialFeatures(2, include_bias=False), LinearRegression()),
        }),
        "M2": (PERFORMANCE, "salary_cap_pct", {
            "median": DummyRegressor(strategy="median"),
            "per_linear": make_pipeline(
                SimpleImputer(strategy="median"), LinearRegression(),
            ),
            "linear_ridge": make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), Ridge(alpha=10)),
            "log_ridge": TransformedTargetRegressor(
                regressor=make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), Ridge(alpha=10)),
                func=np.log1p, inverse_func=np.expm1,
            ),
        }),
    }


def predict(model, features, frame, target):
    values = model.predict(frame[features])
    return np.maximum(values, 0) if target == "salary_cap_pct" else values


def metrics(actual, predicted):
    return {
        "n": len(actual),
        "mae": float(mean_absolute_error(actual, predicted)),
        "rmse": float(root_mean_squared_error(actual, predicted)),
        "r2": float(r2_score(actual, predicted)) if len(actual) > 1 and np.ptp(actual) > 0 else None,
        "mean_actual_minus_prediction": float(np.mean(actual - predicted)),
    }


def interval_radius(actual, predicted):
    scores = np.sort(np.abs(actual - predicted))
    rank = math.ceil((len(scores) + 1) * COVERAGE)
    return float(scores[min(rank, len(scores)) - 1])


def salary_tiers(series):
    return pd.cut(series, [0, 5, 15, 25, np.inf], right=False,
                  labels=["under_5", "5_to_under_15", "15_to_under_25", "25_or_more"])


def fit(splits, output):
    records = []
    models = {}
    fitted_candidates = {}
    report = {}
    selection = splits["selection"]
    calibration = splits["calibration"]
    for name, (features, target, estimators) in candidates().items():
        comparison = {}
        fitted = {}
        for label, estimator in estimators.items():
            inputs = ["per"] if label == "per_linear" else features
            training = splits["train"]
            estimator.fit(training[inputs], training[target])
            values = predict(estimator, inputs, selection, target)
            comparison[label] = {"selection": metrics(selection[target], values)}
            fitted[label] = (estimator, inputs)
        winner = min(comparison, key=lambda label: comparison[label]["selection"]["mae"])
        estimator, inputs = fitted[winner]
        fitted_candidates[name] = fitted
        radius = interval_radius(calibration[target], predict(estimator, inputs, calibration, target))
        models[name] = {"estimator": estimator, "features": inputs, "target": target, "radius": radius}
        report[name] = {"selected": winner, "target": target, "features": inputs, "radius": radius,
                        "candidates": comparison}

    # The estimators and interval widths are frozen before any test-season scoring.
    for name, fitted in fitted_candidates.items():
        model = models[name]
        target = model["target"]
        test = splits["test"]
        for label, (estimator, inputs) in fitted.items():
            report[name]["candidates"][label]["test"] = metrics(
                test[target], predict(estimator, inputs, test, target),
            )
        for split_name in ("selection", "calibration", "test"):
            frame = splits[split_name]
            pred = predict(model["estimator"], model["features"], frame, target)
            result = frame[["season", "player_id", "player", "pos", "stint_teams", "g",
                            "cap_usd", "salary_usd", "salary_cap_pct", "per"]].copy()
            result["split"] = split_name
            result["model"] = name
            result["actual"] = frame[target]
            result["prediction"] = pred
            low = pred - model["radius"]
            result["lower"] = np.maximum(0, low) if name == "M2" else low
            result["upper"] = pred + model["radius"]
            result["actual_minus_prediction"] = result.actual - result.prediction
            result["within_interval"] = result.actual.between(result.lower, result.upper)
            value_sign = 1 if name == "M1" else -1
            result["value_direction"] = np.where(
                result.within_interval, "within_interval",
                np.where(result.actual_minus_prediction * value_sign > 0, "positive", "negative"),
            )
            result["salary_tier_cap_pct"] = salary_tiers(result.salary_cap_pct)
            if name == "M2":
                result["prediction_usd"] = pred * result.cap_usd / 100
            records.append(result)
    predictions = pd.concat(records, ignore_index=True)
    for name in models:
        held = predictions.loc[predictions.model.eq(name) & predictions.split.eq("test")]
        report[name]["test_interval_coverage"] = float(held.within_interval.mean())
        report[name]["test_by_actual_salary_tier"] = {
            str(tier): {**metrics(part.actual, part.prediction),
                        "interval_coverage": float(part.within_interval.mean())}
            for tier, part in held.groupby("salary_tier_cap_pct", observed=True)
        }
        if name == "M2":
            report[name]["test_usd"] = metrics(held.salary_usd, held.prediction_usd)
    output.mkdir(parents=True, exist_ok=True)
    joblib.dump({"models": models, "training_seasons": TRAIN}, output / "models.joblib")
    predictions.to_csv(output / "predictions.csv", index=False)
    return report, predictions, explanations(models)


def explanations(models):
    explanations = {}
    for name, model in models.items():
        estimator = model["estimator"]
        log_target = isinstance(estimator, TransformedTargetRegressor)
        fitted = estimator.regressor_ if log_target else estimator
        if hasattr(fitted, "steps"):
            regressor = fitted.steps[-1][1]
            scaler = fitted.named_steps.get("standardscaler")
            polynomial = fitted.named_steps.get("polynomialfeatures")
        else:
            regressor, scaler, polynomial = fitted, None, None
        features = model["features"]
        if polynomial is not None:
            features = polynomial.get_feature_names_out(features).tolist()
        if hasattr(regressor, "coef_"):
            coefficients = np.atleast_1d(regressor.coef_)
            explanations[name] = {
                "target_transform": "log1p" if log_target else "identity",
                "feature_units": "training_standard_deviations" if scaler is not None else "original",
                "intercept": float(regressor.intercept_),
                "coefficients": dict(zip(features, map(float, coefficients))),
            }
        else:
            explanations[name] = {"constant_prediction": float(regressor.constant_.item())}
    return explanations


def compare(predictions):
    held = predictions.loc[predictions.split.eq("test")]
    directions = held.pivot(index="player_id", columns="model", values="value_direction")
    table = pd.crosstab(directions.M1, directions.M2)
    repeated = {}
    for model, rows in predictions.groupby("model"):
        wide = rows.assign(period=np.where(rows.split.eq("test"), "test", "validation")).pivot(
            index="player_id", columns="period", values="value_direction",
        ).dropna()
        repeated[model] = {
            "players": len(wide),
            "same_direction": int(wide.test.eq(wide.validation).sum()),
            "transition_counts": pd.crosstab(wide.validation, wide.test).to_dict(orient="index"),
        }
    return {"test_model_agreement": table.to_dict(orient="index"), "repeat_players": repeated}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=PHASE1_OUTPUT / "player_seasons.csv")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    splits = split(load_cohort(args.input))
    results, predictions, coefficients = fit(splits, args.output)
    report = {
        "source_sha256": hashlib.sha256(args.input.read_bytes()).hexdigest(),
        "season_end_years": {"train": list(TRAIN), "validation": VALIDATION, "test": TEST},
        "split_rows": {name: len(frame) for name, frame in splits.items()},
        "nominal_interval_coverage": COVERAGE, "models": results, **compare(predictions),
        "coefficients": coefficients,
    }
    (args.output / "evaluation.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8",
    )
    print(json.dumps({
        name: {"selected": result["selected"],
               "test": result["candidates"][result["selected"]]["test"],
               "coverage": result["test_interval_coverage"]}
        for name, result in results.items()
    }, indent=2))


if __name__ == "__main__":
    main()
