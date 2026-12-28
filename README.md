# NBA Player Value

Do NBA teams get what they pay for? A five-season data pipeline and two valuation models, tested on a season the models never saw.

**[Live site](https://abhi119100.github.io/SDVProject/)** · [Model report](docs/phase-2-model-validation.md) · [Data coverage](docs/phase-1-delivery.md)

## Results

Models were fitted on 2021–22 to 2023–24, selected and calibrated on 2024–25, frozen, then scored on 301 player seasons from 2025–26.

| Model | Test error | Always guessing the median | R² |
|---|---:|---:|---:|
| Salary from performance | 3.94 cap points ($6.09M) | 5.78 cap points | 0.568 |
| Performance (PER) from salary | 2.73 PER | 3.33 PER | 0.302 |

A cap point is 1% of that season's salary cap.

**Main limit:** the salary model underpredicts players earning 25% or more of the cap by 10.4 points on average. It should not be used to judge maximum-salary deals, and it does not forecast contracts at signing.

## How it works

1. **Collect:** download five seasons of player, team, playoff and salary data, and record a SHA-256 hash for each file.
2. **Match:** join players across sources. Traded players get one season row, with team stints kept separately. Unmatched and excluded records are listed in audit files.
3. **Filter:** keep players with at least 60% of games played and a matched salary: 1,479 of 2,867 player seasons.
4. **Load:** replace the PostgreSQL tables in one transaction after checking row counts.
5. **Model:** compare each candidate with a median baseline, and choose before looking at the test season.
6. **Publish:** show the results in a React site on GitHub Pages, with pages for the value map, players, model, data and dashboards.

## Stack

Python, pandas, scikit-learn, PostgreSQL, React, Vite, Tableau, Plotly, GitHub Actions

## Run it

Requires Python 3.13 and Node 22.

```sh
# Data and models
python -m pip install -r requirements-phase1.txt -r requirements-phase2.txt
python part_2.py --fetch
python phase1.py --fetch
python phase2.py
python scripts/export_model_results.py
python scripts/export_value_map.py

# Site
npm ci
npm run dev
```

Tests:

```sh
python -m unittest discover -s tests -p test_phase2.py -v
python -m unittest discover -s tests -p test_reference_season.py -v
```

The database tests need `SDV_PHASE1_DSN`. See [Phase 1 delivery](docs/phase-1-delivery.md).

## Layout

| Path | Contents |
|---|---|
| `phase1.py`, `phase1_sources.py`, `load_phase1.py` | Five-season pipeline and database load |
| `phase2.py` | Model training and evaluation |
| `part_2.py` | 2024–25 reference season |
| `sql/`, `tests/`, `docs/` | Schema, tests and reports |
| `src/pages/`, `src/components/` | React site, one file per page |
| `dashboards/`, `data/archive/` | Tableau and Power BI files and data from the original version |

## Background

The original idea was proposed as a three-person project for CSCE 5320, Scientific Data Visualization, at the University of North Texas. Abhijit Sappidi built the five-season pipeline, the models and the site in this repository.

The first version covered 2024–25 only and scored its model on the same players it was fitted to. Its 200-player sample supplies the site's value map, and its Tableau dashboards have their own page, with [its problems documented](docs/phase-1-repository-audit.md).

## Future work

- Team value using full payrolls and playoff results
- Contract length, guarantees and years remaining
- A better model for the highest salaries

## Data sources

[Basketball Reference data via Kaggle](https://www.kaggle.com/datasets/sumitrodatta/nba-aba-baa-stats), [NBA Stats via hoopR](https://github.com/sportsdataverse/hoopR-nba-stats-data), [ESPN salaries](https://www.espn.com/nba/salaries), [2024–25 salaries via Kaggle](https://www.kaggle.com/datasets/ratin21/nba-player-salaries-2024-25). Downloaded data and player-level model outputs are not published here.
