# V1.2 reliability and release readiness

The later [release candidate validation](release-candidate-validation.md) records the completed extended evaluation and live browser demonstration. The checkpoint below describes the earlier smoke-test milestone.

29 December 2026. Local candidate only. The approved live OpenAI smoke test passed 3/3 cases. Broader provider evaluation, independent review and publication approval remain outstanding.

The branch resumed from corrected commit 3c68315. The existing Responses adapter now reserves against an aggregate SQLite ledger shared by processes in the checkout, recognizes refusals and incomplete outputs, rejects replayed call IDs, and requests encrypted reasoning for stateless continuation. Mocked SDK transport verifies request serialization, multi-step correlation, auth, quota, rate limits, timeout, connection failure and sanitized refusals without contacting OpenAI. Local Ollama, Standard Analytics and the scripted mock remain separate operating modes. The application never automatically retries cloud requests. A deliberate fresh submission can consume another reservation.

The assistant can compare a pending proposal with the pinned original without consuming confirmation. It recognizes explicit minutes requirements, preserves strict scenario validation and stops unresolved identity searches with a clarification in scoped cases. Clearly exclusive and explicitly quantified metric assignments can be bound to canonical metric IDs. Ambiguous weighting instructions sometimes still need a user clarification. The engine calculates all displayed statistics and any assistant-originated scenario remains a preview until the analyst accepts its server-issued ID.

| Cohort | Semantic or scripted result | Scenario integrity | Median turn |
|---|---:|---:|---:|
| Previous frozen held-out review | 12/32 | 32/32 | 3,872 ms |
| First new frozen corpus | 7/11 | 11/11 | 5,764 ms |
| Second new frozen corpus | 9/10 | 10/10 | 3,621 ms |

The first new corpus was preserved in full. It had a cold local timeout, a wrong metric ID, and two inadequate clarifications. That evidence informed three guards: bounded explicit metric binding, earlier clarification for explicitly undecided weights and clarification when a benchmark search returns multiple matches. The second corpus was assembled and frozen before its first run. Its SHA-256 is 043bf4e4c60687e672e73b162c752ac3499b2793b5823ba7bd04b763c6990078. Every case was retained, including the two-candidate comparison that incorrectly asked for clarification. Case scoring includes explicit proposal criteria, terminal tool, exact normalized weights when applicable, numerical or evidence assertions and scenario integrity. The first run used 25 provider calls, 49,576 reported input tokens and 923 output tokens. The second used 18 calls, 38,821 input and 567 output, with maximum duration 4,547 ms. Ollama ran locally with no API cost.

The second corpus met 85% on this small evaluation. It does not establish broad semantic reliability or a fair head-to-head provider comparison. The earlier corpus and prior independent-review results remain available. Comparing the same fixed corpus with OpenAI and a larger independent set is a subsequent gate.

[First run](reliability-untouched-results.json) · [Second run](reliability-round2-results.json) · [Previous independent review](correction-report.md)

## Verification

The full Python suite passed 96 tests. The TypeScript/Vite build succeeded. The real local browser suite exercises capability checks and preview confirmation. The historical analytical snapshot still verifies 14 baseline plus 24 dynamic hashes, 54 scenarios and 633,362 ordered pairs. Manifest SHA-256 remains cba705a02f5f20767ab2e016dc340f2dc8a7b0a50ff08670c49f2b12941ec0f6. Both public Git tags point to their original commits and the ZIP inherits the native Power BI deliverables from the verified V1.1 release archive.

Dependency compatibility passed. npm reported zero advisories. The Python scan retained Pillow CVE-2026-137940 on 13.0.0. The queried index still lists 13.0.0 as latest and the maintainer advisory lists no patched release. The application lacks the affected ImageMath operation and image-upload route. [Python audit](reliability-python-audit.json) · [npm audit](reliability-npm-audit.json) · [Maintainer advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)

## Live acceptance decision

The owner approved one GPT-5.4 mini smoke test with a 12-call ceiling and a USD 0.30 application allowance. It passed all three cases using six requests and USD 0.01174425 estimated usage. Cloud enablement was disabled afterward. See [live smoke results](openai-smoke-validation.md) and [model pricing, scope and Windows configuration](openai-live-gate.md). V1.2 publication remains gated on approval.
