# Phase 1.1 — Repository and dataset audit

Audit date: 2026-12-16. Scope: the local ProjectSDV checkout, existing CSVs, Python code, React source, Tableau workbook XML, proposal PDF, presentation text and Power BI archive structure. No original data or application source was changed. This report records local evidence, not independent verification of salaries or NBA statistics against upstream providers.

> Files have since moved: original CSVs are in `data/archive/`, and Tableau and Power BI workbooks are in `dashboards/`. The presentations and proposal were removed. File names below are the originals.

## Assessment

Reuse the existing application and visualization designs. Preserve the current analysis as a historical baseline, but rebuild its ingestion, identity resolution and analytical tables before extending the findings. The repository is a functioning static presentation of a one-season analysis, not yet a reproducible multi-season analytics pipeline.

## Dataset inventory and measured quality

| Asset | Verified contents | Reuse decision |
|---|---|---|
| `nba_stats_cleaned (1).csv` | 590 rows, 32 columns, 481 distinct player names. 73 aggregate rows labelled `2TM`/`3TM`, alongside team-stint rows. All games counts >=15. | Preserve as a legacy source snapshot. Separate season totals from stints before analysis. |
| `nba_stats_salaries_merged_with_pvi.csv` | 200 rows, 43 columns, 200 distinct player names, 30 team codes. G>=40, MP>=20. | Reusable regression baseline and reconciliation fixture, not complete league coverage. |
| `src/data/players.json` | 53 selected players stored as positional arrays. All numeric fields compared with the merged CSV agree to within 0.011, allowing display rounding. | Reuse comparison interface, generate its data from the analytical export. |
| Two `.twb` files | Existing performance and salary-efficiency dashboard definitions. | Reuse worksheet/dashboard designs after reconnecting and correcting data grain. |
| `.pbix`, two `.pptx`, proposal PDF | Existing presentation and dashboard assets. Power BI ZIP structure is readable. | Reuse storytelling/layout material after checking claims. Power BI engine and embedded model were not validated. |
| Two Plotly HTML copies | Root and public copies have identical SHA-256 hashes at audit time. | Reuse chart designs. Publish from one generated artifact to prevent drift. |

Both CSVs have zero exact duplicate rows and zero duplicate `(Player, Team)` keys. That does **not** make the 590-row file unique at player-season grain. Retaining each traded player's aggregate row and each nontraded player's sole row produces 481 records. Of those, 205 meet G>=50 and MP>=20 before salary matching and metric completeness checks. This is an audit calculation, not an approved replacement dataset.

Missing values in the cleaned CSV: 19 `3P%`, four `FT%`, two `PER`, two `USG%`. The missing advanced metrics belong to the visibly corrupted names `Nikola JoviÄ…` and `Tidjane SalaÃ¼n` (exact encoded strings remain in the source). The merged CSV has four missing `3P%` values and no missing PER/USG%. Attempt counts must determine whether shooting percentages are undefined or genuinely missing; do not replace all blanks with zero.

Neither CSV carries an explicit season, season type, stable player ID, stable team ID, source record reference, retrieval date or salary-definition metadata. The 2024–25 period comes from filenames/documentation and surrounding artifacts, not a season column.

## Verified reusable components

- React/Vite application, reusable section and player-card components, comparison interaction and custom hooks. `npm run build` passed: 50 modules transformed. This verifies compilation, not browser layout, remote embeds or accessibility.
- Existing PER, salary, expected PER, surplus, PVI and ranking columns as a traceable historical baseline. Recomputed surplus, PVI, ranks and value labels match the saved 200-row dataset.
- Existing salary scatter, surplus scatter, leaderboard and team-comparison chart designs.
- Performance dashboard and salary-efficiency dashboard layouts. The existing salary workbook explicitly calculates `{ FIXED [Team] : AVG([Efficiency_Surplus]) }`.
- Existing limitations and research narrative as a starting point. Preserve the problem of financial investment versus performance and the final P1–P7 scope.

## Fixes required, in priority order

### 1. Restore reproducibility

`python part_2.py` fails at line 100 with `NameError: name 'merged' is not defined`. Ingestion, cleaning, fitting and CSV export are commented out. The commented code requests `nba_stats_cleaned.csv`, while the checkout contains `nba_stats_cleaned (1).csv`. Its raw salary input `NBA Player Salaries_2024-25_1.csv` is absent. The final `display(...)` also assumes notebook facilities.

There is no Python dependency manifest, ingestion CLI, checked-in notebook, model artifact, data-validation suite, database schema or migration. The existing Colab link is a reference, not a locally reproducible pipeline. The GitHub workflow builds/deploys the frontend only, and `.github/` was already untracked at audit start.

