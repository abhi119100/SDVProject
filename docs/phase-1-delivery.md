# Phase 1 delivery

Phase 1 covers the five completed NBA seasons from 2021–22 through 2025–26. The build produces analysis-ready tables, source and exclusion audits, a PostgreSQL schema, and local exploratory dashboards. The original 2024–25 analysis remains available through its reference-season pipeline.

## Rebuild and review

From the repository root with Python 3.13:

```powershell
python -m pip install -r requirements-phase1.txt
python phase1.py --fetch
python explore_phase1.py
```

Run `python phase1.py` for an offline rebuild once the inputs exist in `data/raw/phase1` and `data/raw/2024-25`. The build writes to `data/output/phase1`. Both data directories are ignored by Git. `sources.json` records the URL and SHA-256 for each downloaded input, including every ESPN page. The 2024–25 salary CSV is separately verified against the hash in `part_2.py`. The team payroll pages and ESPN HTML can change upstream. Retain a raw cache when reproducing an earlier run.

With a dedicated PostgreSQL 17 database, set `SDV_PHASE1_DSN` to its connection URI and run:

```powershell
python load_phase1.py
python -m unittest discover -s tests -p test_phase1.py -v
```

The loader replaces the tables in the dedicated `sdv_phase1` schema in one transaction. It checks that eligible counts match the CSV audit before committing. Query `sdv_phase1.valuation_cohort` for eligible observations or `sdv_phase1.player_seasons` for the full population.

On relevant PRs, GitHub Actions exercises all five seasons with generated provider-format files, PostgreSQL, and dashboard exports. This check uses no live salary pages. Use the workflow's manual `live_sources` option to attempt the real-source rebuild on a runner, or use the local commands above when provider pages are unavailable from GitHub Actions.

## Coverage

| Season | Player seasons | Matched salaries | Eligible | Team stints | Teams | Playoff players |
|---|---:|---:|---:|---:|---:|---:|
| 2021–22 | 605 | 468 | 291 | 715 | 30 | 217 |
| 2022–23 | 539 | 473 | 296 | 609 | 30 | 217 |
| 2023–24 | 572 | 452 | 299 | 657 | 30 | 214 |
| 2024–25 | 569 | 489 | 292 | 654 | 30 | 219 |
| 2025–26 | 582 | 456 | 301 | 661 | 30 | 230 |
| **Total** | **2,867** | **2,338** | **1,479** | **3,296** | **150** | **1,097** |

- `player_seasons.csv` uses one Basketball Reference player ID per season. The NBA ID is recorded when the crosswalk resolves. `team_stints.csv` preserves performance by team without assigning full annual salaries to each stint.
- `team_seasons.csv` joins 30 team results per year with independently reported team payroll figures and roster minutes. The roster concentration measure is the share of team minutes played by its three busiest players.
- `playoff_players.csv` holds postseason totals with NBA player IDs. Three players have no matched regular-season row and remain in the postseason table. Play-in games are outside the postseason comparison.
- `salary_observations.csv` preserves source rows and reported salaries. `salary_join_audit.csv`, `regular_source_audit.csv`, `playoff_join_audit.csv`, and `valuation_exclusions.csv` identify unmatched records, source differences, and exclusions.
- Availability uses season games divided by the 82-game schedule, capped at 100%. This preserves actual games for Mikal Bridges and Buddy Hield, who exceeded 82 after being traded. Valuation requires at least 50 games, a matched positive annual salary, and PER and usage fields. Salary as a percentage of the cap uses nominal reported salary divided by that season's league cap.

## Sources and limitations

- Regular-season box scores and advanced stats use the pinned [Basketball Reference-derived Kaggle snapshot](https://www.kaggle.com/datasets/sumitrodatta/nba-aba-baa-stats/versions/58). Postseason data, team ratings, standings and regular-season cross-checks use [NBA Stats via hoopR](https://github.com/sportsdataverse/hoopR-nba-stats-data/tree/33358e35e1013b6165d5f779f337575704602506). The verified regular-season discrepancies are visible in the audit. Metrics such as DBPM come from the regular-season source and remain in their original units.
- The 2024–25 salary source is the [reference export](https://www.kaggle.com/datasets/ratin21/nba-player-salaries-2024-25). The other seasons use ESPN’s season-specific salary tables. Salary records without supported matches remain in the audit. The pipeline reports annual salary and does not infer franchise-level payment allocation, guarantees, or contract options. [ESPN salary tables](https://www.espn.com/nba/salaries/_/year/2024)
- For 2021–22, payroll is Spotrac team salary as reported by Boardroom at the end of the regular season. For 2022–23 through 2025–26, payroll uses SalarySwish's historical team cap hit. Compare payroll within season, since the definitions differ. Those sources provide team totals, not a complete player-level cap ledger for salary concentration. [Boardroom](https://boardroom.tv/nba-team-salaries-2022/) · [SalarySwish](https://www.salaryswish.com/past-team-payrolls)
- League cap values use the [NBA’s announced salary caps](https://pr.nba.com/tag/salary-cap/). The underlying source terms and the unknown license of the 2024–25 salary CSV were not independently cleared for redistribution. The generated data and salary exploration are local outputs.

## Exploratory dashboards

Open `player_exploration.html`, `playoff_exploration.html` and `team_exploration.html` from the output directory. They work offline and include view-level notes on the cohort and measures. `exploratory_results.json` provides the season-level descriptive statistics. Correlations and playoff differences are exploratory. The time-separated valuation models belong to Phase 2.

The `tableau/<ending-year>/` directory contains a performance workbook and its connected CSV for each season. For example, open `tableau/2026/tableau_performance.twb` in Tableau Desktop Public Edition for 2025–26. These workbooks use the existing performance layout and local file connections. Regenerate them after moving the workspace. For a five-season Tableau salary, playoff, or team view, connect to `player_seasons.csv`, `playoff_players.csv`, or `team_seasons.csv` as appropriate and use the season as a filter. The local Plotly dashboards provide those multi-season views directly.
