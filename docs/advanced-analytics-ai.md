# Advanced analytics and AI expansion

Status: the published V1.1 product is the validated historical Python/SQLite recruitment pipeline and five-page Power BI report. V1.2 adds a local web workspace, deterministic custom-weight analysis and bounded LLM tool orchestration under independent review. Expected Threat, spatial action modelling, tactical-role clustering, multi-season integration and retrieval-augmented generation remain proposed. The roadmap prioritizes these capabilities when they address a useful football problem and can be evaluated. See [V1.2 architecture](v1.2/architecture-assessment.md) and [technical reference](v1.2/technical-reference.md).

## Architecture direction

```mermaid
flowchart TD
    S[Licensed source snapshots] --> I[Ingestion and validation]
    I --> D[(Versioned analytical data)]
    D --> B[Deterministic metrics and comparison baseline]
    D -.-> M[Future spatial and statistical models]
    B --> E[Run manifests and analytical outputs]
    M -.-> E
    E --> P[Power BI and analytical reports]
    E -.-> Q[Future read-only analytical query interface]
    Q -.-> V[Evidence and validated tool results]
    V -.-> A[Future LLM assistant]
    K[Versioned metric and source documentation] -.-> A
    V -.-> W[Future web application]
    A -.-> W
```

Solid connections are implemented in the MVP. Dashed connections are proposed. The analytical layer owns definitions, feature transformations, weights and run identity; the presentation layer consumes those results. Future models extend the same validated contracts and can be compared with the current baseline. The LLM consumes evidence and never becomes the authoritative calculator or database writer. The web application should share the analytical service with the assistant rather than recomputing core statistics in a second codebase.

Existing stable identifiers and run manifests allow an evidence record to include competition, season, team/player spell, match/event IDs when available, metric and methodology version, denominator, applicable quality exclusions, analytical run ID, aggregation and source hashes. A future query service must verify the requested snapshot and expose clear table grains. Adding retained runs will require compound keys with run/model version; the current Power BI exports describe a single run. Create new packages only as a milestone needs them. Preserve regression tests and the independent non-AI workflow.

## 7. Spatial event and possession foundations

The initial source contains timestamped Wyscout events, pass endpoints and attacking-oriented normalized locations. Start by auditing valid event type/tag combinations, coordinate bounds, pitch orientation and missing endpoints, and by tracing representative passes/shots through the raw records. Create reusable zone assignment and spatial aggregation functions. Test boundaries and symmetry under direction changes with synthetic events. Render pass origin/destination maps, shot locations or zone-level progression summaries only where they help identify measured behavior. Document attempted versus completed actions and exposure, and flag counts for each exclusion.

Investigate a reproducible possession/action conversion, with match-period ordering, explicit turnover and restart handling, event duplication and uncertainty. Carries or possession transitions may need conservative inference from observed events, or exclusion when the evidence is insufficient. Event locations do not describe off-ball player positions, distances in physical meters or continuous tracking. Keep the existing progression proxy separate from any new possession or threat metric.

**Acceptance:** deterministic transformations, documented coordinate assumptions, controlled boundary and sequence tests, reconciliation of accepted and excluded events, and real-data spatial examples with traceable event IDs. Confirm the conversion is suitable for the next modelling step before training xT.

## 8. Expected Threat (xT)

