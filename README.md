# Football Recruitment Intelligence

**V1.0 — Football Recruitment Analytics**

An independent football recruitment analytics project by Francisco Silva, combining Python, SQL, explainable player similarity models, reproducible data pipelines and interactive Power BI dashboards.

How can a recruitment analyst identify younger midfielders whose measured profiles resemble a reference player, and understand the reasons behind the shortlist? This historical case study uses Dani Parejo at Valencia in La Liga 2017/18. The platform takes licensed event data from acquisition through validation, SQL storage, metric construction, screening and interactive reporting.

![Recruitment overview — high-resolution native Power BI report preview](dashboards/exports/dashboard-preview.png)

**Explore the release:** [Power BI report (PBIX)](dashboards/exports/Recruitment.pbix) · [Five-page PDF](dashboards/exports/Recruitment.pdf) · [Historical case study](docs/recruitment-case-study.md) · [Technical validation](docs/v1-release-validation.md) · [Release downloads](https://github.com/franciscosilva08/football-recruitment-intelligence/releases/tag/v1.0.0)

## Project at a glance

| 380 matches | 628,659 events | 572 player/club season profiles | 123 reference profiles | 27 eligible candidates |
| ---: | ---: | ---: | ---: | ---: |
| Full La Liga season | Validated event archive | 10,515 player-match appearances | At least 900 valid minutes | Historical age 16–23 |

**Five Power BI pages:** [recruitment overview](dashboards/screenshots/recruitment-overview.png), [player profile](dashboards/screenshots/player-profile.png), [player comparison](dashboards/screenshots/player-comparison.png), [talent identification](dashboards/screenshots/talent-identification.png), and [methodology and data quality](dashboards/screenshots/methodology-data-quality.png).

## Engineering workflow

```mermaid
flowchart LR
    A[Pinned Wyscout research files] --> B[Python ingestion and validation]
    B --> C[(SQLite relational warehouse)]
    C --> D[Exposure and football metrics]
    D --> E[Percentile similarity and sensitivity]
    E --> F[CSV outputs and hashed manifest]
    F --> G[Power BI semantic model and dashboards]
    F --> H[Historical recruitment report]
```

- **Python 3.12+ and SQLite:** reproducible acquisition, integrity checks, relational constraints, deterministic metrics and explicit TOML configuration. The core workflow uses the Python standard library.
- **Data engineering and SQL:** stable competition, season, team and player identifiers, match-level facts, season-spell aggregates and provenance records. Three inconsistent team-match exposures are quarantined. Valid match and season exposure totals reconcile to 747,989 nominal minutes.
- **Explainable analytics:** configurable percentile-based screening, feature-level distance contributions, recruitment eligibility and sensitivity checks.
- **Business intelligence:** five generated native Power BI pages with typed Power Query imports, 12 business tables, seven business relationships, DAX calculations and filters. Source definitions are PBIP/PBIR/TMDL.
- **Software engineering:** modular Python, 33 automated tests, Git, documented input/output contracts and reproducible export hashes.

## Historical case study

The model constructs a reference cohort from complete positively weighted features within the nominal midfield group. It computes average-rank percentiles, then subtracts the weighted root-mean-square percentile gap from 100. Eligibility filters are applied after scaling. Configured zero-weight features have no role in cohort selection, scoring or equal-weight sensitivity.

| Feature | Weight |
| --- | ---: |
| Completed forward-progression proxy passes per 90 | 30% |
| Chance-creating actions per 90 | 25% |
| Shots per 90 | 15% |
| Interception-tagged events per 90 | 15% |
| Ground duel win percentage | 15% |

| Leading historical profile | Club | Similarity (0–100) |
| --- | --- | ---: |
| Fabián | Real Betis | 69.61 |
| Marco Asensio | Real Madrid | 69.31 |
| Pablo Fornals | Villarreal | 63.04 |

Fabián's result is a starting point for further video review. His measured progression and chance creation differ from Parejo's; the contribution table makes these gaps visible. Equal weighting retains nine of the top ten candidates, whereas omitting progression retains three. The weight-only scenarios preserve the complete-case cohort, and exposure-threshold scenarios recompute it using the same baseline features.

![Explainable player comparison — native Power BI page render](dashboards/exports/pdf-page-3.png)

The five features and weights were designed for this demonstrated midfield recruitment profile. Other positions require suitable feature choices and independent validation. The historical data covers one season, using nominal positions and regulation-minute exposure. Team style, possession, fine-grained tactical roles, transfer availability and future player performance require further evidence. Scores quantify statistical resemblance.

## Run the project

### View the report immediately

Download the [standalone PBIX](dashboards/exports/Recruitment.pbix) and open it in [Power BI Desktop](https://learn.microsoft.com/power-bi/fundamentals/desktop-get-the-desktop). The file contains the imported historical data and can be explored offline. The PDF and five screenshots are available for an initial visual review.

### Rebuild in Windows PowerShell

Install [Python 3.12 or later](https://www.python.org/downloads/windows/) and verify `python --version`. Open PowerShell in the repository root. To acquire the four pinned Wyscout files and rebuild the relational database and all analytical outputs:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\run.ps1
```

The first run downloads about 80 MB. Cache contents are checked by size, MD5 and SHA-256. If a download is denied by the provider or execution environment, the [source card](docs/source-acceptance.md) lists the official component DOI pages, filenames and hashes. Download the pinned files from those pages to `data/raw/wyscout/`, then run:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\run.ps1 -Offline
```

The released processed demonstration data lets a reviewer reproduce the Power BI model and inspect the analysis without access to the raw download service. Edit `config/wyscout-spain.toml` to change the benchmark, feature weights, eligibility filters or exposure. The analytical workflow has a single-writer assumption.

### Open the editable PBIP project

The repository includes the validated demonstration CSV tables and manifest. Close Power BI Desktop, configure the local data-folder parameter and open the project:

```powershell
python scripts/generate_powerbi.py --configure-only
```

Open `dashboards/powerbi/Recruitment/Recruitment.pbip` in Desktop and select **Home > Refresh**. The command checks all 12 table hashes and configures the folder on your computer. To generate the report/model definitions from scratch, run `python scripts/generate_powerbi.py` in a fresh copy. See [Power BI setup and refresh guidance](docs/power-bi-automation.md) for standalone PBIX refresh, native exports and live model verification.

### Tests and verification

```powershell
$env:PYTHONPATH = 'src'
python -m unittest discover -s tests -v
```

Optional online validation of Power BI schema definitions:

```powershell
python -m pip install -r requirements-powerbi.txt
python scripts/validate_powerbi.py
```

The release includes a hashed analysis manifest. Repeat execution in relocated directories was verified. The independent technical review reconstructed every default similarity score, feature contribution and candidate rank; the final corrections retain those analytical results. See [release validation](docs/v1-release-validation.md) for the exact checks and remaining environment limitations.

## Documentation and future work

- [Source acceptance, versions and attribution](docs/source-acceptance.md)
- [Playing-time reconstruction](docs/playing-time.md) and [metric definitions](docs/metrics.md)
- [Similarity algorithm and sensitivity methodology](docs/similarity.md)
- [Historical recruitment case study](docs/recruitment-case-study.md)
- [Power BI automation and live-model checks](docs/power-bi-automation.md)
- [Technical review](docs/pre-release-audit.md) and [V1.0 release validation](docs/v1-release-validation.md)
- [Roadmap](docs/roadmap.md) and [future advanced analytics and AI design](docs/advanced-analytics-ai.md)

Proposed subsequent releases explore spatial event analysis, Expected Threat (xT), exploratory machine-learning player profiles and clustering, controlled analytical database access, an evaluated evidence-grounded LLM scouting assistant and an interactive web application. These capabilities are planned research.

## Licence and data attribution

Original project software and project-owned report definitions are licensed under the [MIT License](LICENSE), copyright Francisco Silva (2026). Third-party data and data-bearing outputs retain their applicable source attribution and licence. See [DATA_ATTRIBUTION.md](DATA_ATTRIBUTION.md).

Data collected by Wyscout and released by Luca Pappalardo and Emanuele Massucco (2019), [Soccer match event dataset, Figshare collection v5](https://doi.org/10.6084/m9.figshare.c.4415000.v5), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The project extracts, normalises, aggregates and analyses a historical subset. Cite [Scientific Data 6, 236](https://doi.org/10.1038/s41597-019-0247-7) and [PlayeRank](https://doi.org/10.1145/3343172).

This independent research project has no official affiliation or endorsement from Estoril Praia, Wyscout or any football club.
