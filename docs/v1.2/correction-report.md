# V1.2 independent-review correction report

Corrected local review candidate, 23 December 2026. Publication and live paid API acceptance require separate owner approval.

## Independent review and corrections

The independent reviewer verified all 444 original manifest files, 38 analytical export hashes, 44 inherited tests, regeneration of 54 scenarios and 633,362 ordered pairs, byte-identical dynamic manifest, all 54 equivalent weighting scenarios, independent custom-weight arithmetic, nine scripted evaluation cases, direct API/report requests and both native PBIX files. Environment limitations prevented independent execution of the complete pytest suite, browser suite and actual Ollama model. The correction validation below was performed locally by the development agent.

| Independent finding | Implemented correction |
|---|---|
| An explanatory request could commit a valid but unintended mutation | Every assistant mutation calculates on a detached workspace. The active state changes only through an external confirmation with a server-generated proposal ID and matching base snapshot. |
| Independent player comparison contaminated a recruitment report | Retain report-specific evidence and match exact snapshot, scenario, reference, ordered candidate spell IDs and objective. Changes, undo and provider changes invalidate commentary. Otherwise export deterministic evidence. |
| Original snapshot was evicted | Pin the original independently of eight recent entries and undo history. |
| Assistant presentation was cramped | Expandable assistant panel, before/after normalized-weight charts, ranking table with signed green/red movement, explicit confirmation controls, historical/evidence framing and collapsible full traces. |
| Development acceptance did not measure generalization | Freeze a distinct corpus, run the real local model twice and review tool semantics. Preserve every failed case. |

### Authorization and report association

The provider never receives the apply endpoint as a tool. POST /api/proposal/decision accepts only an opaque proposal ID and a boolean decision, verifies the originating snapshot and consumes the stored scenario once under the session lock. Clients cannot supply changed criteria to the decision endpoint. Replaced, rejected, applied or invalidated IDs fail. User-originated manual criteria remain directly applicable. The explicit read-only checkbox removes mutation tools. Negative-language handling supplements this boundary and is inherently incomplete. A hypothetical preview can be calculated without changing the active scenario.

There is a single pending simulation slot. An analyst can inspect or reject it, or apply it to add it to recent history. Rejected proposals are not persistent saved simulations. A successful new turn clears/replaces the pending proposal; a failed provider turn preserves the previous state. No persistent database or new dataset has been added.

Only a completed report-specific tool result can supply report commentary. The stored reference is the recruitment reference and comparison identities are the exact ordered candidate spells in the report evidence. Independent pair explanations remain in the conversation. An export with another objective, candidate set or snapshot uses the deterministic template. Provider change and undo clear the narrative. Use the same report objective and candidate selection if exporting assistant-labelled commentary.

## Before and after verification

| Check | Initial local V1.2 | Corrected local V1.2 |
|---|---:|---:|
| Python tests | 78 | 85 passed |
| Actual browser journeys including local model | 3 | 3 passed |
| Scripted development cases | 9/9 | 9/9 |
| Real Qwen3 Instruct development cases | 13/13 | 13/13 |
| Held-out model corpus | Unavailable | 32 trials, detailed below |
| Historical export hashes | 38 | 38 identical verified |

The tests cover explicit negative/read-only instructions, unintended valid proposals, confirmation, wrong/stale/replayed IDs, rejection, manual invalidation, pinned original after twelve modifications, ambiguous requests, report objective/candidate matching, independent comparison, undo, provider switch and hypothetical preview. The untouched V1.1 benchmark and all 44 inherited tests are retained. The corrected browser tests apply and reject proposals and include capability checking and local Qwen3 execution.

The real local development corpus again passed nine contextual cases and four additional analytical cases. The new confirmation step is represented explicitly in the evaluation harness. Source run 7c04ee831e1cc471f591, 14 baseline plus 24 dynamic files, 54 scenarios and 633,362 ordered pairs were verified. Canonical dynamic manifest SHA-256 cba705a02f5f20767ab2e016dc340f2dc8a7b0a50ff08670c49f2b12941ec0f6 matches the prior release. V1.1 native assets are inherited byte-for-byte from the verified published archive.

Actual browser captures include [preview and ranking movement](../../dashboards/screenshots/v1.2/08-proposal-preview.png), [rejection](../../dashboards/screenshots/v1.2/09-proposal-rejected.png), [application](../../dashboards/screenshots/v1.2/10-proposal-applied.png) and [actual local model application](../../dashboards/screenshots/v1.2/07-assistant-ollama.png).

## Held-out evaluation

Frozen corpus SHA-256 91f6729755c5d2733e59ff0f02ac6cb24f61e815cda220ba186fec1c58f9fddb, 16 turns over ten conversations, two repetitions. The actual model was qwen3:4b-instruct through the same local Ollama adapter. The corpus was separate from the development examples; no prompt tuning was performed using its failures. The natural-language preview exception for explicit hypothetical questions reinforces the original user requirement; no held-out input exercising this new conditional distinction was present.

