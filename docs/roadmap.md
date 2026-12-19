# Development roadmap

Updated: 19 December 2026. The owner approved the initial MVP and has described a long-term Football Intelligence platform. The priority remains the application-ready portfolio release. Advanced analytics and AI are proposed subsequent milestones with separate validation gates.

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
| 6. V1.0 portfolio release | Approved for public release | Final corrections, 33 tests, native Power BI PBIX/PDF, licensed demonstration data, MIT software licence and verified release bundle |

The default result remains 123 reference spells and 27 eligible young candidate spells, using at least 900 valid nominal minutes, age 16–23 on 20 May 2018 and exclusion of Valencia. The scores are exploratory statistical similarity. They support video review and do not establish tactical equivalence, player quality or transfer availability.

The local deliverable has passed its technical and reproducibility checks. Future phases will extend the validated historical case after release.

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

## Post-MVP milestones

The long-term objective is an independent AI-powered Football Intelligence platform that demonstrates software engineering, data engineering, analytics, BI, machine learning and modern AI application development. Each increment should answer a concrete football question, demonstrate measurable correctness and remain explainable during interviews.

| Phase | Deliverable | Acceptance gate before advancing |
| --- | --- | --- |
| 7. Spatial event foundations | Audited pitch orientation, coordinate/period rules, supported action definitions, spatial aggregations and pitch visualizations | Controlled coordinate/zone tests, coverage quality report, real event examples traceable by stable IDs; no unsupported tracking claims |
| 8. Expected Threat (xT) | Reproducible, interpretable location-value model and per-action values for supported ball movements | Document possession and event-conversion assumptions; match-level split; finite convergent grid; outcome and coverage checks; held-out evaluation against simple baseline; versioned model and outputs. No adoption into default similarity until comparative evidence |
| 9. Machine learning and tactical player-role exploration | Scaled role-related features, unsupervised player clustering and dimensionality reduction | Defined exposure and missingness policies; deterministic seed and preprocessing; internal validity, resampling stability and interpretable cluster summaries; scout review before any tactical-role assertion |
| 10. Stable analytical service | Typed, read-only query interface and optionally constrained SQL against versioned analytical snapshots | ID/run provenance, correct joins/units, exact result checks against SQLite, rejection of out-of-scope writes and invalid queries, resource bounds |
| 11. AI-powered scouting assistant | Natural-language questions, LLM tool calling with controlled database access, evidence-grounded automated scouting report generation and optional retrieval of documented definitions | Evaluate against a fixed question set and SQL ground truth; validate quoted numbers and evidence, refusal for unavailable facts, adversarial tool/query tests and repeatability; optional local/free runtime with verified model license |
| 12. Integrated web application | Local web interface for player profiles, comparisons, shortlist, spatial insights and validated assistant responses | End-to-end tests, documented setup, clear data freshness and run context, query controls, accessible UI, and regression checks against the proven Python/Power BI baseline |

Work in order of dependency, not feature count. The analytical service can be developed on the existing validated snapshot without waiting for xT or clustering if a later roadmap decision justifies it. A retrieved source must pass the same rights/provenance checks before use. Additional seasons and competitions need their own coverage and comparability reviews; longitudinal forecasting requires temporal validation and a suitable target. Official OBV, tracking analysis, career projection and transfer-cost estimates remain outside scope unless appropriate source data and evaluation become available.

See [advanced-analytics-ai.md](advanced-analytics-ai.md) for the detailed architecture boundaries, methodology research, technology evaluation criteria and proposed tests. This is a future design record, not a feature claim or approval to add paid dependencies.

## V1.0 release

The historical recruitment analytics release and subsequent advanced analytics roadmap are documented in [V1.0 validation](v1-release-validation.md).
