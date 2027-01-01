# V1.3 live acceptance plan

The repeat uses the original frozen 12-turn corpus. The independent 12-turn corpus was authored and frozen before either run in this round. It covers distinct conversations involving a new reference spell, confirmed and cancelled changes, read-only follow-ups, club-qualified identities, unsupported coverage and ambiguous choices. Expected identity, scope, ranking and metric values come from the verified five-league catalog.

| Corpus | SHA-256 |
|---|---|
| [Original](../../tests/v13_openai_heldout.json) | `7f866514184e909329aa9f7146f56c9f387a031c405902a6bc941abea44baa0d` |
| [Independent](../../tests/v13_openai_holdout_independent.json) | `39523ad26d90d5117f59b6622ea0de62e65a4eb172706f09e5996a69951b0085` |

Each corpus runs once with fresh conversations on `gpt-5.4-mini-2026-03-17`. The two runs share a persistent ledger with a USD 0.30 application cap and up to 48 provider requests. The per-request input estimate ceiling is 24,000 and the output limit is 600 tokens. Preflight decisions such as unsupported coverage can complete locally.

Each corpus requires at least 11 of 12 correct turns and scenario integrity on all 12. The evaluator checks required model-submitted and executed arguments, analytical evidence and expected confirmations or cancellations. Semantic review also checks for incorrect scope, invented analytical claims and changes applied without confirmation. Original results, error records and tool arguments are retained separately. Publication requires final owner approval.
