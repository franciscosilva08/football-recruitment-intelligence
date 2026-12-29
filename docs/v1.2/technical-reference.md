# V1.2 technical reference

## Architecture and data flow

```mermaid
flowchart LR
  W[Pinned Wyscout events] --> DB[(SQLite validated warehouse)]
  DB --> BASE[Verified V1.0 season-spell exports]
  BASE --> DYN[V1.1 dynamic scenario generator]
  DYN --> BI[Native Power BI project]
  BASE --> ENG[V1.2 recruitment engine and cached cohorts]
  ENG --> API[FastAPI request contracts]
  API <--> UI[React and TypeScript workspace]
  API --> ST[Bounded session snapshots]
  API --> OR[Assistant orchestration]
  OR <--> P[Mock / Ollama / OpenAI]
  OR --> T[Typed allowlisted tools]
  T --> ENG
  ENG --> R[Deterministic PDF and CSV]
```

The original pipeline and Power BI implementation are unchanged. `RecruitmentEngine` verifies the accepted export inventory and SHA-256 hashes during startup, loads 572 historical spells and quality summary records, and caches position/exposure cohorts by key (at most nine). Each query computes one reference's ordered candidates with the existing `dynamic.pairs` and `dynamic.shortlist` functions. The application does not load the 633,362 precomputed pairs into a model or into its interactive ranking engine.

The server is authoritative for numerical state. React holds editable drafts and renders the typed API results. Its build is served through FastAPI StaticFiles. The architecture uses the existing SQLite-backed source pipeline and its validated CSV interfaces. The optional fixed warehouse inspection function uses SQLite URI `mode=ro` and `PRAGMA query_only=ON`; no SQL tool is registered. No new database or cross-season schema is required for V1.2.

| Module | Responsibility |
|---|---|
| `assistant/contracts.py` | Strict Pydantic scenario, weight, provider and request contracts |
| `assistant/engine.py` | Source verification, search, cohort cache, weight resolution, ranking, pair explanations, scenario movements, descriptive position screening and provenance |
| `assistant/state.py` | Session token, bounded recent/undo history, authoritative scenario, bounded conversation, per-session lock and rate control |
| `assistant/tools.py` | Typed tool registry and deterministic dispatch |
| `assistant/providers.py` | OpenAI Responses SDK, Ollama HTTP adapter, strict-schema conversion, provider health, usage and application budget control |
| `assistant/orchestration.py` | System instructions, provider-neutral turn, staged state, evidence validation, deterministic result rendering and scripted fixture |
| `assistant/reports.py` | Evidence-backed PDF/CSV reports, conditional assistant commentary, CSV formula protection and fixed export names |
| `assistant/api.py` | Loopback service, HTTP contracts, local access restrictions, provider configuration, manual and assistant entry points |
| `web/src/main.tsx` | Recruitment, comparison, simulation, reports, settings and assistant panels |
| `web/src/types.ts`, `api.ts` | Client response types and session-authenticated requests |

## Methodology and custom weights

The existing [playing-time](../playing-time.md), [metrics](../metrics.md) and [similarity](../similarity.md) documents define nominal minutes, match-event counts, per-90 rates, known-outcome percentages, quarantine and their limitations. The historical age reference date and source run are preserved.

The cohort uses one nominal outfield position and a 600-, 900- or 1,200-minute exposure minimum. All metrics used by any preset in that position must be present and finite. This complete-case population is identical for different weights at a fixed position/exposure setting, allowing explicit sensitivity comparison. The DEF feature union excludes goals. Candidate age, club, exposure, score and top-k affect eligibility and presentation after cohort percentiles and similarity have been calculated. The reference person is excluded across club spells; identical scores are ordered by stable player and team identity.

For a metric value with average rank `r` (ties averaged) among `N` spells, the inherited percentile convention is `100r/N`. For raw nonnegative relative weights `a_i`, the normalized weight is `w_i = a_i/sum(a)`. Only supported features can be submitted. Duplicate features, non-finite, negative and all-zero weights are rejected. The request contract caps an individual relative weight at 1,000,000 to bound input. Zero removes a feature from the distance; the comparison chart still displays its raw value, percentile and zero contribution.

For reference percentile `p_i` and candidate percentile `q_i`, the score is

```text
distance_i = w_i × (p_i − q_i)²
similarity = 100 − sqrt(sum(distance_i))
```

For an illustrative two-feature example with reference percentiles 80 and 60, candidate percentiles 50 and 70, and submitted weights 3 and 1, normalized weights are 0.75 and 0.25. Contributions are 675 and 25. The score is 100 − √700 = 73.5425. This example uses synthetic values only.

The engine compares every candidate against the reference on demand using standard-library arithmetic. It reuses the nine cached cohorts and does not precompute arbitrary weight combinations. If normalized weights are equivalent to an existing preset within absolute floating-point tolerance 10⁻¹⁴, the exact preset representation is reused to preserve historically reviewed ordering. The tests compare the selected reference's full pair order in all 54 preset/cohort scenarios against the existing canonical CSV, including mathematical tolerance for the V1.1 serialized decimal values.

