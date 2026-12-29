# Football Recruitment Intelligence V1.2 — local technical review

This records the original review candidate. The [independent-review correction report](correction-report.md) records the current implementation and validation, including held-out model limitations.

Review candidate, 23 December 2026. V1.2 is implemented on an isolated local feature branch. V1.1.0 remains the published release. Independent technical review and owner publication approval are still required. No cloud API request, payment, account billing activation or external publication was performed.

## 1. Deliverables

The local application supplies five functional recruitment views, manual and conversational workflows, arbitrary weights, independent player comparison, scenario sensitivity and reproducible PDF/CSV reports. The FastAPI backend serves a compiled React/TypeScript frontend at a loopback origin. Fifteen bounded typed tools use the verified analytical engine. The model layer provides actual Ollama native function calling and structured outputs, a scripted integration fixture and an official OpenAI Responses SDK adapter with an explicit cloud acceptance gate.

The complete review archive uses the hash-verified published V1.1 ZIP as its starting inventory. It includes both original native Power BI projects and exports, all licensed baseline/dynamic data, V1.2 source and static build, dependency definitions, Windows setup, tests, evaluation corpora, screenshots, sample reports, technical and security documents and draft portfolio materials. The manifest contains byte sizes and SHA-256 for each included file. The packaging script verifies the inventory and file hashes. It excludes private experimental data, credentials, model weights, Git history, raw archives, local environments, caches and generated SQLite databases.

## 2. Analytical and software validation

| Acceptance check | Result |
|---|---|
| V1.1 pre-development baseline | 44 automated tests passed; all 14 baseline plus 24 dynamic export hashes verified |
| Full offline raw-data reproduction during V1.2 | Rebuilt in separate SQLite/output directory; 380 matches, 628,659 events, 10,515 valid appearances, 572 spells; identical run and all 38 export hashes |
| Dynamic export regeneration | 54 scenarios, 633,362 ordered pairs, identical canonical manifest SHA-256 |
| Default Parejo benchmark | 123 complete-case MID spells, 27 eligible age 16–23, Fabián 69.61480682459036 |
| Equivalent custom weighting | All 54 preset/cohort cases compared against their independent V1.1 canonical pair order for a selected reference; no ranking changes |
| Arbitrary weights and sensitivity | Independent numerical score oracle, normalized relative weights, metric distance reconciliation, position/identity/empty result and state validation |
| Final Python suite | 78 passed (44 inherited, 34 V1.2) |
| TypeScript and production frontend | Compiled and built successfully |
| Actual Edge browser acceptance | Three journeys passed, including Standard Analytics, scripted provider/failure and real local model capability plus recalculation |
| Fresh archive relocation | Verified every extracted file hash; new Python virtual environment, npm ci, frontend build and all 78 tests passed from a different Windows directory containing spaces. Offline startup, static frontend HTTP 200, manual custom weights and actual PDF response verified. |
| Report exports | PDF and CSV downloads verified; representative two-page PDF rendered and inspected, and repeated PDF generation byte-reproducible for the same input |
| Power BI preservation | Native PBIP/PBIR/TMDL, PBIX, native PDF and original dashboard screenshots inherited byte-for-byte from verified public V1.1 archive. Existing Desktop acceptance evidence retained; V1.2 adds a separate web interface. |

Original run `7c04ee831e1cc471f591`. Regenerated dynamic manifest SHA-256 `cba705a02f5f20767ab2e016dc340f2dc8a7b0a50ff08670c49f2b12941ec0f6`. See [reproduction evidence](baseline-reproduction.json). The V1.1 Power BI report has previously passed 12 Desktop acceptance cases, including actual refresh and relocated opening. This V1.2 review does not assert a new Desktop refresh or a second physical computer.

The [relocation evidence](relocation-verification.json) records the new environment, the manual API workflow and the unchanged source run. The review inventory contains two complete PBIP and PBIR projects, 45 TMDL definition files, two standalone PBIX reports, both native five-page PDF exports, five V1.1 dashboard screenshots and seven genuine V1.2 application screenshots. Relative documentation links and the sanitized paths were checked.

## 3. AI evaluation

