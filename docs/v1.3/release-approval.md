# Football Recruitment Intelligence V1.3.0 release approval brief

V1.3 extends the historical scouting workflow to five domestic Wyscout competitions in 2017/18. The React and TypeScript workspace supports recruitment by competition-season, within-competition and pooled percentiles, shortlist comparison and evidence-backed reports. It preserves the original Dani Parejo benchmark. Previously published Power BI reports remain available as historical portfolio evidence.

## Proposed release highlights

- Verified provenance and coverage for five historical competition-seasons. Stable player club spells, scope-specific ages and complete-case eligibility support cross-league analysis.
- Reference and candidate controls, scope-aware rankings, explicit club-filter reconciliation and interpretable feature contributions in the web workspace.
- Optional conversational support using typed analytical tools, explicit user confirmation before applying changes and local OpenAI spending controls. Standard Analytics is available without a provider. The application also supports locally configured Ollama.
- Two strict 12-turn live suites reached 11/12 each, with scenario integrity across all 30 evaluated turns. A six-turn generalisation sample reached 4/6 and identified limitations around contextual tool selection and peer competition qualifiers. [Full live results](live-gate-3-review.md).

## Install and review

On Windows with Python 3.12 and Node.js 22, run the launcher from the extracted archive or checkout. Use `-SetupOnly -Test` for validation without starting the workspace. The launcher serves the application on `http://127.0.0.1:8000` by default. Configure a provider in Settings when you want conversational use. OpenAI is opt-in and requires user-supplied local credentials. [Technical reference](technical-reference.md).

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\run_v13.ps1 -Test
```

The approval archive includes source, dependency pins, tests, production web assets, the verified portable analytical catalog, historical exports, screenshots, and all three latest evaluation records. It has a SHA-256 sidecar. Original application code uses MIT. The underlying Wyscout public soccer match event data is attributed separately under CC BY 4.0. The dataset covers 2017/18 and describes historical activity. Scouting decisions require further football and current-source evidence. [Source acceptance and attribution](source-acceptance.md) · [Final validation](validation.md).

The owner approved publication after reviewing this checkpoint. The release retains all earlier public tags and release assets. [V1.3.0 release notes](github-release-notes.md).