### 2. Resolve traded players and joins

The documentation says traded players were consolidated, but the stats file retains both aggregate and stint rows. The code inner-joins normalized name plus team. Aggregate labels `2TM`/`3TM` cannot match ordinary salary-team codes. Its player-only fallback activates only if fewer than 100 rows match, so a large but incomplete join can silently pass.

Only two of the 73 names with aggregate rows occur in the merged dataset: Dorian Finney-Smith and Javonte Green. Their merged records use LAL/43 games and NOP/50 games respectively, rather than their full-season 63 and 68 games. Luka Doncic, Anthony Davis, De'Aaron Fox, Zach LaVine and Jimmy Butler are absent. The missing raw salaries prevent proving the cause of each exclusion; join structure and team-stint filtering are confirmed risks, not a complete exclusion reconstruction.

Maintain separate player-season and player-team-stint facts. Use provider IDs with an explicit crosswalk. Preserve aggregate rows for league player evaluation and stint records for team attribution. Do not assign a traded player's full annual salary to every team. The current advanced metrics also repeat across some aggregate/stint records; verify their original grain before treating them as team-specific performance.

### 3. Apply the agreed eligibility rule explicitly

The existing rule is >=40 games, >=20 MPG and >=$0.5M. The new minimum is 60% regular-season availability. With an 82-game denominator, this requires at least 50 games. Nineteen current model rows fail that requirement, leaving 181 before repairing coverage and refitting. Eight of the 53 comparison players fall into that excluded set.

Examples include Wembanyama (46), Mark Williams (44), Banchero (46), Porzingis (42) and Paul George (41). Finney-Smith illustrates why the rule must use full-season games rather than one stint. Historical and live eligibility need different, explicit denominators. Keep all salary records in financial tables even if a player is ineligible for the valuation cohort; injured-player costs still affect team payroll. Decide separately whether the old MPG and salary floors remain appropriate.

### 4. Correct model and published claims

An independent NumPy least-squares reconstruction on the saved 200 rows gives:

| Check | Reproduced result |
|---|---:|
| Salary/PER Pearson correlation | 0.547881 |
| Linear training R² | 0.300173 |
| Quadratic training R² | 0.300205 |
| Maximum quadratic prediction difference from saved Expected_PER | <9e-14 |

With salary `s` in millions, the saved curve is `12.6856729274 + 0.1628632406*s + 0.000127782493*s²`. This reproduces the old model; it does not validate future predictions. The quadratic adds only about 0.000032 in training R² over the linear baseline. The current code fits and scores on the same observations. No independent validation or uncertainty estimates are implemented. M2 salary valuation and the prior conversation's enhanced Ridge experiments are not implemented in this checkout.

| Published claim | Local evidence and required correction |
|---|---|
| 590 players analyzed | 590 records, 481 distinct names in stats; 200 names in salary model. State each population accurately. |
| R² approximately 0.25; 75% unexplained | Saved model reproduces R²=0.300205, approximately 70% unexplained **within this training sample**. Neither figure establishes that scouting causally determines contract value. |
| Seven of top ten surplus players are centers | Correct for the saved 200-player dataset: seven of ten are labelled C. (An earlier version of this audit said six.) Rankings differ after the cohort repair. |
| 40% of max-contract players have positive surplus | 24/50 (48%) of players in the code's >=$25M tier have positive surplus. That tier does not identify actual max contracts. Actual contract eligibility and cap-relative salary are missing. |
| PER/scoring r=0.72 and usage/scoring r=0.68 | On 590 records: 0.6252 and 0.7888. On 200 model records: 0.7637 and 0.9120. Neither supplied population reproduces those claims. They also appear in the original proposal, which is not evidence of a completed calculation. |
| Assists/team offensive efficiency r=0.56 | Team offensive-efficiency data is absent from both CSVs. Cannot reproduce. |
| PG 10.52 PPG; C 8.63 PPG | Reproduces on the 590 mixed-grain records, but should be recomputed on the intended population. |
| OKC highest, WAS lowest average surplus | Reproduces in the filtered 200-player sample: +2.217 and -2.049. This does not establish whole-roster payroll efficiency. |

Salary-tier and surplus cutoffs are explicit heuristics, not validated player-role or contract-quality definitions. PVI=(PER+USG%)/salary reproduces numerically but combines distinct concepts with arbitrary weights and strongly favors small denominators. Retain it as an exploratory legacy indicator, pending sensitivity checks, rather than a validated dollar-value estimate. Higher usage alone is not necessarily better performance, despite the comparison UI highlighting larger values.

### 5. Repair team financial analysis

