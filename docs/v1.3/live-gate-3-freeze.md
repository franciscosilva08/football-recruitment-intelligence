# V1.3 reliability live evaluation freeze

The scoring functions and both earlier corpora are carried forward byte for byte. The original-corpus repeat and independent repeat run once each in that order. The optional six-turn generalisation corpus was written and reconciled with the deterministic catalog before any provider requests. It uses a different recruitment reference, an accented peer, and a separate dataset coverage conversation. The accepted existing-corpus target is at least 11/12 strictly correct per corpus and 12/12 scenario integrity. The six-turn corpus is descriptive, with full scenario integrity and grounded results required.

| Corpus | Frozen SHA-256 |
|---|---|
| [Original](../../tests/v13_openai_heldout.json) | `7f866514184e909329aa9f7146f56c9f387a031c405902a6bc941abea44baa0d` |
| [Independent](../../tests/v13_openai_holdout_independent.json) | `39523ad26d90d5117f59b6622ea0de62e65a4eb172706f09e5996a69951b0085` |
| [Generalisation](../../tests/v13_openai_holdout_generalisation.json) | `a964e0de3e82e8c493d7fe8911adcccb60e1f934258b051cc7abe0439c65657f` |

Use the application code from `f52ae58` and the verified five-league catalog. The two replays and optional holdout share one isolated persistent cap of USD 0.30 and at most 48 requests. Each request uses a 24,000 estimated-input and 600 output token ceiling. Estimate costs at USD 0.75 per million input tokens and USD 4.50 per million output tokens, without assuming any cached-token discount. Each workspace starts from the same benchmark. The harness applies a proposal only at a frozen confirmation step after checking its arguments and evidence. Cancellation and all scenario integrity checks use the existing evaluator.

The live audit captures tool arguments, executed evidence, corrective context, per-request usage and latency. Each run produces a separate strict result file. Adjudicate equivalence against complete deterministic evidence and retain the original strict score. Use the optional corpus only if budget and request capacity remain after both replays. The corpus and expectations stay frozen regardless of the results. [Model rates and capabilities](https://developers.openai.com/api/docs/models/gpt-5.4-mini).

Execution record. The replays used 41 of their 48 requests. Before running the supplement, the audit runner allocated the 24 supplemental requests proposed in the original validation plan. The supplement used the same ledger and the same USD 0.30 spending cap. The three corpus files and scoring rules retained their frozen content. [Validation results](live-gate-3-review.md).