Hardware is AMD Ryzen 7 7840HS, 15.3 GiB system memory and RTX 4050 Laptop GPU with about 6 GiB VRAM. Ollama 0.40.25 was installed. The validated `qwen3:4b-instruct` model has local digest prefix `0edcdef34593`, approximately 2.5 GB download and approximately 3.9 GB measured GPU runner allocation at 8,192 context tokens. The model weights are separately licensed under Apache 2.0. Actual runtime tests used the installed model and loopback endpoint. No paid provider was used.

| Evaluation | Outcome |
|---|---|
| Scripted nine-turn integration corpus | 9/9 passed; deterministic tool sequence and analytical outcomes; zero provider tokens |
| Initial actual Qwen3 4B thinking-oriented tag | 0/6 passed; timeout, incomplete or invalid responses; rollback confirmed |
| Initial Instruct adapter experiment | 0/9 passed. The tool phase and final structured prompt required improvement. |
| Intermediate Instruct iterations | 1/9 and 2/9. Successful tools were observed, but some final results were rejected and early failures cascaded into follow-up criteria. |
| Corrected local Instruct conversation | 9/9 passed, including the complete contextual Parejo workflow, unsupported information and limitations |
| Additional local analytical cases | 4/4 passed, including Fabián/Fornals independent comparison, rank explanation, reference-free defender screening and explicit custom individual weights |
| Browser real-model probe and application turn | Passed after an initial isolated misinterpretation of “double” was caught by the acceptance assertion. Explicit requested multipliers are now validated against the user's words. Screenshot shows the accepted result. |
| OpenAI SDK | Actual SDK serialization and transport simulated in memory, strict schemas, function output continuation, usage accounting and opt-in errors tested. Live API acceptance remains pending. |

The development acceptance cases were used to refine the model prompt, conservative schema constraints and safety checks. They measure task success on this defined corpus, not independently held-out general language understanding, repeatability across different models, resistance to every adversarial prompt or scouting decision quality. The early failed experiments are retained, together with the final traces and quantitative checks. The provider-independent design allows the analyst to choose a stronger compatible model if needed.

Implemented safeguards include server evidence references, staged state, bounded loops, schema validation, interface-based tools, clarification for underspecified relative weight changes, exact inclusive age translation, explicit multiplier and group validation, identity binding to resolved spells in two-player questions, and tool narrowing for explicit reference-free and rank-explanation requests. The trace exposes any submitted arguments that were corrected to match an explicit user constraint. The local adapter completes terminal analytical actions and then asks the model for a constrained structured evidence selection. It discards intermediate prose. Numerical output is rendered by deterministic templates. These measures reduce errors but do not prove that every natural-language request was semantically understood.

See the [mock evaluation](mock-evaluation.json), [initial Qwen3 run](ollama-initial-evaluation.json), [initial Instruct run](ollama-instruct-initial-evaluation.json), [intermediate run one](ollama-instruct-second-evaluation.json), [intermediate run two](ollama-instruct-third-evaluation.json), [final local conversation](ollama-evaluation.json) and [additional local cases](ollama-additional-evaluation.json). Example prompts and oracles are in the test corpora. The live browser [Ollama screenshot](../../dashboards/screenshots/v1.2/07-assistant-ollama.png) is separate from the [scripted mock screenshot](../../dashboards/screenshots/v1.2/05-assistant-mock.png).

## 4. Performance

Measured on the described Windows computer using warm analytical cohorts and loopback HTTP. Each deterministic ranking/comparison runs 100 times, PDF/CSV 10, HTTP state 50, scripted turn five. Results are illustrative measurements, not guaranteed service targets. Local inference time depends on model state, context length, tool calls, GPU utilisation and sampling.

| Operation | Median | p95 |
|---|---:|---:|
| Original ranking | 0.233 ms | 0.297 ms |
| Custom ranking | 0.429 ms | 0.471 ms |
| Two-scenario comparison | 0.972 ms | 1.058 ms |
| PDF export generation | 28.430 ms | 32.303 ms |
| CSV generation | 0.293 ms | 0.429 ms |
| Backend state route | 1.520 ms | 1.900 ms |
| HTTP state round trip | 2.154 ms | 2.583 ms |
| Scripted assistant HTTP round trip | 6.661 ms | 7.912 ms |