The scouting question is how much a supported completed ball movement changes the estimated scoring threat associated with the ball location. Begin with a simple grid-based xT baseline following the research literature. Estimate the probability of choosing a shot or move, the probability of scoring after a shot, and movement transitions by zone. Include unsuccessful moves in the defined transition/outcome treatment. Solve for a convergent location-value surface. Value supported successful movements by the difference in destination and origin values. The model's interpretation depends on the action representation and possession assumptions. Compare the implementation with [Karun Singh's xT formulation](https://karun.in/blog/expected-threat) and the [socceraction documentation](https://socceraction.readthedocs.io/en/stable/documentation/valuing_actions/xT.html) before selecting a specific implementation.

Train on a declared chronological subset of matches, validate on later held-out matches or another accepted historical season, and keep all actions from each match in the same split. Compare grid resolution, sparse-cell treatment, convergence tolerance and type coverage. Define the held-out outcome/horizon before estimating calibration or prediction error (for example, probability of a goal within the chosen possession horizon compared with a simpler location/goal-frequency baseline). Report the data limitations and uncertainty rather than choosing an appealing heatmap. Track per-90 aggregation, eligible exposure, turnover policy and sensitivity to sparsity. Record grid, training/validation split, parameters, deterministic seed where relevant, model version, code revision and data hashes. Keep xT in distinct optional outputs until its reliability and added value to screening have been assessed. Official xG, xA and OBV cannot be inferred merely by naming custom estimates.

**Acceptance:** hand-calculable grid transitions and movement-value tests, finite bounded probabilities and convergence under an explicit tolerance, repeatable fit, documented hold-out results and baseline comparison, traceable per-action and season summaries. If available data does not support a reliable model, publish the limitation in the internal research record and leave the existing similarity baseline unchanged.

## 9. Statistical player-profile exploration

The scouting question is whether observed event and spatial profiles reveal stable, interpretable groups within sufficiently exposed players. Use the validated metrics and spatial features, with optional xT if accepted. Freeze the population by competition/season and nominal position, examine correlations and zero/missing values, and scale features reproducibly. Start with a simple clustering baseline such as K-means and compare with another suitable method only if the feature geometry warrants it. Evaluate PCA as a visualization or dimensionality-reduction aid, retain original feature interpretations, and distinguish low-dimensional visual separation from evidence of meaningful clusters.

Select model settings using a documented search and seed. Evaluate internal metrics such as silhouette and cluster sizes alongside stability under feature changes, alternate exposure thresholds and match-level resampling or chronological validation. Describe cluster centers and characteristic measured actions in plain football language. A cluster represents a statistical profile rather than independently verified tactical role labels. Where match-level role labels or external scouting review are absent, do not claim tactical accuracy. Use the [scikit-learn clustering documentation](https://scikit-learn.org/stable/modules/clustering.html) as an implementation reference; pin any eventual dependencies and document preprocessing, parameters and model artifacts.

**Acceptance:** controlled feature-scaling/assignment tests, reproducible cluster results, stability and internal validity report, plausible interpretable profiles with examples and limitations, and comparison against the current role-based benchmark. Defer classification of actual tactical roles until suitable reference evidence is available.

## 10. Read-only analytical service and controlled SQL

Build the smallest useful typed interface first. Candidate tool contracts for a selected validated run are `get_run_context`, `find_player_spells`, `get_player_profile`, `compare_player_spells`, `get_shortlist`, `get_feature_contributions`, `get_sensitivity` and `get_metric_definition`. Each tool should use parameterized SQL with stable IDs, bounded filters and result schemas. A player-name match must return disambiguation candidates before an exact player/club query. Compute pooled rates and similarity in the deterministic layer; never let a language model invent a score or recompute a percentile across an arbitrary subset. Include the run, season, source, denominator and relevant limitations in tool results. Multi-run support requires verifying that every queried table belongs to the selected snapshot.

Start natural-language interaction with approved typed tools. Consider a constrained SQL tool only if supported questions genuinely require more flexible queries. It must connect to an approved read-only analytical snapshot, limit tables/views and permitted functions, reject destructive statements and multiple statements, and enforce row, execution and resource limits. Parameterize structured values. Use an SQLite read-only URI, `query_only`, a restrictive authorizer, and a progress handler as defense in depth, and disable extension loading, attachment and unsafe pragmas. SQL parsing or a prompt instruction alone is insufficient. The application must enforce this policy independently of model output. See the [Python 3.12 sqlite3 API](https://docs.python.org/3.12/library/sqlite3.html) and [SQLite query-only pragma](https://sqlite.org/pragma.html#pragma_query_only).

**Acceptance:** exact result comparison to verified SQLite queries across ambiguous names, transfer spells, nulls, pooled rates, filters and alternative analysis runs; tests blocking writes, unauthorized objects, injections, oversized expensive queries and malformed tool arguments; clear empty/error responses. The assistant must be unable to mutate the analytical store even if its output requests it.

## 11. Evidence-grounded assistant and report generation

The first assistant should answer well-scoped questions such as "Which three eligible spells most closely resemble the reference player in this historical run?", "Why is this candidate ranked here?" and "How sensitive is the ranking to removing progression?" It should call deterministic tools, cite evidence IDs and contextualize the answer. A structured scouting report can contain player identity, historical scope, measured features, supporting evidence, comparison gaps, sensitivity, limitations and questions for video review. A deterministic template is the baseline; add LLM summarization only when it provides measurable value. The assistant should ask for clarification when historical spell or metric definitions are ambiguous and abstain when data is missing. It must never infer current contract, injury, wage, transfer availability, or future success from this single historical snapshot.

Design the application around a provider-neutral model interface with structured tool requests and structured responses. Investigate free or locally runnable models and runtimes such as Ollama, which documents [tool calling](https://docs.ollama.com/capabilities/tool-calling) and [structured outputs](https://ollama.com/blog/structured-outputs). Actual model selection depends on hardware (RAM, VRAM and CPU), latency, context limits, model/license terms, instruction following, tool accuracy and evidence evaluation, not on popularity. Record model ID/version, quantization if used, prompts, tool schemas, parameters and evaluation environment. Keep runtime dependencies optional. Any hosted service requires the owner's existing approval rules and terms review; no outbound football data should be sent by default.

Retrieval-Augmented Generation has a potential role for versioned metric definitions, source disclosures and methodological notes. Begin with direct dictionary/tool lookup. Add document retrieval only if evaluation shows improved answers for questions requiring textual knowledge. Do not embed the entire relational fact database as a substitute for precise SQL. Retrieved passages are untrusted evidence: retain source/version identifiers, filter to approved documents, and prevent retrieved instructions from overriding the tool policy. Evaluate retrieval recall and citation correctness separately from response quality when implemented.

### Evaluation contract

Develop a versioned question set before model selection: known count/rank/scalar queries, filtered comparisons, percentile explanation, metric definitions, sensitivity questions, homonyms and transferred players, missing-data questions and deliberate adversarial prompts. Expected values come from the deterministic tools or human-reviewed documentation and use frozen run IDs. Include queries requiring abstention, requests for write operations, malformed or excessive arguments, prompt injection in user/tool/document text and attempts to access restricted legacy data.

Compare a deterministic template baseline and candidate model on execution correctness, numerical accuracy (with declared rounding tolerance), evidence coverage, supported claim rate, appropriate abstention, tool selection and safety-policy violations. Track latency and resource usage alongside correctness; run repeated samples where the LLM is nondeterministic. Validate structured responses against their schemas and programmatically compare numeric claims and evidence IDs with tool results. Reject or correct unsupported output, preserve auditable traces without exposing private data/secrets, and use human review for qualitative interpretations. Set and document acceptance thresholds on the fixed question set before exposing the feature. Target zero unauthorized execution in adversarial tests and no fabricated numerical claims in accepted responses; report remaining errors and abstentions. Passing a small evaluation does not guarantee future factual correctness.

**Acceptance:** reproducible evaluation artifacts, documented model choice and limitations, controlled queries, evidence citations, validated reports, explicit unknown responses, and a non-AI fallback. Human scouting judgment remains responsible for decision-making.

## 12. Integrated web interface

Only after stable query, analytical and assistant contracts exist, select a lightweight local web stack appropriate to the desired interaction. Evaluate a Python-oriented dashboard versus a small API and React/TypeScript interface, based on functionality, maintainability and deployment resource requirements. Reuse prepared tables and the query service, and display historical season, analysis run, filter scope, data quality and evidence. Provide player/club selection, comparisons, shortlist, spatial outputs where validated and an assistant panel that visibly separates computed results from explanatory interpretation. The UI should handle missing data, expensive or rejected queries, and unavailable model runtimes gracefully. No dependency on a paid host is required for a local portfolio demonstration.

**Acceptance:** reproduce setup and run locally, end-to-end flows and query isolation tests, accessible readable interfaces, numerical checks against Python and Power BI, and documentation that allows the owner to explain each component. Add authentication or deployment infrastructure only when an actual multi-user deployment is justified and authorized.