`part_2.py` sums salaries only from the selected 200 players and labels that sum `Total_Payroll_M`. These are partial selected-player salary totals, not verified team payroll. Team groups contain only 4–9 players. An unweighted average PER/surplus across that group does not measure team wins or competitive return.

Collect complete roster costs and separately defined payroll/cap/tax measures. Reconcile team totals to a source control. Add team outcomes and test relationships without presenting correlation as causation.

### 6. Reconnect dashboards and generate presentation data

The Project 1 Tableau workbook references a local `nba_stats_cleaned.csv`, absent from this checkout. Project 2 points to the existing merged CSV in this workspace. Both workbooks reference temporary Tableau `.hyper` extracts not packaged in the repository. Reconnect to canonical exports and package or rebuild extracts. Workbook XML inspection does not establish successful Tableau refresh.

The frontend comparison JSON agrees with its CSV baseline but is a curated 53-player subset, has no season/eligibility metadata, and has no generation step. Most narrative statistics are hardcoded in components. Generate data and headline summaries from one versioned analysis output, including sample definition and model version.

## Missing data mapped to the roadmap

| Need | Present | Missing before credible analysis |
|---|---|---|
| Five completed seasons | Legacy 2024–25 processed exports | 2021–22, 2022–23, 2023–24 and 2025–26 stats and salary snapshots; original 2024–25 sources and collection metadata. |
| Identity and provenance | Names and mixed provider team abbreviations | Player/team/season IDs, source crosswalks, encoding corrections, raw snapshots, retrieval dates, licenses and exclusion logs. |
| P1 performance versus value | PER, per-game box score, salary and surplus | Complete season-level player coverage and consistent eligibility. |
| P2 contract efficiency | One-season annual salary amount | Salary/cap-hit definitions, cap normalization, contract dates/duration, years remaining, guarantees/options, experience and contract category. |
| P3 role overperformance | Position, G, GS, MP, USG% | Explicit role methodology, peer groups, historical role changes and suitable role/context features. Some useful features can be derived from existing columns. |
| P4 roster construction | Selected-player team groupings | Full rosters, roster stints, complete costs, payroll concentration/depth and regular-season/playoff outcomes. |
| P5 postseason value | No identified postseason dataset | Separate postseason box scores, minutes, possessions, opponents and sample sizes linked to regular-season players. |
| P6 hidden contributions | Steals, blocks, assists, rebounds | Verified advanced impact measures and definitions, including offensive/defensive splits where available. Lineup-adjusted modeling would additionally need possession/lineup data; it is not required merely to ingest an existing impact metric. |
| P7 payroll efficiency | Partial salary sums, mean surplus | Complete team financial measures, wins/losses, team games played, net/offensive/defensive ratings and postseason results. |
| Availability | G and per-game MP | Team-season game denominators and live as-of dates. Injury reasons are useful explanatory context, not necessary just to compute availability. |
| Validation | In-sample legacy model | Time-separated training/validation/test tables, fit artifacts, baselines, tier-level errors and reproducible uncertainty evaluation. |
| Live application | None in local data | Separately timestamped 2026–27 snapshots after historical pipeline is established. |

The proposed historical split remains a plan: 2021–22 through 2023–24 training, 2024–25 validation and 2025–26 testing. Current exports cannot implement it. Prior conversation claims about live statistics, impact values and enhanced-model results are not verified by their appearance in chat.

## Recommended implementation sequence

1. Preserve the existing exports and capture source metadata. Recover the raw salary CSV and original cleaning/notebook code where available.
2. Define season totals, team stints, salary amounts and payroll measures. Establish stable IDs and team crosswalks.
3. Restore a deterministic CLI pipeline with dependencies and a join/exclusion report. Separate source, staging and analytical outputs.
4. Repair 2024–25 as a reference season. Require unique intended keys, explicit missing-value policies, resolved trade handling and eligibility flags. Reconcile full payroll separately from the valuation cohort.
5. Collect the remaining four historical seasons to the same contract, then load PostgreSQL and produce Tableau-ready exports.
6. Recompute all findings and exploratory dashboards. Preserve the old polynomial model as a baseline for Phase 2, with temporal validation still to be performed.

## Verification boundaries

Executed CSV profiling, formula/rank/label reconciliation, independent regression reconstruction, frontend JSON comparison, Tableau XML inspection, proposal/presentation text extraction, Power BI archive inventory, Python entry-point execution and frontend production build. Initial build was blocked by sandbox process-spawn restrictions; the approved rerun passed. Python execution failed with the confirmed undefined variable. No browser interaction, live Tableau refresh, Power BI model execution, source-site verification or external-data ingestion was performed. Existing untracked `.github/` content was left intact.