Source verification/loading measured 14.002 ms in the benchmark process. See the [raw performance record](performance.json). LLM turn timings separately record provider requests, provider milliseconds, engine tool milliseconds, input/output token counts and end-to-end orchestration elapsed milliseconds. The final rerun recorded median turn durations of 3,471.442 ms (nine core cases) and 6,071.069 ms (four additional cases), maximum 22,170.858 ms, with 29 real local requests, 56,573 input tokens and 1,128 output tokens in total. The real local browser trial after the multiplier correction rendered the updated ranking and trace. The screenshot records 3,182.2 ms turn elapsed, 8.0 ms analytical tool execution and 3,436 tokens. Comprehensive browser paint profiling was not performed. No cloud cost was incurred.

## 5. Security and dependency review

The [security assessment](security.md) describes the local-only threat model, tool boundary, prompt injection and data/credential controls, rate limits, restricted endpoints and cost protections. The assistant never receives the raw event dataset or all precomputed pair scores. Tests simulate unauthorized tools, malformed payloads, ungrounded evidence, attempted invalid changes, missing sessions and failed providers. The app binds to loopback and checks Host/Origin. Cloud enablement is disabled by default, API key is loaded only server-side, and cost estimation requires explicit price and budget configuration. No paid request has been performed.

`pip check` passed. npm audit reported zero advisories in the pinned dependency tree. pip-audit checked 42 pinned Python packages and flagged one advisory, CVE-2026-137940, against Pillow 13.0.0. The advisory describes integer overflow in ImageMath division/modulo for crafted image input. No fixed version was reported by the audit database. The workspace does not accept uploaded images or invoke ImageMath, so the vulnerable image-operation path is outside the implemented request surface. Pillow is a ReportLab dependency; re-audit and upgrade once a fixed compatible version is available. The dependency scans are point-in-time evidence, not a guarantee of application security.

See the [npm audit record](npm-dependency-audit.json) and [Python audit record](python-dependency-audit.json).

## 6. Football and practical limitations

- One historical La Liga 2017/18 competition-season; age, club, exposure and player identity reflect the historical data. No current market or player-performance inference.
- Broad nominal position cohorts, complete-case exposure selection and event-provider definitions influence similarity. Team style, opposition, role, possession and game state are not controlled. No tactical-role learning, xT, spatial model or projection was implemented in V1.2.
- Relative weights encode a scout's priorities, remain subjective and can emphasize correlated features. Sensitivity is exploratory; an increased score under one weighting does not mean improved footballing ability.
- Qualified reference-free activity screening is a weighted percentile index. Actual recruitment needs video, tactical assessment, medical, financial and contractual due diligence.
- Model accuracy varies, including after a successful tool capability probe. An accepted grounded calculation can still address a misinterpreted question. Review the active scenario and evidence, and undo if appropriate. Standard Analytics is independent of model availability.
- Session and budget state are in memory. There is no hosted authentication, multi-tenant persistence, production load testing or external hard billing cap. English application labels are used; native regional number-input formatting depends on the browser.
- No live OpenAI API acceptance or paid usage. No production deployment, independent V1.2 reviewer approval, cross-platform Desktop execution or second physical computer validation.

## 7. Publication and next milestone

Public repository and existing verified release: [Football Recruitment Intelligence](https://github.com/franciscosilva08/football-recruitment-intelligence) and [V1.1.0](https://github.com/franciscosilva08/football-recruitment-intelligence/releases/tag/v1.1.0). A read-only remote Git check reconfirmed both published tags and their peeled commit hashes (`eb5b6a01796b720fc1e79d298260566a57495ed4` and `55307d559bd6daac1bf3927d6056c51ddd51dd1f`). Original MIT software licence and CC BY 4.0 data attribution remain in place. V1.2 is local and its review archive contains the complete technical deliverables. The [roadmap](../roadmap.md) defers multi-league integration and more advanced models until the independent review.

The next acceptance gate is an independent reviewer reproducing the archive and evaluating real model behavior. After explicit owner approval, configure the OpenAI API and current prices to run a small bounded cloud acceptance corpus, evaluate actual token metering and compare provider reliability. Review publication and portfolio drafts separately. The planned multi-league/season, exploratory tactical-role ML, spatial/xT and broader AI capabilities require new data and scientific validation gates.

The included [user guide](user-guide.md), [technical reference](technical-reference.md), [architecture assessment](architecture-assessment.md), [security assessment](security.md) and portfolio draft explain operation and the interview demonstration.
