# 2024–25 reference season

Run from the repository root with Python 3.13:

```sh
python -m pip install -r requirements-analysis.txt
python part_2.py --fetch
python -m unittest discover -s tests -v
```

After the first download, `python part_2.py` rebuilds offline. `--raw` and `--output` override the default directories. Each raw CSV's SHA-256 is pinned in the entry point; a changed input fails explicitly.

## Source recovery

Recovered the original [performance dataset](https://www.kaggle.com/datasets/ratin21/nba-player-stats-2024-25-per-game) (Kaggle version 2, per-game, totals and advanced CSVs) and [salary dataset](https://www.kaggle.com/datasets/ratin21/nba-player-salaries-2024-25) (version 1) on 2026-12-16. The local advanced and salary copies in Downloads were byte-for-byte matches to the archived publisher files. The stats listing reports CC0; the salary dataset metadata reports an unknown license. Raw inputs and generated row-level outputs stay local and are not published by the Pages build. Salaries are the source's reported annual amounts; cap hits, salary paid by each franchise and full payroll are outside this dataset.

## Record grain and eligibility

- Use one performance row per player-season. Select the provider's aggregate row when a player has multiple stints, and reconcile its games with the stint sum. Preserve the stints separately without assigning salary amounts to them.
- Names are Unicode-normalized before joining. No persistent NBA IDs are present. A normalized-name collision within a source fails the build. Salary joins use normalized player names, without requiring a team match; salary-team columns are retained as source labels, not verified roster or cap attribution.
- The pinned advanced file has no team column. It lists the full-season record first within each player's group. Check group sizes and compare its TS% with the season totals for every player before using it. The check detects many alignment errors; rounded TS% can tie and is not a universal row identifier. Do not assume the same ordering for another snapshot.
- Identical annual salary amounts across multiple source rows count once. Different amounts for the same player trigger a valuation exclusion. Every salary source row remains available for review, including salary-only names and players below the availability threshold.
- Eligible players need at least 60% of the [82 scheduled regular-season games](https://pr.nba.com/2024-25-nba-regular-season-schedule/), which rounds up to 50. They also need one positive matched salary and the required advanced fields. The legacy 20 MPG and $500,000 cohort restrictions are not applied. Unavailable salaries remain blank, not zero.
- The quadratic salary-to-PER fit is a descriptive legacy baseline with an in-sample score. It does not validate predictions or establish what a player should earn.

## Rebuild results

| Check | Result |
|---|---:|
| Source performance rows | 735 |
| Unique player-season rows | 569 |
| Player-team stint rows | 654 |
| Players with multiple stints | 81 |
| Salary source rows / distinct players | 563 / 517 |
| Players with repeated salary records | 29 |
| Player names matched across sources | 489 |
| Stats without salary / salary without stats | 80 / 28 |
| Eligible / excluded valuation players | 292 / 277 |
| Eligible players with multiple stints | 35 |

All 80 unmatched stats players also fell below the availability threshold, so these are overlapping reasons, not 80 additional exclusions. Luka Doncic is included with 50 games across Dallas and Los Angeles, season PER 24.1, and one annual salary. Dorian Finney-Smith is evaluated using 63 season games rather than his 43-game Lakers stint.

## Review files

Outputs are under `data/output/2024-25/`:

| File | Contents |
|---|---|
| `audit_summary.json` | Source, matching, eligibility and baseline fit counts |
| `unmatched_players.csv` | A player-level record for each source mismatch, in both directions |
| `excluded_players.csv` | All reasons per excluded player, with games, availability and source salary when matched |
| `player_seasons.csv` | One row per performance player, including ineligible players |
| `player_team_stints.csv` | Performance rows by player and team stint, without salary allocation |
| `salary_source_rows.csv` | Full source salary coverage, retaining repeated rows |
| `valuation_baseline.csv` | Eligible players with expected PER and efficiency surplus |

Run `python scripts/export_reference.py` after rebuilding the season to refresh the React comparison data and produce `tableau_performance.csv` and `tableau_performance.twb` in the output directory. The new workbook copy points to the repaired player-season CSV on the machine that ran the export. Regenerate it after moving the checkout. Use `Stint_Teams` to see all teams for a traded player. The performance export includes the original worksheet fields and omits player salaries.

For a local Tableau valuation view, connect to `valuation_baseline.csv` and plot `Salary_Millions` against `PER` or `Efficiency_Surplus`. The original salary workbook has legacy calculations that require review before replacing its data source. The Tableau Public embeds remain available in the website archive.

GitHub Actions checks the React snapshot against the pinned rebuild and runs the reconciliation tests and frontend build on PRs to `main`. A push to `main` can deploy Pages after both jobs pass.
