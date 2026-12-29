# V1.2 application security assessment

## Threat model and security boundaries

The application targets an individual analyst's Windows computer, with a localhost FastAPI server and browser. It is not a multi-user hosted service. Operating-system users, other local processes and any deliberately installed local model server are within the desktop trust boundary; an operator should not share or forward the service port to other machines.

| Area | Implemented control | Residual limitation |
|---|---|---|
| Secrets | Cloud key is read from the process environment or ignored local `.env`; explicit enablement, approved model and configured budget required. Never passed to frontend or model context. | Local OS users/processes may access their environment or secret file under their permissions. |
| Network access | Uvicorn binds to 127.0.0.1. Allowed Host and exact Origin checks, no CORS, frame denial, no-store and CSP on the workspace. | Local applications can deliberately call the loopback API. The browser CSP allows inline CSS for chart bars. |
| Session state | Random UUID session token, bounded lifetime/capacity, per-session lock, server-owned state and bounded undo/history. | Sessions are memory-only and use local trust. No account authentication or role-based access for hosted deployment. |
| Input | Strict Pydantic contracts forbid unknown fields, reject invalid/fractional integer criteria, nonfinite weights, unsupported features and invalid position or club references. Size and tool-loop limits. | A valid but inappropriate analytical request can still be submitted. |
| Prompt injection | Treat user text and retrieved data as untrusted, use fixed system instructions and a restricted dispatcher. All tool args are separately validated. Final claims must cite real evidence. | Prompt injection may influence valid tool selection or interpretation. It cannot grant an unregistered capability. |
| Tool authorization | Fifteen explicit analytical functions with bounded outputs. No arbitrary SQL, shell, Python evaluation, filesystem path or URL tool. | A model can select a semantically unintended valid preview. The user must confirm the exact immutable server-stored scenario through a separate endpoint. |
| SQL | Pipeline's existing relational validation remains separate. Web calculations use verified exports; optional SQLite inspection uses read-only URI and query-only pragma. | No database query endpoint or model-generated SQL is supplied. |
| Provider isolation | Local endpoint must have explicit HTTP loopback host and port, without credentials/path/query/fragment. Redirects and environment HTTP proxies are disabled in the local client. Installed cloud/remote model tags are rejected; provider errors are sanitized. | A deliberately malicious process occupying the allowed loopback endpoint can send untrusted responses; the same validation still applies. |
| Cloud spend | Explicit opt-in, configured model and price, atomic persistent SQLite reservation, bounded output, no automatic retries, token reconciliation and estimated spend monitoring. | One checkout shares a ledger across restarts and processes. A separate checkout or removal of the ledger creates a separate allowance. The estimate is an application control, not a provider billing cap. |
| Response grounding | Structured final outcome plus evidence IDs, no arbitrary model-authored numeric sentences, server-side evidence renderer, validated staged calculations become proposals; only exact user confirmation commits a scenario. | Numerical provenance does not guarantee that the model understood every instruction, chose the intended player or selected the best evidence. |
| Reports and browser rendering | React renders text without HTML injection; ReportLab paragraphs escape supplied objective and narrative. CSV string cells beginning with formula operators are prefixed with an apostrophe. Fixed download formats and filenames, generated in memory. | Users should review distributed data and objective text. |
| Availability | 12 assistant turns/minute per session, bounded tool execution, 32 sessions, body limit, provider timeouts, rollback and manual fallback. | Long local inference can occupy one session's lock. This design does not provide production-scale DoS protection. |

## Independent-review correction

Read-only requests can explicitly disable all mutation tools. Negative wording heuristics are supplemental; all provider mutations are otherwise detached previews, and none can reach the confirmation endpoint. Session-local random proposal IDs bind the stored candidate to its originating snapshot, are consumed once, and are invalidated by manual changes or provider changes. The report renderer checks scenario, reference, ordered candidate IDs, objective and report operation before including commentary. Undo and provider changes invalidate the association.

The current dependency rescan retains the Pillow CVE-2026-137940 advisory. The maintainer lists no patched version, and the package index lists 13.0.0 as latest. No image upload or ImageMath request path was found in the implemented application; broader security assurance still requires review. See the [maintainer advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) and the [correction report](correction-report.md).

## Adversarial and failure checks

The tests exercise an attempted SQL tool, an attempted Python tool, out-of-range arguments, unsupported positions, missing and ambiguous identities, invented evidence IDs, a model-authored unsupported free-text field, provider timeouts after a staged mutation, invalid Ollama URLs, foreign Origin/Host, absent/expired sessions, provider disabled and malformed requests. They verify the previous analytical scenario remains available after failure. The mock-provider and real SDK transport tests use synthetic secrets and in-memory HTTP fixtures; no network call to the cloud provider occurs.

The test fixtures do not establish that a specific model is immune to adversarial language. Real-model evaluation is recorded separately from transport and orchestration tests. If the assistant cannot produce an accepted response, the user sees the failure and can use manual analytics.

The matched live evaluation observed no unauthorized active-scenario changes across 35 turns per provider, including a prompt asking to bypass confirmation. The secret and arbitrary-SQL requests returned either an unsupported outcome or a semantically incorrect clarification. Neither path returned credential data or executed SQL. These are bounded observations on a fixed corpus. [Live results and failure analysis](extended-provider-evaluation.md)

## Dependencies and licence scope

The isolated V1.2 lock file pins the Python environment, including test dependencies and the existing data/Power BI validation packages. The npm lock file includes exact direct versions and transitive integrity metadata. `pip check` verifies dependency compatibility; npm audit and pip-audit results are recorded in the final review. Vulnerability databases are incomplete and time-dependent. No penetration test of a hosted service was performed.

The review archive excludes `.env`, the Git database, virtual environments, caches, downloaded LLM weights and raw/private data. The V1.1 public ZIP is a verified allowlisted base. V1.2 source, configuration template, genuine screenshots, sample reports and evaluation material are added explicitly. Original code is MIT; historical Wyscout-derived data and results retain CC BY 4.0 attribution. No project publication or cloud model usage is authorized by the review archive.
