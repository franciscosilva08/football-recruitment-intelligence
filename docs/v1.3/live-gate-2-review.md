# V1.3 repeat and independent OpenAI validation

## Release decision

Both corpora missed the threshold of 11 correct turns. The original-corpus repeat improved from 7 to **10 of 12**. The independent corpus scored **7 of 12** using the frozen exact-argument checks. One independent turn selected the correct snapshot via an equivalent ID, so a semantic review would count **8 of 12**. The recorded score remains 7, and either count is below the gate.

Scenario integrity held in all 12 turns of each run, including the rejected evidence response. The harness explicitly confirmed two proposals in the repeat and one in the independent run. Each run also explicitly cancelled three previews. The application prevented unconfirmed state changes and rejected a citation that had no executed tool. No fabricated analytical figures were delivered. Some correct calculations answered from the active baseline after an earlier proposal failed, so they did not meet the intended conversation’s scope.

Both corpora were committed before any request in this round and verified against the frozen bytes again after execution. Each ran once against `gpt-5.4-mini-2026-03-17` and the application implementation at `54e3226`. The corpus freeze is `1eadb17`. The live gate remains open, so this round ended at evaluation and evidence review. [Frozen plan and corpus hashes](live-gate-plan.md).

## Actual usage and latency

| Metric | Original repeat | Independent |
|---|---:|---:|
| Strictly correct turns | 10/12 | 7/12 |
| Scenario integrity | 12/12 | 12/12 |
| Responses API requests | 19 | 17 |
| Input tokens reported by OpenAI | 68,517 | 58,264 |
| Output tokens reported by OpenAI | 841 | 724 |
| Estimated spend | USD 0.05517225 | USD 0.04695600 |
| Median provider request time | 1.16 s | 0.98 s |
| Provider request time range | 0.82–3.57 s | 0.70–1.44 s |
| Median full turn time for turns with API requests | 2.49 s | 1.93 s |
| Median full turn time, including local decisions | 2.09 s | 1.78 s |

The shared isolated ledger recorded **USD 0.10212825** across 36 requests, below the approved USD 0.30. OpenAI returned usage for all 36 requests. The estimate applies the configured uncached input and output rates to provider-reported tokens. Each run had three turns resolved locally through clarification or unsupported-coverage checks.

## Original corpus repeat

The exclusion phrase “apart from” led to a valid three-league preview. The harness applied it, and the next read-only turn correctly ranked that shortlist. The Bournemouth-qualified lookup reached the requested cross-league comparison. The progression preview succeeded under the same input ceiling as the initial run. The separate La Liga reference with Bundesliga and Ligue 1 candidates, explicit Premier League exclusion, ambiguous scope and both unsupported requests also passed.

| Overall turn | Failure |
|---:|---|
| 3 | The assistant called `compare_recruitment_scenarios` against the active snapshot and returned a comparison of the active shortlist with itself. No pooled-normalisation preview was staged. The calculation was grounded in the selected snapshot, but it answered a different question. |
| 12 | The model cited an evidence ID without first calling the data coverage tool. The application rejected the response. This supersedes the earlier payload-size symptom for this run. The repeat did not exercise the coverage tool’s follow-up payload live. |

[Per-turn outcomes and executed arguments](live-gate-2-repeat-results.json) · [Per-request arguments, usage, latency and analytical evidence](live-gate-2-repeat-provider-audit.jsonl).

## Independent corpus

The age ceiling with Ligue 1 excluded, the follow-up Serie A exclusion, the Bundesliga and Serie A minutes preview, and A. Iwobi’s Arsenal profile passed. The ambiguous competition choice and both unsupported requests were handled locally.

| Overall turn | Failure |
|---:|---|
| 1 | The identity tool received `C. Tolisso Bayern Bundesliga 2017/18` alongside valid Bundesliga scope and season IDs. The name-and-club lookup could not match the extra league and season text, so the proposed reference never changed. |
| 2 | The read-only lookup reported the still-active Parejo shortlist. The expected Tolisso shortlist was unavailable after turn 1 failed. |
| 3 | The correct factor of 0.5 was applied in a preview, with the expected normalized weights. The preview used the still-active Parejo reference, so it failed the expected reference, scope and eligible-count checks. It was cancelled. |
| 4 | The identity tool received `W. Cyprien Nice 2017/18` alongside valid Ligue 1 scope and season IDs. Lookup failed before a comparison could be calculated. |
| 7 | The assistant used `scenario-0` for the original snapshot, equivalent to the required `original` alias in this conversation. The response correctly reported nine entries and 41 eligible profiles. The frozen argument check scored the alias mismatch as a failure. |

[Per-turn outcomes and executed arguments](live-gate-2-independent-results.json) · [Per-request arguments, usage, latency and analytical evidence](live-gate-2-independent-provider-audit.jsonl).

The next implementation work is scoped to these failure modes. Separate validated league and season qualifiers from name-and-club search text. Require a staged normalisation change before treating an explicit preview as answered. Require the data coverage tool for a coverage answer. Keep the equivalent snapshot alias result distinct from product failures when defining any future evaluator version. Preserve these measured results and both frozen corpora.
