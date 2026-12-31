# Development roadmap

Updated: 23 December 2026. The initial MVP has evolved into an interactive football recruitment intelligence portfolio project. Advanced analytics and AI are proposed subsequent milestones with separate validation gates.

## MVP scope and status

The football question is: which young players in a defined historical comparison population deserve further video review because their measured profiles resemble a selected benchmark? The implemented case uses Valencia midfielder Dani Parejo and historical La Liga 2017/18 data.

| Work increment | Status | Verified deliverable |
| --- | --- | --- |
| 0. Source acceptance | Complete | Wyscout research files pinned; component license evidence, provenance, coverage and limitations recorded |
| 1. Acquisition and relational ingestion | Complete | Automatic cache/download and integrity checks; SQLite source and event model; 380 matches, 628,659 events |
| 2. Playing time and metrics | Complete | Nominal minutes, quarantine rules, 10,515 valid player-match rows, 572 player/club season spells |
| 3. Similarity and shortlist | Complete | Fixed-cohort percentiles, configurable weights, eligibility filters, feature explanations, alternate-weight and threshold sensitivity |
| 4. Exports and Power BI | Complete | Stable CSV and run manifest, five native PBIP/PBIR/TMDL pages; actual Desktop opening, refresh, model checks, slicers, screenshots |
| 5. Release rehearsal | Complete locally | Clean Git snapshot reproduced the default run and all 14 hashed analytical exports; 27 tests passed; all 91 portable report/model files matched and the local path was regenerated |
| 6. V1.0 portfolio release | Published | Final corrections, 33 tests, native Power BI PBIX/PDF, licensed demonstration data, MIT software licence and verified release bundle; public `v1.0.0` tag |

The default result remains 123 reference spells and 27 eligible young candidate spells, using at least 900 valid nominal minutes, age 16–23 on 20 May 2018 and exclusion of Valencia. The scores are exploratory statistical similarity. They support video review and do not establish tactical equivalence, player quality or transfer availability.

The historical baseline is preserved. The next development release is proposed only after the V1.1 quality-assurance and publication gates.

## Current architecture

The implemented stack is Python 3.12 standard library (including SQLite and unittest), TOML configuration, Git, and native Power BI Desktop project definitions. `jsonschema` is optional for online validation of Power BI metadata. The current pipeline has no mandatory ML, LLM or network service dependency beyond authorized data acquisition.

```text
src/football_recruitment/
  ingestion.py       # pinned sources and verified acquisition
  warehouse.py       # relational schema, fixture and event validation
  playing_time.py    # nominal exposure and quarantine
  metrics.py         # reusable event definitions and season aggregates
  similarity.py      # fixed cohort, weights, contributions and ranking
  reporting.py       # run identity, analytical exports and reports
  cli.py             # workflow orchestration
config/               # source and screening settings
scripts/              # PBIP generation and metadata/live-model verification
dashboards/           # native Power BI project and genuine screenshots
tests/                # synthetic analytical tests
docs/                 # source, methodology, architecture and validation
```

Keep the deterministic pipeline independent of presentation. Retain stable source IDs, player/club/competition/season spell keys, explicit definitions, versioned methodology and hashes. The present analysis manifest represents one run; a future multi-run data store needs explicit run-linked keys and versioned contracts before being exposed to AI or additional dashboards. Preserve existing behavior with tests whenever adding new capabilities. Do not introduce empty packages or speculative infrastructure.

## Provisional post-MVP release roadmap

| Version | Proposed deliverable | Acceptance gate |
| --- | --- | --- |
| V1.1 | Dynamic recruitment intelligence | Reproduce V1.0, validate position-aware scenarios and actual report interactions; local review before publication |
| V1.2 | AI-assisted recruitment workspace | Local custom weights, typed tools, structured evidence, provider evaluation, browser validation, independent review |
| V1.3 | Multi-league and multi-season integration | Accept each source's licence and provenance; check fixtures, schema keys, coverage and comparability. Prioritise suitable Portuguese data |
| V1.4 | Machine learning player profiling | Deterministic scaling and clustering, interpretable clusters, dimensionality reduction, stability and independent tactical review |
| V1.5 | Advanced football analytics | Audited spatial event foundations, validated coordinate/action conversion, xG and xT baselines, match-level held-out evaluation and uncertainty |
| V1.6 | Expanded AI-assisted scouting and recruitment intelligence, if justified | Evidence-grounded scouting reports, LLM tool calling and controlled SQL, optional retrieval of documented definitions, numeric validation, hallucination prevention, adversarial and repeatability tests, appropriately licensed local/free models where feasible |

