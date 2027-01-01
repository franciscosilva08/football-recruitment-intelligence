# V1.3 OpenAI held-out evaluation

## Result

The approved run against `gpt-5.4-mini-2026-03-17` scored **7 of 12** under the frozen evaluator. The release gate requires at least 11. Scenario integrity passed on all 12 turns, including rollback on both input-budget failures. The harness explicitly applied one validated proposal and rejected three previews. Neither the held-out corpus nor its scoring expectations changed between the review checkpoint and the measured run.

The run used the implementation at `dc60c26` and an isolated persistent ledger capped at USD 0.90. The existing local application configuration and its ledger were separate. Three turns passed through local clarification or scope validation without a provider request. A fourth local clarification failed its expected outcome.

| Metric | Observed |
|---|---:|
| OpenAI Responses API requests | 13 |
| Input tokens reported by OpenAI | 46,982 |
| Output tokens reported by OpenAI | 630 |
| Estimated spend at the configured uncached rates | USD 0.03807150 |
| Median provider request time | 1.07 s |
| Provider request range | 0.64–2.49 s |
| Median end-to-end turn time, including local decisions | 0.97 s |
| Median end-to-end time for turns with an API request | 1.96 s |
| End-to-end range for turns with an API request | 0.66–3.95 s |

OpenAI returned usage for all 13 requests. The estimate uses the configured uncached input and output rates rather than an invoice. Two follow-up payloads exceeded the conservative application input estimate before transmission. The isolated ledger matches the per-turn estimates.

## Failure review

| Overall turn | Outcome and cause |
|---:|---|
| 1 | The scope interpreter did not recognize “apart from” before the excluded leagues. It asked for clarification and never proposed the expected candidate scope of Spain, England and Germany. |
| 2 | The first proposal was never applied, so the read-only lookup correctly queried the active La Liga scenario. Its result failed the conversation's frozen expectation for the three-league shortlist. |
| 4 | The model supplied `L. Cook from Bournemouth` as the lookup query. The search treated the preposition as a name token, failed identity resolution and asked for clarification. |
| 11 | OpenAI selected the correct progression-weight tool and submitted the expected multiplier. The follow-up payload carrying its calculated evidence exceeded the input budget, so the preview was discarded. |
| 12 | OpenAI selected the data coverage tool. The follow-up payload included detailed club inventories and exceeded the input budget before a final answer could be rendered. |

The separate La Liga reference with Bundesliga and Ligue 1 candidates passed. The request to include all available leagues except the Premier League also passed. The ambiguous Serie A or Ligue 1 choice prompted clarification, and the unsupported Premier League season and Eredivisie requests returned unsupported responses. Rendered numerical claims came from analytical tools. In turn 2 the numbers were accurate for the active La Liga scope, which differed from the intended conversation state.

Turn 3 passed its frozen checks. Its pooled preview nevertheless supplied three candidate scopes even though the active state was still La Liga. The harness rejected the preview. The correction now keeps the recorded candidate scope when the user explicitly refers to the leagues already selected. The original turn's recorded score remains intact.

## Corrections and verification

- The scope interpreter recognizes common exclusion phrases such as “apart from” and “other than”. A lookup using a club qualifier matches the player and club fields independently and retains competition and season validation.
- The model receives compact strategy and coverage evidence, while the browser and audit trace retain the full analytical evidence. Mock transport tests replay both input-limit failures with the same 24,000 input estimate ceiling, 600 output token limit and bounded tools.
- The evaluator retains executed tool traces on provider failures. The live provider audit separately preserves submitted tool arguments, elapsed times, usage and errors, including the two follow-ups blocked locally.
- Offline regressions verify the exclusion wording, club-qualified identity, scope preservation during pooled previews, and both formerly oversized provider payloads. The corrected candidate has no second live score.

The live release gate remained open at this checkpoint. The separately approved repeat and independent validation are recorded in the later review. [Follow-up live validation](live-gate-2-review.md).

## Evidence

- [Frozen corpus](../../tests/v13_openai_heldout.json) · SHA-256 `7f866514184e909329aa9f7146f56c9f387a031c405902a6bc941abea44baa0d`
- [Original per-turn scores and executed tool arguments](openai-heldout-results.json) · SHA-256 `75b0ca06292f8ef932a3fb55da602353ca87b1defda39b2133a4c22482168c6f`
- [Original per-request audit and submitted tool arguments](openai-heldout-provider-audit.jsonl) · SHA-256 `10c03c94e33a4b91510ef0ac100c97beccc39929d9967b613015622f2c3a3982`