### Relative adjustments

Documented groups are:

| Group | Existing metrics |
|---|---|
| Defensive contribution | Interception tags /90; ground duel win % |
| Progression | Progressive completed passes /90 proxy |
| Chance creation | Chance-creating actions /90 |
| Passing and distribution | Passes /90; pass accuracy % |
| Goal threat | Shots /90; goals /90 where supported |

A group factor multiplies current positive weights belonging to that group and normalizes all active weights. If the group has zero active weight, an explicit custom weighting is required to introduce it. For the original Parejo preset 30/25/15/15/15, doubling defensive contribution changes the unnormalized vector to 30/25/15/30/30, with sum 130. The revised defensive weights are each 23.0769%. The reference and benchmark percentiles remain identical.

In a sensitivity comparison, calculate both ordered eligible lists separately. Join the union of displayed top-k spell IDs, retaining eligible rank and full-cohort score on both sides when available. Rank movement is old rank minus new rank; score change is new score minus old score. Entered and left status refers to the displayed shortlist, and ranks can exist outside top-k. With equal reference/cohort, each feature's squared-distance change is `(w_after − w_before) × gap²`. A changed reference or cohort invalidates that direct attribution. The engine displays the descriptive score comparison and flags that change.

Reference-free `screen_position` computes a weighted mean of cohort percentiles using a documented preset. It supports descriptive activity screening when a user supplies no benchmark. High measured activity can reflect role, team context, opportunities and sample differences. The activity index is neither a similarity score nor a validated quality model.

## HTTP API

All mutation requests contain JSON, use the same local origin and carry `X-Session-Id` after session creation. The browser sends the token in memory. Requests are limited to 64 KiB. API schemas are available at `/api/openapi.json`; the optional interactive viewer at `/api/docs` requires its normal frontend documentation assets.

| Method and path (under /api) | Contract and output |
|---|---|
| GET /catalog | Dataset, feature definitions, presets, clubs and supported cohorts |
| GET /players | `query`, optional position, offset 0–600, limit 1–25; paginated stable player identities |
| POST /sessions | Create a session and return token plus initial state |
| GET /state | Current/recent snapshots, previous scenario, ranking, comparison, sensitivity, conversation and usage |
| PATCH /scenario | `ScenarioPatch`; validate and apply manual changes. Explicit `peer_id:null` restores automatic peer |
| POST /undo, /reset | Restore prior undo state or reset scenario/conversation; provider settings and usage preserved |
| POST /restore | `snapshot_id` from recent history or `previous` |
| POST /compare-scenarios | Compare selected snapshot with active scenario without changing state |
| GET /profile | `spell_id`; raw metrics and active-cohort percentiles |
| POST /settings | Provider, model and loopback Ollama URL; state and readiness |
| GET /provider-status | Current selection's configuration/availability |
| POST /provider-check | Actual local harmless tool and structured-output check |
| POST /proposal/decision | Consume an exact server proposal ID and apply or reject the stored scenario |
| POST /assistant | Message up to 1,500 characters; validated evidence reply, trace, timing and updated state |
| POST /reports/pdf or /reports/csv | Objective up to 300 chars, candidate count 1–5; fixed download filename |

Scenario ages are inclusive from 14 to 60, candidate minutes 0–4,000, minimum score 0–100, unique known club IDs (up to 20), and top-k 1–50. Cohort minimum accepts only the three documented thresholds. Invalid combinations return field/domain errors. Invalid or expired session tokens return 401, invalid provider and failed assistant requests return 503, and origin or host violations return 403. The Standard Analytics API remains functional after a provider failure.

## Tool contracts and orchestration

```mermaid
sequenceDiagram
    participant UI
    participant A as API and staged workspace
    participant L as Model adapter
    participant T as Typed tool dispatcher
    participant E as Deterministic engine
    UI->>A: Natural-language request and session
    A->>L: Bounded history, active scenario, tool schemas
    L->>A: Function name and JSON arguments
    A->>T: Validate allowlist and Pydantic schema
    T->>E: Execute fixed calculation
    E-->>T: Verified structured result
    T-->>A: Evidence and staged scenario
    A->>L: Compact evidence with server-assigned ID
    L-->>A: Structured answer / clarification / unsupported
    A->>A: Validate evidence IDs, render facts, commit or rollback
    A-->>UI: Authoritative state, evidence and trace
```

