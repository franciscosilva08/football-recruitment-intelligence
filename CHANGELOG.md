# Changelog

## V1.3.1 — Local review

- Reused one responsive, keyboard-accessible player search dialog across Home, Recruitment, Player Comparison and AI Assistant.
- Added scenario-aware eligibility from the recruitment engine. Search distinguishes playing-time, completeness, position and cohort-size restrictions from shortlist filters.
- Added explicit review before selecting a profile with a lower cohort threshold or adding a comparison competition. Selection failures keep search filters and query available for retry.

## V1.3.0 — Multi-League Recruitment Intelligence

- Replayed both frozen OpenAI corpora at 11/12 strict correctness each. The new generalisation holdout scored 4/6. All 30 live turns preserved scenario integrity. Published the evaluation records and documented the remaining contextual and scope limitations.

- Separated historical identity qualifiers, distinguished scoped read-only analysis from pending recruitment changes, and required evidence for explicit percentile previews and coverage answers. Added bounded citation recovery and verified it in the latest approved live run.

- Preserved the initial OpenAI held-out evaluation and all failed turns. Corrected exclusion wording, club-qualified player lookup and provider evidence sizing.

- Corrected competition intent binding, clarified exclusions and ambiguous requests, and added an offline multi-league assistant evaluation.
- Added explicit club-filter conflict recovery and corrected the eligibility chart to show each cohort's own eligible percentage.

- Added verified ingest for five domestic Wyscout competitions in 2017/18, separate SQLite partitions, provider-native identity, scope-specific ages and coverage.
- Added independent recruitment scope and season selection, within-competition and pooled percentiles, multi-league reports and typed assistant scope proposals.
- Added local review tooling for the React workspace. The original analytical exports, Parejo benchmark and historical Power BI releases are preserved.

## V1.2.1 local review

- Added an empty Home experience, an explicit Parejo demonstration, and a dedicated assistant with structured analytical evidence and confirmation.
- Preserved the historical analytical baseline, offline manual workflow and provider safeguards. Captured desktop and mobile regression evidence.

## V1.2.0 — December 2026

- Added an on-demand recruitment engine using the verified V1.1 complete-case percentile cohorts, all position-specific presets and arbitrary normalized weights.
- Added manual criteria, independent peer comparison, per-feature distance changes, scenario history, undo, restoration and deterministic scouting exports.
- Added a FastAPI and React/TypeScript local workspace, typed analytical tools, bounded transactional assistant orchestration, structured evidence selection and provider-independent OpenAI, Ollama and scripted mock adapters.
- Added isolated provider configuration, usage and estimated-cost monitoring, local-only access, validation, regression tests, an evaluation corpus and browser acceptance journeys.
- Verified the OpenAI Responses integration with a three-case live smoke test, a matched 35-turn provider evaluation and a live Edge demonstration covering confirmation, comparison and report download. Preserved failures and reconciled paid usage in the application ledger.
- Preserved the native V1.1 Power BI deliverables and the MIT and CC BY 4.0 licence scopes. The final review clarified shortlist movement counts and improved recovery guidance. Evaluation confirmation now requires expected arguments, criteria and normalized weights. These corrections were validated offline.

## V1.1.0 — Dynamic Recruitment Intelligence, December 2026

- Added bounded, position-aware dynamic reference scenarios, feature-level percentile and pair score exports, and deterministic eligibility reference logic.
- Added a native dynamic Power BI project using disconnected controls, DAX ranks, independent reference and peer selection, and scenario sensitivity.
- Clarified saved opening selections, active club restrictions, human-readable player identity and consistent effective-criteria context. Talent Identification explores all eligible profiles by age and exposure.
- Optimized DAX feature contributions using intermediate variables and direct cohort-member lookups. The eight equivalent Desktop queries improved from 4.27–5.04 seconds to 182–224 ms.
- Strengthened export inventory and provenance validation, canonicalized the pair-score and JSON serialization, and verified all 633,362 existing pair orders and every available score-threshold decision.
- Expanded to 44 automated tests and 12 Desktop acceptance cases. Added actual native feedback and stable-canvas measurement and maintained portable report generation, native deliverables and licensing.
- Updated user guide, analytical methodology, release evidence and provisional roadmap. The V1.0 data pipeline and published release are preserved.

## V1.0.0 — 19 December 2026

- Released the reproducible Wyscout historical event ingestion, SQLite warehouse, nominal exposure, event metrics, percentile similarity, recruitment eligibility and sensitivity workflow.
- Delivered five native Power BI report pages, standalone report, native PDF, genuine captures and licensed demonstration exports; validated 33 automated tests and independent reproducibility.

See [V1.0 release notes](docs/release-notes.md) and [V1.1 release notes](docs/v1.1-release-notes.md).
