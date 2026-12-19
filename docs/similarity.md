# Historical recruitment screening

## Case study

As a hypothetical 2018 recruitment exercise, explore younger midfielders in La Liga with measured profiles resembling Valencia's Dani Parejo (Wyscout player 3286; team 674). The research question is about midfield ball progression and chance creation while accounting for shooting and defensive involvement. It represents a realistic exploratory succession-screening question that can be transferred to other clubs with accepted data. There is no claim Valencia had such a recruitment need. Parejo was chosen because his validated 3,007 nominal minutes provide substantial exposure and his observed profile includes 22.39 completed forward-progression proxy passes and 1.05 chance-creating actions per 90. He was 29 at the reference date. The interpretation of the results remains conditional on the broad nominal MID grouping.

## Configuration and algorithm

The TOML configuration specifies competition/season, historical age date, benchmark player and club IDs, position group, minimum minutes, age bounds, included/excluded clubs, top-k, feature weights and sensitivity thresholds. Change these settings and rerun `run.ps1`; no manually edited statistics are used. Each player/club spell is identified by competition ID, season ID, team ID and player ID. The comparison unit is the spell, so a transfer can produce multiple candidate spells if each satisfies the filters. The benchmark player is always excluded from candidates, including other club spells.

1. Construct the reference cohort of the specified nominal position group with at least the minimum minutes, positive exposure and complete finite positively weighted features. A configured zero-weight feature is inactive: it does not affect cohort eligibility, percentile calculation, contributions or equal-weight sensitivity. The benchmark must identify one valid spell. The cohort has no candidate-age or club filter.
2. Convert each feature to a percentile using the average rank for ties, `100 * rank / n`. Percentile ranks represent the relative measured profile, not a quality judgement.
3. Normalize nonnegative weights to sum to one. Compute `similarity = 100 - sqrt(sum(weight * (candidate_percentile - benchmark_percentile)^2))`. Identical profiles score 100. The feature contribution is the weighted squared gap; contributions sum to squared distance, not to the final score. Signed gaps preserve direction. A higher score means a smaller distance on the selected features. There is no validated suitability cutoff.
4. Apply age and club rules after scaling. Rank eligible spells deterministically by descending score, then stable player and team IDs. Export the entire comparison population, all feature contributions and the first top-k candidates.
5. Repeat with equal weights on baseline active features, omit each positively weighted feature in turn (renormalize remaining weights, keep the same feature-complete cohort), and recompute the reference population at alternative minute thresholds using the same baseline active features. The fixed cohort isolates the effect of feature weights from the effect of missing observations. In particular, a spell missing a baseline positive-weight feature stays excluded when that feature is omitted. Compare candidate top-k overlap and rank shifts on common spells; absent alternative candidates retain null ranks. Alternative weights and cohorts are recorded in the exports.

## Midfield profile

| Feature | Weight | Rationale |
| --- | ---: | --- |
| Progressive completed passes per 90 | 30% | Central ball-progression emphasis; custom forward-distance proxy |
| Chance-creating actions per 90 | 25% | Assist or key-pass tagged events |
| Shots per 90 | 15% | Attacking involvement |
| Interception tags per 90 | 15% | Defensive intervention volume proxy |
| Ground duel win percentage | 15% | Ground-duel outcome profile |

Weights express an exploratory midfield role hypothesis and are not fitted to outcomes. The 0.92 correlation between passing volume and the progression proxy motivated leaving total passes out; pass accuracy also remains available for context. This feature selection and its weights were designed for the demonstrated nominal MID recruitment profile. Other position groups require their own football rationale, features, weights and validation. No causal inference or prediction is made. Team possession, match state, pressing duties, league context and tactical assignments are not adjusted. Minimum minutes reduce exposure instability but do not establish confidence intervals. The model omits tracking, true position intervals, contract, availability and transfer prices. Scouts should inspect match footage and role fit, especially candidates such as nominal midfielders with wider attacking roles.

## Real-data results

At least 900 valid nominal minutes, age 16–23 on 20 May 2018, Valencia excluded: 123 comparison spells and 27 eligible candidate spells, no incomplete selected feature values. The shortlist contains ten spells. Fabián (Real Betis, 69.61), Marco Asensio (Real Madrid, 69.31) and Pablo Fornals (Villarreal, 63.04) lead the configured screening. The values express relative distance on five variables, not a percentage of talent or transfer readiness. In particular, Marco Asensio's inclusion illustrates the limitation of the broad position label.

Equal weights retain 9/10 top candidates, with maximum rank movement of seven places; omitting the progression proxy retains 3/10, with movement up to 19 places. Minimum exposure of 600 and 1,200 minutes yields 29 and 23 eligible spells, respectively, with 9/10 overlap in each scenario. This dependence on the progression metric is a material modelling assumption. Use the feature explanations and alternative ranks alongside the primary shortlist. A formal validation of tactical equivalence against independent scouting labels remains future work.

## Verification

The original 27 automated tests passed and two full offline executions produced identical analytical manifests. The final review extended the suite to 30 tests and verified all 123 scores independently using pairwise average-rank percentiles, with maximum score error below `1e-10`. All 14 current export hashes were checked; 13 matched the original run byte for byte and `players.csv` changed only to omit unnecessary birth-date and nationality fields. All ten shortlist rows met the configured age, club and exposure filters; the benchmark scored 100. As a real-data configuration check, lowering maximum age to 21 and top-k to 3 in a temporary output folder kept the 123-spell reference cohort unchanged, produced eight eligible spells and exported three candidates. The SQLite integrity and foreign-key checks passed. In match 2565556, an independent event query counted 72 passes for Parejo, matching the player-match fact (69 completed, 90 minutes). These checks establish computation and reproducibility; predictive suitability requires independent football validation.

## Output contract

The configured export folder contains `player_season_stats.csv` (one row per spell), `player_match_stats.csv` (one valid participated spell per match), `players.csv`, `teams.csv`, `matches.csv`, `analysis_run.csv`, `comparisons.csv` (one row per reference spell), `contributions.csv` (one row per reference spell/feature), `shortlist.csv`, `sensitivity_summary.csv`, `sensitivity_ranks.csv`, `exposure_issues.csv` and `quality.csv`. `recruitment_report.md` describes the historical screening and includes source attribution. `analysis_manifest.json` records the run ID, source SHA-256 values, normalized weights, configuration, methodology version and per-export SHA-256 hashes. Run ID derives from the source hashes, competition metadata, config and methodology version; increment the methodology version when algorithms change.

The underlying SQLite tables and views are documented in [metrics.md](metrics.md). Generated files remain ignored by Git. The review ZIP includes the licensed processed CSVs and manifest. The player dimension omits exact birth dates and nationality; the historical age used in screening remains in the season profile. A new analytical run stages the exports and publishes the manifest last. The report setup checks all imported file hashes before configuring refresh. The workflow assumes one writer at a time; an interruption during individual file replacement requires regenerating the exports before refreshing the report.

For V1.0, methodology version 1.1 explicitly handles inactive features and fixed-cohort sensitivity. All 13 CSV files match the prior independently reviewed results after excluding run/version identifiers. See [V1.0 release validation](v1-release-validation.md).
