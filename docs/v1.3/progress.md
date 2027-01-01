# V1.3 development record

The local V1.2.1 baseline is tagged `v1.2.1-local-baseline` at `19bf39b`. Its responsive interface includes the dark green palette across all pages. The V1.3 work is isolated on `feature/v1.3-multi-league`. The workspace's untracked editor settings were outside the baseline.

The reference checks passed 104 Python tests and nine scripted assistant turns. The 14 baseline plus 24 dynamic export checks passed for run `7c04ee831e1cc471f591`. The dynamic manifest SHA-256 is `cba705a02f5f20767ab2e016dc340f2dc8a7b0a50ff08670c49f2b12941ec0f6`. The reference scenario contains 123 spells and 27 eligible candidates.

## Architecture findings and acceptance gates

| Area | Finding | Acceptance gate |
|---|---|---|
| Ingestion and database | The legacy CLI and SQLite builder operate on one country, season and age reference date. The pinned source archives hold multiple countries. | Verify each competition's full fixture grid and both event periods, reuse the exposure reconciliation, record quarantines, and publish versioned outputs separately. Verify rerunning a completed import skips it. |
| Profiles and identity | Existing spell keys include competition, season, team and native player ID. Player names are for display. The loader explicitly rejects mixed snapshots. | Preserve source IDs and baseline spell keys. Make provider scope and competition-season discoverable, and keep identity mapping explicit. |
| Engine and API | Population caches use one set of rows. API and assistant tools have no candidate competition choice. | Make the candidate scope and observation periods explicit and validate them before scoring. Reconcile cross-league rankings and retain the original Parejo results. |
| Frontend | Home, search, filters and labels assume La Liga. | Keep the responsive Home and assistant, show competition and season in results, and exercise the manual and contextual workflows with browser tests. |
| Presentation | The existing Power BI report documents the earlier single-league milestone. | Preserve the published reports and documentation. Use the React and TypeScript application for V1.3 analysis, visualisations and evaluation. |

Implement source acceptance and ingestion first, then connect the analytical engine and application. Benchmarks, relocated installation and the web application review archive follow functional validation.

## Implemented milestones

- Imported all five domestic 2017/18 competitions from the verified offline cache. The expected 1,826 fixtures and 3,071,395 events reconcile. The catalog contains 2,691 profiles and 49 quarantined team-matches.
- Added competition-season filtering, dual percentile modes, typed assistant filters and report scope. The original Parejo scenario still returns 123 cohort profiles, 27 eligible and Fabián first at 69.61480682459036. All-five search returns 579 cohort profiles and 141 eligible under the same exposure and age settings. Normalisation changes the leading player.
- The production frontend builds. Initial browser testing exposed ambiguous legacy demonstration names once more leagues were loaded. The scripted example now resolves those named profiles in La Liga. The offline browser suite and the targeted competition filter and proposal workflow passed.
- The scope adjustment designates the web application as the primary analytical platform from V1.3. New Power BI definitions and exports are outside the review. The previous Power BI releases remain historical evidence.

The implementation checkpoint is local commit `5e23ad4`. The [validation report](validation.md) records the release review checks and limitations. The review ZIP and its checksum are placed in the local `data/releases/` directory.

The [independent-review corrections](independent-review-corrections.md) cover explicit candidate and reference roles, exclusions, ambiguous requests, club membership reconciliation and eligibility proportions. The V1.3 scripted corpus and a separate proposed OpenAI held-out plan are available for review. The [V1.4 provider migration](v1.4-provider-migration.md) documents namespace and equivalence prerequisites.

The approved [OpenAI held-out evaluation](openai-heldout-review.md) scored 7 of 12 with scenario integrity in all 12 turns. The subsequent candidate supports additional exclusion wording, keeps explicitly selected league scope in pooled previews, resolves club-qualified player queries and bounds provider evidence more tightly. The original paid results are retained. The corrected implementation was verified offline and awaits another approved live evaluation before publication.

The [next live validation](live-gate-2-review.md) froze its independent corpus before running either evaluation. The original repeat scored 10 of 12 and the independent corpus scored 7 of 12 under exact checks. Both preserved scenario integrity throughout. Combined estimated spend was USD 0.10212825 under the shared USD 0.30 cap. V1.3 remains below the live acceptance gate.

The reliability candidate adds typed historical identity qualifiers, scoped read-only ranking, operation-specific evidence and one bounded correction. The disputed snapshot alias was independently replayed offline with equal full evidence. The strict live result stays at 7 of 12. The updated candidate is local and awaits separate paid-evaluation approval. [Reliability refinement](assistant-reliability.md) · [Offline results](validation.md) · [Proposed live validation](reliability-live-validation-plan.md).

The approved reliability validation achieved 11/12 strict on each frozen replay and 4/6 on the six-turn generalisation sample. All 30 turns preserved scenario integrity. The live audit observed successful evidence recovery and recorded the remaining contextual dispatch and peer competition-scope limitations. Estimated spending was USD 0.145359 against USD 0.30 authorised. The V1.3.0 approval candidate is local. [Live results and diagnostics](live-gate-3-review.md) · [Release approval brief](release-approval.md).

The owner approved V1.3.0 after reviewing the live results and approval archive. The published release uses the sanitised public repository history. The milestone ends with a complete release archive, checksums and verified historical Power BI baselines. V1.4 starts with source acceptance for additional providers and seasons. [V1.3.0 release](https://github.com/franciscosilva08/football-recruitment-intelligence/releases/tag/v1.3.0) · [V1.4 migration design](v1.4-provider-migration.md).
