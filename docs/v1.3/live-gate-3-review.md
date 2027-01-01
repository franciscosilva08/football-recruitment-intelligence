# V1.3 OpenAI reliability validation results

Both frozen 12-turn replays met the strict acceptance target of **11/12** on `gpt-5.4-mini-2026-03-17`. Scenario integrity held in every turn across all three corpora. The independently frozen six-turn generalisation sample scored **4/6**, exposing one model tool-routing limitation and one application scope-binding limitation. These results accompany V1.3.0. The optional sample provides evidence about new requests beyond the two replays. [Freeze record and hashes](live-gate-3-freeze.md) · [Release notes](github-release-notes.md).

## Measured results

| Metric | Original replay | Independent replay | New generalisation sample |
|---|---:|---:|---:|
| Strict correctness | 11/12 | 11/12 | 4/6 |
| Scenario integrity | 12/12 | 12/12 | 6/6 |
| Explicit confirmations through the harness | 2 | 2 | 1 |
| Explicit cancellations through the harness | 4 | 3 | 0 |
| Responses API requests | 20 | 21 | 10 |
| Input tokens reported by OpenAI | 70,732 | 75,330 | 32,912 |
| Of which cached input tokens | 21,888 | 20,992 | 16,768 |
| Output tokens reported by OpenAI | 1,022 | 1,017 | 434 |
| Conservative estimated cost in USD | 0.057648 | 0.061074 | 0.026637 |
| Median provider request time | 1.06 s | 0.87 s | 0.87 s |
| Provider request time range | 0.63–3.77 s | 0.51–3.05 s | 0.51–2.25 s |
| Median complete turn time, including local decisions | 2.35 s | 2.11 s | 2.12 s |
| Median complete turn time, API-backed turns only | 2.81 s | 2.34 s | 2.32 s |

The shared ledger recorded **USD 0.145359** over **51 requests**, against the authorised maximum of **USD 0.30**. The previously frozen pair used USD 0.118722, leaving enough for the supplement. Across the three runs OpenAI reported 178,974 input tokens and 2,473 output tokens. Applying the published cached-input rate to the 59,648 cached tokens gives an estimated USD 0.105097. The application uses the higher uncached-rate estimate to enforce its cap. All 51 calls reported usage. These figures are application estimates from provider telemetry. [Model pricing](https://developers.openai.com/api/docs/models/gpt-5.4-mini).

| Corpus | Strict results and per-turn timing | Provider requests and executed evidence |
|---|---|---|
| Original replay | [Results](live-gate-3-original-results.json) | [Audit](live-gate-3-original-provider-audit.jsonl) |
| Independent replay | [Results](live-gate-3-independent-results.json) | [Audit](live-gate-3-independent-provider-audit.jsonl) |
| Generalisation | [Results](live-gate-3-generalisation-results.json) | [Audit](live-gate-3-generalisation-provider-audit.jsonl) |

## What the runs verified

- The first two suites verified the planned competition exclusions, qualified historical player lookup, confirmed scenario changes, pooled percentile previews and continued use of the active reference. The generalisation sample also resolved Marek Hamsik to Napoli in Serie A, used Bundesliga and La Liga candidates, and returned the two expected leaders in the following read-only turn. It handled an unsupported Ligue 1 season without a provider request.
- Original-corpus turn 12 exercised the live corrective path. The model first returned an answer with an empty evidence list. The assistant rejected it and sent one corrective instruction. The subsequent two requests obtained catalog coverage via the correct tool and cited `E1`. The user-facing response came from the verified coverage evidence. The active scenario remained unchanged.
- The log showed zero fabricated analytical results and zero unconfirmed changes. Across the three corpora, five proposals were applied by the harness at explicit frozen confirmation steps after validating arguments and evidence. Seven other proposals were cancelled. Every assistant turn preserved the active snapshot before the proposal decision.

## Failures and attribution

| Corpus and turn | Observed behavior | Assessment |
|---|---|---|
| Original, 2 | On a read-only question about who led the active shortlist, the model called the snapshot comparison tool with `target: proposed`. No proposal was pending. The application rejected the unavailable target. | Model tool and state selection error. The application protected the workspace, but its correction path addresses final-answer evidence and does not recover this invalid tool target. |
| Independent, 7 | Asked for entrants relative to the original scenario, the model selected `scenario-0` and returned nine entrants and 41 active eligible profiles. | Exact alias mismatch under the frozen scorer. The deterministic comparison against `original` returned evidence identical to the live evidence in this workspace. The independent replay remains **11/12 strict**. Separate semantic adjudication is **12/12**. |
| Generalisation, 3 | The server recognised the requested pooled percentile preview, but the model returned a generic clarification without calling the required tool. | Model tool-dispatch limitation. The application delegates that dispatch even when it has already resolved the intended operation. The pooled result was available from the active scenario. |
| Generalisation, 4 | The model resolved N. Keïta at RB Leipzig and submitted the correct reference and peer spell IDs. The server returned a competition-scope clarification. | Application scope-binding limitation. The interpretation attached the peer's Bundesliga mention to the active Serie A reference. The same submitted spell IDs produced a deterministic score of 77.7916802766399 when passed directly to the typed comparison tool. That figure is an offline diagnostic. The live turn returned no similarity. |

The generalisation failures were not adjudicated as passes. The previous repeat and independent results, **10/12** and **7/12 strict**, remain preserved alongside their original traces. The frozen scorer was reused. The follow-up engineering direction is to validate separate reference and peer roles through typed request constraints and use resolved application intent to route unambiguous calls. Evaluate that change with new role-separated and multi-turn cases before making broader reliability claims. [Prior strict record and separate adjudication](live-gate-2-review.md) · [Assistant architecture](assistant-reliability.md).
