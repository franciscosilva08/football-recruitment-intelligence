# V1.2 architecture assessment and baseline

The owner has approved a local V1.2 AI-assisted recruitment application. Multi-league integration is postponed. V1.0 and V1.1 remain independently reproducible and their published tags and native Power BI deliverables are preserved. No public V1.2 release or paid API usage is authorised.

## Verified baseline

- Clean reviewed V1.1 checkout before starting V1.2; public V1.1 tag commit `55307d559bd6daac1bf3927d6056c51ddd51dd1f`.
- 44 previous tests passed. All 14 baseline and 24 dynamic export hashes verified. Dynamic manifest SHA-256 `cba705a02f5f20767ab2e016dc340f2dc8a7b0a50ff08670c49f2b12941ec0f6`.
- Source run `7c04ee831e1cc471f591`, 380 matches, 628,659 events, 572 spells, 54 scenarios, 633,362 pair scores. Parejo original MID 900-minute cohort remains 123 and 27 eligible.
- Existing `dynamic.py` already exposes cohort, normalized preset weights, weighted distance, pairs and shortlist helpers. Candidate eligibility follows percentile scaling. The position-specific union of positively weighted preset features defines complete cases, avoiding cohort drift when weights change.

## Decision

Use a new package `football_recruitment.assistant` over the accepted baseline CSV and manifest. Load verified season-spell/quality tables once, cache the nine position/exposure cohorts, and score one selected reference on demand with the existing Python helpers. With at most a few hundred spells per cohort and eight features, direct standard-library scoring avoids vector-library overhead. Equal custom weights corresponding to an existing preset reuse its exact normalized weight ordering. New custom weights are constrained to the existing position-specific features, finite and nonnegative with positive sum. Keep the 600/900/1200-minute scaling cohorts and independent arbitrary candidate-minute threshold. The backend returns full precision and deterministic pair order, preserving V1.1. The source SQLite warehouse remains the pipeline's relational source; the application needs only validated exports. An optional fixed, read-only SQLite inspection can verify the local warehouse; no query or file-access tool is exposed to a model.

FastAPI with Pydantic is appropriate for typed HTTP contracts, OpenAPI and testable validation. React and TypeScript provide an inspectable recruitment workspace with a small client-side component hierarchy, no external dashboard service and a single production-like loopback origin. Vite builds static assets served by FastAPI, avoiding a mandatory second server in normal operation. A Python-rendered HTML-only approach would reduce dependencies but provide weaker interactive weight editing and state workflow. The existing Power BI project remains the separate BI interface. Docker is deferred because Windows setup can build and run the local app reproducibly without another runtime.

The assistant uses a provider interface and a bounded authenticated local session state. The model chooses typed, allowlisted functions; a server-side dispatcher validates arguments, limits retrieval and evaluates tools against a staged state. A turn commits state only after valid final structured output. If a provider fails, any staged changes are discarded; manual state and deterministic analysis remain available. Provider-generated final output selects server-validated evidence IDs plus a constrained outcome (answer, clarification or unsupported). Quantitative evidence and explanations are rendered by deterministic templates, avoiding arbitrary model-authored numeric claims. User-visible tool trace includes typed actions and their results. Conversation history is bounded, no arbitrary SQL, Python or shell execution is permitted, and provider calls are disabled by default until the operator explicitly enables a local or cloud configuration. No paid calls in V1.2 initial work.

## Hardware and local provider

Windows computer has an AMD Ryzen 7 7840HS (8 cores/16 threads), 15.3 GiB installed RAM and RTX 4050 Laptop GPU with 6,141 MiB NVIDIA-reported VRAM, ~194 GiB free disk. Node 22.22.2 and npm 10.9.7 are installed. Ollama was absent at inspection. A quantized Qwen3 4B model (Ollama listing 2.5 GB) is a plausible constrained-context local candidate with tool calling. Qwen3 1.7B (1.4 GB) has a smaller footprint but lower likely reliability; real evaluation is required. Model files plus runtime and context memory are additional. Use an explicitly documented optional local setup; no unbounded model downloads or paid services. Actual provider availability, latency and tool/structured-output behavior must be measured, not inferred from model listings.

Ollama 0.40.25 was installed locally and the initial `qwen3:4b` model occupied approximately 2.5 GB on disk and 3.9 GB for the 8,192-token GPU runner. Its thinking-oriented behavior produced lengthy reasoning even with `think:false`; the first six-turn evaluation failed closed. To investigate a compatible non-thinking model without changing hardware, the official Apache-2.0 Qwen3 4B Instruct 2507 Q4_K_M tag (`qwen3:4b-instruct`, 2.5 GB additional download and a similar GPU-memory budget) is the next bounded experiment. The [official model listing](https://ollama.com/library/qwen3:4b-instruct-2507-q4_K_M) identifies this exact quantization. No model weight files are included in the review archive.

## Implementation sequence

1. Baseline and architecture (verified above).
2. Scenario engine, arbitrary weights and regression/edge tests.
3. Typed service/API, state/session constraints and deterministic reports.
4. Provider-independent orchestration, typed tool dispatch, mock evaluation and fail-closed output.
5. React/TypeScript workspace, comparison, scenario simulation, reports and settings.
6. Run offline end-to-end UI/API and evaluation, inspect real local provider availability and feasibility, diagnose errors, measure latency, security and dependency review.
7. Complete documentation, actual screenshots, sanitised local technical review archive, reproducibility checks. Actual OpenAI acceptance calls and V1.2 publication require subsequent owner approval.

## Official implementation references

- [OpenAI Responses API quickstart](https://developers.openai.com/api/docs/quickstart), [function calling](https://developers.openai.com/api/docs/guides/function-calling), [structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs).
- [Ollama tool calling](https://docs.ollama.com/capabilities/tool-calling), [structured outputs](https://docs.ollama.com/capabilities/structured-outputs), [Qwen3 model listing](https://ollama.com/library/qwen3).
- [FastAPI static files](https://fastapi.tiangolo.com/tutorial/static-files/).
