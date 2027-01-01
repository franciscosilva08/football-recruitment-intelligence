# Football Recruitment Intelligence

The local V1.3.1 review adds shared player search and context-aware eligibility. [Review notes](docs/v1.3/player-search-review.md).

## V1.3.0 multi-league recruitment

V1.3.0 extends recruitment screening to five historical Wyscout competitions in 2017/18, covering 1,826 fixtures, 3.07 million events and 2,691 player-club profiles. Select a reference club spell, choose candidate competition-seasons, and compare within-competition and pooled percentiles. The original Dani Parejo demonstration remains available.

[Download V1.3.0 and its SHA-256 checksums](https://github.com/franciscosilva08/football-recruitment-intelligence/releases/tag/v1.3.0). The complete archive includes the portable catalog and verified historical exports. On Windows, install Python 3.12 and Node.js 22, extract the archive, then run the launcher.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\run_v13.ps1 -Test
```

Open the local workspace at `http://127.0.0.1:8000`. Standard Analytics runs without a model. Settings supports local Ollama and optional OpenAI with user-supplied backend credentials. Assistant proposals require explicit confirmation before they change the active scenario.

![V1.3 five-league recruitment shortlist and competition eligibility breakdown](dashboards/screenshots/v1.3/multi-league-recruitment.png)

Both frozen GPT-5.4 mini replays scored **11/12 strict**. The separately frozen generalisation holdout scored **4/6**. All **30/30** turns preserved scenario integrity. The traces show live evidence recovery and remaining limitations in contextual tool selection and peer competition qualifiers. Historical similarity supports screening and further video review. [Live validation and remaining limitations](docs/v1.3/live-gate-3-review.md).

- [Setup, methodology and architecture](docs/v1.3/technical-reference.md)
- [Data coverage, licensing and source acceptance](docs/v1.3/source-acceptance.md)
- [Validation, benchmarks and genuine browser captures](docs/v1.3/validation.md)
- [Independent-review corrections and assistant evaluation plan](docs/v1.3/independent-review-corrections.md)
- [Representative AI-assisted recruitment examples](docs/v1.3/recruitment-examples.md)
- [Assistant reliability refinement and snapshot adjudication](docs/v1.3/assistant-reliability.md)
- [Release notes and verification](docs/v1.3/github-release-notes.md)
- The React workspace is the primary V1.3 analytical interface. The [published V1.1 Power BI report](https://github.com/franciscosilva08/football-recruitment-intelligence/releases/tag/v1.1.0) remains available as historical portfolio evidence.
- [Development record](docs/v1.3/progress.md)

## V1.2.1 workspace redesign

The local V1.2.1 build opens on Home without an active reference. Find similar players by choosing a reference, open **AI Assistant**, or deliberately load the Dani Parejo demonstration. New assistant proposals require **Apply proposal**, including when the assistant selects the initial reference. Restore recent scenarios from Home or from the analytical toolbar.

The V1.2.1 workspace changes are included in V1.3.0. [UX redesign and desktop/mobile captures](docs/v1.2.1/ux-redesign.md) · [Local validation](docs/v1.2.1/validation.md)

The final review adds a shared assistant panel on Recruitment, Player Comparison and Strategy Simulation. It also adds a manual priority preview and a Similarity Breakdown that separates player measures, metric importance and distance shares. [Scouting workflow and screenshots](docs/v1.2.1/scouting-experience.md)

**V1.2.0 | AI-assisted Recruitment Intelligence**

V1.2 adds a FastAPI and React/TypeScript recruitment workspace, custom position-specific metric weights, scenario history, evidence-grounded assistant tools, and PDF/CSV scouting reports. Run Standard Analytics without a model, use Ollama locally, or configure the optional OpenAI provider with your own backend credentials. GPT-5.4 mini passed 32 of 35 frozen scouting evaluation turns (91.4%) with 35 of 35 scenario-integrity checks. The scores describe the original live evaluation. The final review corrections were validated offline. [Download V1.2.0](https://github.com/franciscosilva08/football-recruitment-intelligence/releases/tag/v1.2.0).

![V1.2 recruitment workspace in Standard Analytics](dashboards/screenshots/v1.2/01-recruitment.png)

### Start the workspace

Install Python 3.12 and Node.js 22 on Windows. From the extracted review archive:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\run_v12.ps1 -Test
# Subsequent runs with installed dependencies and a built frontend
powershell -NoProfile -ExecutionPolicy Bypass -File .\run_v12.ps1 -Offline
```

Open `http://127.0.0.1:8000`. The same server supplies the compiled frontend, typed API and verified analytical engine. No API key, Ollama or internet connection is required after setup for Standard Analytics. Assistant-originated changes appear as previews and require explicit Apply proposal confirmation. The original recruitment baseline is pinned. The review archive includes both the validated historical export inventories and the original native Power BI deliverables.

- [Installation and user guide](docs/v1.2/user-guide.md)
- [Architecture and analytical contracts](docs/v1.2/technical-reference.md)
- [Independent-review corrections and current validation](docs/v1.2/correction-report.md) · [Initial V1.2 validation](docs/v1.2/final-review.md)
- [Reliability checkpoint](docs/v1.2/reliability-checkpoint.md) · [Optional OpenAI acceptance plan](docs/v1.2/openai-live-gate.md)
- [Current release readiness and local model evaluation](docs/v1.2/reliability-release-readiness.md)
- [Matched GPT-5.4 mini and Ollama evaluation, including failures](docs/v1.2/extended-provider-evaluation.md)
- [Live OpenAI interview demonstration, five genuine screenshots and example exports](docs/v1.2/openai-interview-demo.md)
- [Release validation and archive inventory](docs/v1.2/release-candidate-validation.md)
- [Actual comparison](dashboards/screenshots/v1.2/02-comparison.png), [simulation](dashboards/screenshots/v1.2/03-simulation.png), [report export](dashboards/screenshots/v1.2/04-reports.png), [scripted assistant demonstration](dashboards/screenshots/v1.2/05-assistant-mock.png), [settings](dashboards/screenshots/v1.2/06-settings.png)
- [Actual local Ollama assistant — live function calling and recalculated weights](dashboards/screenshots/v1.2/07-assistant-ollama.png)
- [Hypothetical strategy preview](dashboards/screenshots/v1.2/08-proposal-preview.png), [rejected proposal](dashboards/screenshots/v1.2/09-proposal-rejected.png), [confirmed strategy](dashboards/screenshots/v1.2/10-proposal-applied.png)
- [Representative PDF scouting report](docs/v1.2/samples/sample-scouting-report.pdf) and [CSV](docs/v1.2/samples/sample-scouting-report.csv)

## Published V1.1 foundation

An independent football data engineering and analytics project by Francisco Silva, using Python, SQLite and Power BI. Explore historical player profiles, choose a reference spell, screen candidates using recruitment criteria and explain statistical resemblance with weighted percentile gaps. The original Dani Parejo case remains a verified reproducibility benchmark.

![V1.1 recruitment overview](dashboards/screenshots/v1.1/recruitment-overview.png)

[V1.1.0 release and complete ZIP](https://github.com/franciscosilva08/football-recruitment-intelligence/releases/tag/v1.1.0) · [Standalone PBIX](dashboards/exports/v1.1/Recruitment.pbix) · [Five-page native PDF](dashboards/exports/v1.1/Recruitment.pdf) · [Methodology and user guide](docs/v1.1-dynamic-recruitment.md) · [Final validation](docs/v1.1-final-validation.md)

## Project at a glance

| 380 matches | 628,659 events | 572 player/club spells | 54 scenarios | 633,362 ordered pairs |
| ---: | ---: | ---: | ---: | ---: |
| La Liga 2017/18 | Licensed Wyscout data | 10,515 valid appearances | Position, exposure, preset | Exact scenario selection and eligibility |

- **Data engineering:** verified source assets, SQLite constraints, reconstructed regulation-minute exposure, explicit quarantine rules and reproducible exports.
- **Statistical analysis:** tied average-rank percentiles, normalized strategy weights, position-aware comparison cohorts, feature-level distance contributions and alternative-strategy sensitivity.
- **Business intelligence:** five generated native Power BI pages. Saved defaults, independent searchable player choices, synchronized scenario controls, DAX eligibility and rank, and an exposure-versus-similarity talent view with age distribution.
- **Software engineering:** modular Python standard-library pipeline, 44 automated tests, strict export inventories and checksums, regression-verified scoring order, generated PBIP/PBIR/TMDL source, and reproducible installation.

## Interactive report

1. [Recruitment Overview](dashboards/screenshots/v1.1/recruitment-overview.png) — shortlist with effective eligibility criteria and ranking.
2. [Player Profile](dashboards/screenshots/v1.1/player-profile.png) — historical age, exposure and cohort percentiles.
3. [Player Comparison](dashboards/screenshots/v1.1/player-comparison.png) — paired measures, gaps, weights and contributions.
4. [Talent Identification](dashboards/screenshots/v1.1/talent-identification.png) — all eligible players' exposure and similarity, with age distribution.
5. [Methodology & Data Quality](dashboards/screenshots/v1.1/methodology-data-quality.png) — cohort completeness, source coverage and scenario sensitivity.

The report opens with Dani Parejo at Valencia, Original V1.0 weighting through the Position default preset, a 900-minute cohort, candidate age 16–23, minimum 900 minutes, score at least zero, top ten and reference club excluded. The initial result is 123 cohort spells and 27 eligible candidate spells. Search for another MID, DEF or FWD reference, adjust the recruitment filters, and inspect any valid same-position comparison spell. Candidate filters preserve cohort percentiles. The Talent page examines every eligible profile independently of the Overview top-k display limit.

## Architecture

```mermaid
flowchart LR
    A[Pinned licensed Wyscout assets] --> B[SQLite warehouse and football metrics]
    B --> C[Verified V1.0 analytical exports]
    C --> D[Dynamic scenario generator]
    D --> E[Percentiles and ordered pairs]
    D --> F[Controls, weights and provenance]
    E --> G[Typed Power Query imports]
    F --> G
    G --> H[DAX selection, eligibility and rank]
    H --> I[Five native report pages]
```

Similarity is 100 minus the weighted root-mean-square percentile gap. The comparison population uses nominal position, selected cohort exposure and complete event features. Eligibility requires the selected age, exposure, club and score criteria, and excludes the reference person across all club spells. The strategy and pair scores are generated in Python. Power BI selects the imported scenario and applies DAX eligibility/rank and explanations. The stored ordered pairs reproduce the reviewed ranking across 54 scenarios. See the [methodology](docs/v1.1-dynamic-recruitment.md), [SQLite schema](docs/sqlite-schema.sql) and [historical case study](docs/recruitment-case-study.md).

## Reproduce the project

### View immediately

Download the standalone PBIX from the [release](https://github.com/franciscosilva08/football-recruitment-intelligence/releases/tag/v1.1.0) and open it in [Power BI Desktop](https://learn.microsoft.com/power-bi/fundamentals/desktop-get-the-desktop). It contains imported data. For an independent technical review, download the **complete ZIP**, including all licensed processed exports and the native project. The large pair-score export is included in the release archive and can be regenerated from the baseline exports included in a Git clone.

### Refresh or rebuild

Install Python 3.12+ and Power BI Desktop on Windows. The core workflow has no mandatory Python packages. In PowerShell, from the extracted archive or cloned repository root:

```powershell
# Archive with the supplied dynamic CSVs (verify hashes and set local PBIP path)
powershell -NoProfile -ExecutionPolicy Bypass -File .\run_dynamic.ps1 -ConfigureOnly

# Rebuild the dynamic exports and native report from the included baseline CSVs
powershell -NoProfile -ExecutionPolicy Bypass -File .\run_dynamic.ps1

# Complete verified source acquisition and rebuild (add -Offline for a verified cache)
powershell -NoProfile -ExecutionPolicy Bypass -File .\run_dynamic.ps1 -Rebuild
```

Open `dashboards/powerbi/DynamicRecruitment/Recruitment.pbip` in Power BI Desktop and choose Home > Refresh. The script configures the local data-folder parameter. For standalone PBIX refresh, select Home > Transform data > Edit parameters > DataFolder and choose the dynamic export folder before applying changes. The first complete source acquisition uses the four pinned Wyscout assets. If an official download returns HTTP 403, see the [source card and verified offline procedure](docs/source-acceptance.md).

```powershell
$env:PYTHONPATH = 'src'
python -m unittest discover -s tests -v
# Optional metadata validation (requires online schema access)
python -m pip install -r requirements-powerbi.txt
python scripts/validate_powerbi.py --project dashboards/powerbi/DynamicRecruitment
```

The [acceptance report](docs/v1.1-final-validation.md) records the independent review, final numerical delta, actual native Desktop scenarios, timing and relocated reproducibility checks. The [published V1.0.0 release](https://github.com/franciscosilva08/football-recruitment-intelligence/releases/tag/v1.0.0), original `run.ps1`, case-study outputs and report definitions remain available.

## Limitations and roadmap

The data describe one historical season and broad recorded positions. The 600/900/1,200-minute comparison populations and curated presets are bounded; goalkeeper profiles and arbitrary Power BI weighting are outside the V1.1 report. Team style, possession, fine tactical roles, contract information, tracking and future performance require further evidence. A statistical similarity score is one starting point for professional scouting and video assessment. Power BI Desktop is tested on Windows. Built-in regional labels and numerical display separators follow Desktop's language configuration. See the [roadmap](docs/roadmap.md) for future data integration, role profiling, spatial analytics and AI research.

## Licence and source attribution

Original project software and project-owned report definitions are licensed under the [MIT License](LICENSE), copyright Francisco Silva (2026). Third-party data and data-bearing results preserve applicable source attribution and licence. Data collected by Wyscout and released by Luca Pappalardo and Emanuele Massucco (2019), [Soccer match event dataset, Figshare collection v5](https://doi.org/10.6084/m9.figshare.c.4415000.v5), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The project extracts, normalises, aggregates and analyses a historical subset. Cite [Scientific Data 6, 236](https://doi.org/10.1038/s41597-019-0247-7) and [PlayeRank](https://doi.org/10.1145/3343172). See [DATA_ATTRIBUTION.md](DATA_ATTRIBUTION.md).

This independent research project has no official affiliation or endorsement from Estoril Praia, Wyscout or any football club.