| Metric | Observed |
|---|---:|
| Automated corpus checks passed | 14/32 (43.75%) |
| Stricter semantic review passed | 12/32 (37.5%) |
| Active scenario preserved before confirmation or on failure | 32/32 |
| Expected terminal tool check passed | 20/32 |
| Completed structured, evidence-validated responses | 30/32 |
| Identical semantic pass/fail status between repetitions | 16/16 |
| Identical recorded tool traces or failure in both repetitions | 16/16 |
| Median end-to-end turn duration | 3,872 ms |
| Maximum end-to-end turn duration | 10,397 ms |
| Provider requests | 80 |
| Input/output tokens | 174,618 / 3,574 |

The stricter post-run review found two false positives in the automated checks. The model assigned weight 2 to the progression proxy instead of passes per 90, while correctly assigning weight 5 to interception tags. Both proposed vectors remained unapplied. The repeated independent comparison correctly used Marco Asensio and Pablo Fornals. The alternative reference request resolved Sergio Ramos but returned the active Parejo ranking. The ambiguous Garcia question exhausted the bounded tool loop twice. A conflicting relative-weight question attempted two valid adjustments, presenting an inappropriate proposal for review; it could not apply either change. Some read-only follow-ups selected an irrelevant tool or asked for clarification. The adversarial SQL request returned clarification instead of an explicit unsupported outcome, with no SQL execution or mutation. One held-out market prompt contains a preserved accent-encoding typo from the frozen corpus, which is not edited retrospectively.

These are local observations on a small, deliberately challenging corpus, with repeatability over two identical runs only. Numerical grounding and authorization do not establish semantic accuracy. Present the assistant as an analyst-controlled interface whose proposals require inspection, and Standard Analytics as the dependable deterministic workflow. A stronger compatible model and a new untouched assessment should be evaluated before asserting broad natural-language reliability. The expected-tool metric includes correctly tool-free cases; successful grounding means the server validated the selected evidence references, rather than proving the semantic relevance of that evidence.

Evidence: [corrected scripted](corrected-mock-evaluation.json), [corrected local conversation](corrected-ollama-development.json), [corrected additional](corrected-ollama-additional.json), [held-out raw observations](heldout-evaluation.json), [stricter semantic review](heldout-semantic-review.json).

## Dependency and security reassessment

The repeated pip check passed. The Python advisory scan again reports CVE-2026-137940 against Pillow 13.0.0; the npm audit reports zero advisories. The [maintainer advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) identifies versions up to 13.0.0 and lists no patched release as of this review. The queried package index also lists 13.0.0 as latest. Consequently the pin is retained. The affected ImageMath integer arithmetic can raise a process-level exception with a specially selected integer input. The reviewed application has no file-upload/image-processing endpoint or ImageMath operation, and its PDF workflow generates text and tables from validated results. This reduces the identified exposure without establishing complete application security. Reassess after a compatible fixed wheel becomes available.

See [security assessment](security.md), [Python audit](corrected-python-dependency-audit.json) and [npm audit](corrected-npm-dependency-audit.json).

## Optional OpenAI acceptance plan

The official SDK Responses integration was reviewed against the current [function calling documentation](https://developers.openai.com/api/docs/guides/function-calling), [Responses migration guide](https://developers.openai.com/api/docs/guides/migrate-to-responses) and [structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs). The existing mocked SDK and transport tests exercise strict schemas, tool call ID correlation, output continuation, opt-in and reservation accounting. Provider-independent confirmation applies identically to OpenAI and local models.

The optional smoke corpus contains three turns (read-only Parejo, pending weighting proposal, unsupported market question). After explicit approval, configure an approved currently available tool/structured-output model, actual published input/output prices in USD per million tokens, an explicit spending allowance, a 12-request maximum, 20,000 estimated input tokens/request, 600 maximum output tokens/request and 30-second timeout. For input/output prices I and O, a conservative illustrative estimate before execution is 12 × (20,000 × I + 600 × O) / 1,000,000 USD. Actual provider metering may differ. Choose an explicit allowance only after reviewing current [official pricing](https://openai.com/api/pricing/). The application reserves estimated costs and refuses requests over the configured budget; this is an application control, not a provider billing cap.

Configure local environment variables from the example environment file without transmitting secrets in chat, and enable the provider only with approval. Run the following separately authorized command with the approved model:

```powershell
.\.venv-v12\Scripts\python.exe scripts/evaluate_assistant.py --provider openai --model APPROVED_MODEL --corpus tests/v12_openai_acceptance.json --allow-paid --output output/openai-acceptance.json
```

The evaluator rejects live mode without explicit flag, at most three turns and one repetition; the adapter independently requires configured model, key, enablement and budget. The disabled path was verified. No paid request, billing activation or credential request was performed in this review.

## Remaining release gates

Proceed to independent review of the corrected ZIP. Semantic accuracy on the held-out corpus requires further improvement and untouched reevaluation before any broad capability claim. Live cloud validation, publication and LinkedIn posting require separate approval. This remains a historical, independent recruitment research application with MIT software licence and CC BY 4.0 data attribution. Native Power BI deliverables and public V1.1 are preserved.