| Tool | Validated inputs | Bounded output / effect |
|---|---|---|
| search_players | Query, position, offset, limit | 12 historical names maximum, stable spell IDs |
| resolve_player_identity | Name or spell ID | Unique identity or missing/ambiguous choices; up to 20 |
| get_player_profile | Spell ID, cohort minimum | Identity, raw metrics, percentile or null |
| find_similar_players | Empty object | Active ranking, up to 8 rows, cohort and eligible counts |
| set_recruitment_scenario | Scenario patch | Validated active state and ranking; optional null means unchanged for model tools |
| simulate_recruitment_strategy | Metric-group enum, numeric factor >0 and ≤10 | Revised normalized weights, ranking and bounded comparison |
| compare_players | Peer spell ID, optional explicit reference spell ID | Independent same-cohort comparison; active reference used when omitted; no scenario mutation |
| explain_similarity | Optional peer ID | Metric-level distance evidence |
| explain_rank_difference | Two peer spell IDs | Two active-reference scores/ranks and metric-level distance differences |
| get_available_metrics | Position enum | Position features and definitions, group map |
| get_recruitment_strategies | Position enum | Supported normalized preset weights |
| compare_recruitment_scenarios | Previous or recent snapshot ID | Up to 12 movement rows and both scenarios |
| get_data_quality_information | Empty object | Dataset, verified coverage and limitations |
| screen_position | Group, preset, age, minutes, cohort, limit | Up to 8 descriptive activity-ranked spells |
| generate_scouting_report | Objective, candidate count 1–3 | Evidence for selected candidate profiles, download via Reports |

A session holds its current snapshot, recent/undo lists, provider configuration, conversation, rate ledger and usage. Locks serialize mutations within one session. At most 32 sessions with a two-hour inactivity expiration are held in memory. The original snapshot is pinned independently of eight recent snapshots and twelve messages, and the model receives only the last six message texts truncated to 650 characters plus the current structured scenario. No conversation or API key is persisted. Old assistant turns retain their original provider label and evidence.

The orchestrator forks the workspace before processing model output. Each turn allows at most six orchestration steps and eight tools, each validated against its exact Pydantic contract and an argument-size limit. Explicit reference-free and comparative ranking questions narrow the allowed tools. The server translates clear under-age limits and explicit weight multipliers, binds two named players to resolved spell identities, and rejects underspecified relative weight changes. Corrected model arguments are retained in the trace. The final contract contains outcome kind, evidence IDs and an optional enumerated reason. An answer must cite real evidence, including successful mutations and terminal analytical results. A missing, duplicate or unrecognized evidence ID, unauthorized tool, malformed JSON, invalid argument, provider failure, incomplete final response or exhausted loop aborts the transaction. An ambiguity or unsupported outcome leaves the active scenario unchanged. Every successful assistant mutation is retained only as a candidate scenario on a detached fork. The server stores one pending proposal with an unpredictable ID and the originating snapshot ID. POST /api/proposal/decision accepts only proposal_id and apply; it verifies the current base and consumes the exact stored payload once under the session lock. No provider tool can call this endpoint. Manual operations, undo and provider changes invalidate pending proposals. The read_only request field removes mutation tools explicitly. Wording heuristics narrow tools for some negative requests; they are not the authorization boundary. The renderer composes quantitative text from evidence in Python and includes historical context. The LLM supplies intent, tool choice and evidence selection. This design limits numerical hallucinations; it cannot guarantee the model selected the user's intended valid tool, metric or identity.

The OpenAI provider uses the official Responses SDK, strict function schemas, structured `text.format`, in-memory function-call output items, `store=false`, serial calls and zero automatic retries. An atomic SQLite reservation is made before every cloud request. Reported token usage reconciles the reservation at the configured full rates, with the original reservation retained when billing is uncertain. The ledger applies across processes in one checkout. Ollama uses the loopback `/api/tags`, `/api/show` and `/api/chat` endpoints. It sends supported tool schemas, uses a separate structured-output final phase and bounds local requests. Both providers use the same validated dispatcher, engine and scenario-confirmation gate. The scripted fixture exercises that path with fixed replies. [Live matched-provider results](extended-provider-evaluation.md)

## Security and cost

See [security assessment](security.md). The application binds to 127.0.0.1 and refuses unrelated origins/hosts. User input, retrieved data and model output are untrusted. No arbitrary SQL, shell, Python, file paths or HTTP tools are available. Model feedback is compacted and never contains the complete source or pair matrix. The assistant does not infer price, contracts, present ability, potential, availability, tactical fit or professional recruitment outcomes.

Only explicit environment opt-in permits cloud calls. The configured model must match the operator-approved environment model. The adapter reserves a UTF-8 byte-based input estimate plus maximum output tokens and pricing against a persistent per-checkout budget and request limit. SQLite serializes reservations across concurrent processes before transmission. Usage is reconciled from provider-reported tokens when supplied. Failed or interrupted requests retain their reservation. The ledger contains aggregate counts and USD only. The frontend displays estimated cloud input and reported token counts separately. See the [live acceptance plan](openai-live-gate.md) for scope and pricing.

Timeouts are configurable and bounded, with no silent retry. Ollama endpoints are HTTP loopback only; remote/cloud model tags are rejected. The local adapter's model/context limits are set to 8,192 context tokens with bounded generation. Model capability claims require measured tool and structured-output evidence. Use the evaluation result to judge suitability.
