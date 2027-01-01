Football Recruitment Intelligence V1.3.0 adds recruitment screening across five Wyscout domestic competitions from 2017/18. The React and TypeScript workspace supports independently selected reference and candidate competitions, within-competition and pooled percentiles, eligibility breakdowns, explainable player comparisons and exportable scouting reports.

## Release assets

- [Complete Windows release archive](https://github.com/franciscosilva08/football-recruitment-intelligence/releases/download/v1.3.0/football-recruitment-intelligence-v1.3.0.zip) with source, sample data, the portable analytical catalog, tests, production web assets, screenshots and evaluation records.
- [SHA-256 checksums](https://github.com/franciscosilva08/football-recruitment-intelligence/releases/download/v1.3.0/SHA256SUMS-v1.3.0.txt) for the ZIP and both preview images.
- [Five-league recruitment preview](https://github.com/franciscosilva08/football-recruitment-intelligence/releases/download/v1.3.0/multi-league-recruitment.png) and [assistant evidence preview](https://github.com/franciscosilva08/football-recruitment-intelligence/releases/download/v1.3.0/assistant-evidence-1920x1080.png). The assistant image shows the scripted browser demonstration. Live examples come from the evaluation traces.

## Running and reviewing the project

Extract the ZIP on Windows with Python 3.12 and Node.js 22 installed. Run `powershell -NoProfile -ExecutionPolicy Bypass -File .\run_v13.ps1 -Test` from the extracted directory, then open `http://127.0.0.1:8000`. Start with Standard Analytics or load the Dani Parejo demonstration. Configure local Ollama or supply your own OpenAI credentials to enable conversational tools. The application opens with cloud usage disabled. Assistant proposals require explicit confirmation. [Technical reference](https://github.com/franciscosilva08/football-recruitment-intelligence/blob/v1.3.0/docs/v1.3/technical-reference.md).

## Validation and limitations

The latest frozen OpenAI replays each scored **11/12 strictly correct**. An independent six-turn generalisation holdout scored **4/6**. Scenario integrity held in all **30/30** evaluated turns, and the live run exercised bounded evidence recovery. Contextual tool selection and separation of a peer's league from the reference league remain limitations. The data describe historical player activity and support screening for further review. [Full live evaluation, failures and semantic adjudication](https://github.com/franciscosilva08/football-recruitment-intelligence/blob/v1.3.0/docs/v1.3/live-gate-3-review.md) · [Representative examples](https://github.com/franciscosilva08/football-recruitment-intelligence/blob/v1.3.0/docs/v1.3/recruitment-examples.md).

The final regression checkpoint passed **238 Python tests**, **18 Edge browser tests** and **27 scripted assistant turns**. The production frontend built successfully. All **38** historical analytical export hashes and the exact Dani Parejo benchmark were verified. [Validation record](https://github.com/franciscosilva08/football-recruitment-intelligence/blob/v1.3.0/docs/v1.3/validation.md).

The original software is MIT-licensed. Wyscout-derived data retain [CC BY 4.0 attribution](https://github.com/franciscosilva08/football-recruitment-intelligence/blob/v1.3.0/DATA_ATTRIBUTION.md). Native Power BI deliverables remain available through the [historical V1.1 release](https://github.com/franciscosilva08/football-recruitment-intelligence/releases/tag/v1.1.0). The next milestone is [V1.4 Multi-Provider and Multi-Season Data Integration](https://github.com/franciscosilva08/football-recruitment-intelligence/blob/v1.3.0/docs/v1.3/v1.4-provider-migration.md).
