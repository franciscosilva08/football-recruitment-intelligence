# V1.3 independent review corrections

The independent reviewer verified the 540-file candidate, all 38 historical analytical exports, SQLite integrity, the original Parejo benchmark, 90 additional scenarios and nine scripted assistant turns. This revision addresses the specific competition, club-filter and chart findings and preserves the original review archive and published Power BI evidence.

## Competition intent and confirmation

The assistant binds explicit scope qualifiers to their roles. Searching only the Bundesliga while excluding the Premier League retains Germany alone. A La Liga reference with Premier League candidates retains the Spanish reference and uses England alone for candidate eligibility. If the user asks to include every available league except a named subset, the excludes apply to the complete catalog. A standalone exclusion narrows the active candidate scope. An empty result of scope subtraction requests clarification since an empty filter list in the API otherwise follows the reference. Explicit alternatives and ambiguous reference wording also request clarification. Recognized unsupported competition-season requests yield an unsupported response.

The backend preserves model arguments that already express the requested scope. The trace records independently bound changes to model arguments. For unclear or unsupported requests, local clarification can complete before a provider is called. The assistant calculates proposals on a fork. A user must explicitly apply a proposal for it to change the active scenario. Reading the current shortlist preserves a pending proposal.

## Club filter reconciliation and proportions

Every scope update uses the same server-side membership validation. An incompatible proposed club filter returns a 409 with the compatible subset. The interface lets the user cancel or explicitly apply the scope with only those compatible restrictions. An assistant preview encountering a conflict asks the user what to remove or replace. Undo and restore preserve the scope and club criteria from the saved scenario.

With all five competitions selected and AFC Bournemouth as the only candidate club, the Ligue 1 drill-down first asks for approval to remove that restriction. Cancelling leaves the current results in place. Explicitly clearing the incompatible filter yields 35 eligible Ligue 1 profiles under the reviewed criteria. The eligibility chart displays each competition's own denominator. Under Parejo's five-league criteria, the Bundesliga bar shows 36 of 110, or 32.7%. A zero-sized cohort has no percentage. [Corrected chart](../../dashboards/screenshots/v1.3/eligibility-by-competition.png), [Club-filter confirmation](../../dashboards/screenshots/v1.3/club-scope-confirmation.png).

## Scripted and held-out evaluations

Reproduce the 18-turn evaluation with the application environment.

```powershell
.\.venv-v12\Scripts\python.exe scripts\evaluate_multileague_assistant.py
```

The harness loads the verified five-league catalog. Fixed tool submissions exercise the orchestration layer and real analytics. Checks compare the exact executed tool sequence, arguments and audited rewrites, normalized weights, numeric and identity evidence, active and original snapshots, and the apply or reject outcome. These are scripted integration tests. [Scripted corpus](../../tests/v13_multileague_assistant.json), [Recorded results](scripted-assistant-results.json).

The separate 12-turn OpenAI held-out plan uses a different set of messages and frozen expectations. The live evaluator checks submitted and executed scope arguments separately. Its reports retain failures as well as successes, including application scope clarifications that require zero provider requests. An evidence or argument mismatch blocks automated application. The original nine-turn historical corpus remains separately repeatable. [Held-out cases](../../tests/v13_openai_heldout.json).

The frozen held-out corpus SHA-256 is `7f866514184e909329aa9f7146f56c9f387a031c405902a6bc941abea44baa0d`.

The approved initial run used the pinned GPT-5.4 mini snapshot and a separate USD 0.90 application allowance, at most 48 provider calls, 24,000 estimated input units and 600 output tokens per request. It scored 7 of 12 and preserved scenario integrity throughout. The original results and the corrections verified offline are available for review. [Held-out evaluation report](openai-heldout-review.md), [Official GPT-5.4 mini pricing](https://developers.openai.com/api/docs/models/gpt-5.4-mini).

Future multi-provider migration is documented separately, with explicit identity namespaces and metric equivalence gates. [V1.4 provider migration design](v1.4-provider-migration.md).
