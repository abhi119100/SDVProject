# Project context and agreed workflow

Updated: 2026-12-16.

Phase 1 now has a five-season build, a verified PostgreSQL load, and local exploratory dashboards. See [Phase 1 delivery](phase-1-delivery.md) for coverage and the remaining source limitations. It is merged.

Phase 2 now has both temporal valuation benchmarks and a held-out evaluation. See [Phase 2 model validation](phase-2-model-validation.md) for the results and limits. It is merged, and the site shows the held-out results.

Roster construction, postseason value, hidden contributions and payroll efficiency are future work, outside the finished project.

## Goal

Enhance the existing NBA Contract Valuation and Performance Analytics project into a reproducible analytics pipeline and portfolio product with Tableau dashboards, an existing React frontend, recruiter visibility and potential commercial applications. Follow the final P1–P7 research framework and three-phase roadmap from the imported ChatGPT discussion. Findings must be reproducible rather than assumed correct from prior chat.

## Current state

Phase 1.1 audit is complete. See `phase-1-repository-audit.md` for findings on the original implementation. The repaired 2024–25 pipeline yields 569 player-season records and 292 eligible valuations. The React reference-season view and generated local Tableau performance workbook use the repaired data. The Tableau Public embeds and earlier React analyses are archived. See `2024-25-reference-season.md` for reproduction and source details.

## Reference-season implementation scope

Repair 2024–25 as the reference season before expanding historical coverage:

1. Recover original performance, advanced-stat and salary inputs where possible. Record source provenance, retrieval dates, definitions and limitations. Do not invent missing values or silently substitute sources.
2. Separate full-season player totals from player-team stints. Preserve traded players in player-season valuation and handle team attribution separately. Use stable identities and explicit mappings. Do not double-count full annual salaries across teams.
3. Apply minimum 60% regular-season availability using an explicit team-season denominator. An 82-game completed season requires at least 50 games. Evaluate traded players using full-season games, not a single stint. Retain ineligible players in financial coverage tables and explain valuation exclusions. Do not silently assume the old MPG and salary floors remain approved.
4. Restore a reproducible pipeline with dependency definitions, deterministic outputs and appropriate data checks.
5. Produce reviewable reports listing unmatched and excluded players with specific reasons, plus join counts, source coverage and reconciliation results.
6. Recompute the analytical baseline and preserve the original presentation exports as a historical snapshot. Expanding to other seasons and reviewing the Tableau salary workbook remain follow-up work.

## Git, review and publishing preferences

- The user clarified that commits and pushes come **after** the implementation and verification. Perform the repair locally first and leave the changes available for review.
- Keep subsequent implementation reviewable in a pull request. Default to a draft PR on a `codex/` branch unless the user specifies otherwise.
- The user wants to inspect and review the PR before the eventual push/merge and live update. Distinguish pushing a review branch from merging into the deployment branch. Do not merge or deploy based only on this statement of the eventual goal.
- Use GitHub Actions for repeatable validation and the existing GitHub Pages deployment workflow. Actions run checks/builds/deployment; they do not replace the user's commits and pushes. Avoid automatic source-changing commits unless separately requested.
- The intended final outcome is a reviewed and merged change that updates the live GitHub Pages site. Verify the repository's actual default branch, Pages configuration and workflow before implementing publishing changes.

## Communication

Keep answers concise and evidence-based. Use relevant installed skills when useful, without forcing unrelated workflows. Separate verified calculations, hypotheses and unavailable evidence. Do not claim persistent account-wide memory: this file is durable project context in the repository.
