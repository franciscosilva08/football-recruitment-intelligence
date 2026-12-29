# Football Recruitment Intelligence V1.2.0

Final review corrections clarify shortlist movement counts, give analysts recovery options when validation rejects a response, and require expected arguments and normalized weights before automated evaluation confirmation. These changes were tested offline. The live results below retain their original scope.

V1.2 brings the verified historical Power BI workflow into a local recruitment application. Analysts can change metric weights, explain a shortlist, preview the impact of a recruitment strategy, decide whether to apply it and export the result as a scouting report.

- FastAPI and React/TypeScript workspace with position-specific custom metric weights, player comparisons, pinned scenario history, undo and sensitivity analysis.
- Deterministic PDF and CSV scouting reports with traceable criteria, metric contributions, source attribution and limitations.
- Optional GPT-5.4 mini with locally configured credentials, free local model execution through Ollama, and Standard Analytics for the full manual workflow.
- Typed analytical tools, server-rendered evidence, standalone confirmation for scenario changes, and an application spending ledger for cloud use.

GPT-5.4 mini passed 32 of 35 frozen scouting turns, and local Qwen3 4B Instruct passed 25 of the matched 35. Scenario integrity held in every turn on both providers. The case records include all failures. The genuine live Edge walkthrough follows the Parejo shortlist from player selection to report download. [Evaluation](extended-provider-evaluation.md) · [Demonstration](openai-interview-demo.md)

## What to download

Use the complete release ZIP for the web workspace, source, installation scripts, tests, documentation, verified analytical exports and editable V1.1 Power BI project. The inherited standalone PBIX and native five-page PDF give separate Power BI options. The archive includes a per-file hash manifest. Start with `run_v12.ps1 -Test` on Windows with Python 3.12 and Node.js 22.

The analysis is based on historical La Liga 2017/18 event data. Similarity describes resemblance in observed metrics. Review the squad's tactical requirements, video and current evidence before making recruitment decisions. The original project code is MIT. Distributed Wyscout-derived data and results retain CC BY 4.0 attribution. [Data attribution](../../DATA_ATTRIBUTION.md) · [Validation and limitations](release-candidate-validation.md)
