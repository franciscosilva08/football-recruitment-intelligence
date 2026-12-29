# Live OpenAI smoke validation

29 December 2026. One owner-approved run used the OpenAI Responses API with snapshot `gpt-5.4-mini-2026-03-17`, the [frozen three-case smoke corpus](../../tests/v12_openai_acceptance.json), and a USD 0.30 application allowance.

| Case | Observed behavior | End-to-end |
|---|---|---:|
| Read-only Parejo shortlist | Called the deterministic ranking tool, returned Fabián first, and created no proposal | 5.86 s |
| Double defensive contribution | Called the strategy simulation tool and returned a pending proposal. The complete proposal matched a separate calculation by the recruitment engine | 3.51 s |
| Contemporary transfer price | Resolved the historical player and correctly classified the market question as unsupported. It returned no price or proposal | 1.57 s |

All three cases passed. The active scenario matched the original benchmark after every turn. In the proposed strategy, the interception and ground-duel weights each changed from 15% to approximately 23.08% after normalization. The proposal stayed pending. The unsupported case used a read-only identity lookup before returning its final outcome.

Six Responses requests used 14,777 reported input tokens and 147 reported output tokens. The local ledger reconciled to **USD 0.01174425** at the configured rates. This is an application estimate from reported tokens. The provider invoice was outside this validation. Median end-to-end latency was 3.51 seconds.

The execution used a backend-only Git-ignored environment file. The cloud enablement flag was returned to false afterward. The raw report and spending ledger remain local and ignored. The [sanitized evidence](openai-smoke-results.json) includes the case checks, effective tool arguments, scenario states, timings and usage.

This run establishes live Responses interoperability for these three cases, including real function calling, tool-output continuation and structured responses. It provides limited evidence about language reliability. Earlier Ollama evaluations use different cases and cannot support a direct accuracy comparison. A broader matched-corpus run requires separate spending approval, and publication requires separate approval.