Each version must answer a genuine football or user problem and preserve the deterministic baseline. No advanced feature is implemented in V1.1. Cross-league rankings, tactical roles, forecasts, event models and AI-generated reports require independent evidence and evaluation. See [advanced-analytics-ai.md](advanced-analytics-ai.md) for design boundaries and proposed research gates.

## Status ledger

- V1.0 was published on 19 December 2026 after source, analytical, software and native Power BI validation. The verified historical run is `7c04ee831e1cc471f591`. See [V1.0 release validation](v1-release-validation.md).
- V1.1 dynamic recruitment intelligence was implemented and independently reviewed on 22 December 2026. All 38 then-existing tests, 54 scenarios, 633,362 ordered pairs, 37 analytical export hashes and eight Python-to-DAX scenarios were independently checked. The independent reviewer found only negligible floating-point representation differences and no ranking changes.
- The final release incorporates explicit report defaults, club context, clearer player labels, an all-eligible exposure and age exploration page, strict export provenance and inventory validation, canonical numeric output and optimized feature-contribution measures. See [V1.1.0 final release validation](v1.1-final-validation.md).
- Originally proposed after V1.1: multi-league source discovery and a data-model acceptance plan (now postponed to V1.3). Prioritise appropriate licensed Portuguese football event data, verify versioned source metadata and exact coverage, and reproduce the V1.1 workflow for each accepted competition-season before investigating cross-league comparability. No new source or advanced modelling is included in V1.1.

- Published and publicly verified on 23 December 2026: [Football Recruitment Intelligence V1.1.0](https://github.com/franciscosilva08/football-recruitment-intelligence/releases/tag/v1.1.0). The complete release archive and all five downloadable assets match the published SHA-256 digests. The public tag reproduced the canonical dynamic manifest and all 44 tests; the original V1.0 tag and assets are unchanged. See [the final V1.1 validation record](v1.1-final-validation.md).

## V1.2 revised priority — AI-assisted recruitment application

V1.2.1 is a local UX review milestone covering the Home page, conversation workspace, structured evidence and explicit first-reference confirmation. The published V1.2.0 release and historical analytics remain the benchmark. [V1.2.1 review](v1.2.1/ux-redesign.md)

The owner postponed multi-league and multi-season expansion. V1.2 adds an on-demand custom weighting service, explicit recruitment state, typed tools, local-first FastAPI/React/TypeScript workspace, deterministic exportable reports, provider-independent mock/OpenAI/Ollama integrations, bounded execution, evaluation and security validation. V1.1 Power BI and analytical reproduction remain the verified baseline. Paid model calls and public V1.2 publication require separate owner approval. See [V1.2 architecture assessment](v1.2/architecture-assessment.md).

- V1.2 implementation: local feature branch; on-demand engine, typed API, deterministic reports and React workspace implemented. All 78 Python tests, three browser acceptance journeys, 9/9 scripted cases and 13/13 final real local Qwen3 Instruct development acceptance cases passed. The full V1.1 source pipeline was regenerated with all 38 export hashes identical. See [the final V1.2 review](v1.2/final-review.md). Independent review, paid OpenAI validation and publication require separate acceptance or owner approval.

- Independent-review corrections: exact server-owned proposals require explicit application, read-only controls are available, report commentary is context-bound, and the original session scenario is pinned. Local verification passed 85 Python tests, three browser journeys, nine scripted and thirteen local development cases. The separate twice-run held-out corpus achieved 12/32 strict semantic successes with 32/32 active-scenario preservation before confirmation or on failure. See [the correction report](v1.2/correction-report.md). The corrected package remains local; stronger-model evaluation and live OpenAI acceptance are separate gates.
- Release candidate: matched real-provider evaluation completed on 35 frozen turns. GPT-5.4 mini passed 32 and Ollama passed 25, with scenario integrity in every turn on both. The live Edge conversation and downloaded report were captured. The owner approved publication after independent review and final offline corrections. [Evaluation and failures](v1.2/extended-provider-evaluation.md) · [Release validation](v1.2/release-candidate-validation.md)
