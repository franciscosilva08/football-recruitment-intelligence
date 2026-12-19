# Football Recruitment Intelligence V1.0.0

The first official release delivers the historical Football Recruitment Analytics workflow with a reproducible Python and SQLite pipeline, explainable player similarity and five native Power BI report pages.

## Release highlights

- 628,659 events across 380 La Liga 2017/18 matches; 572 player/club profiles, 123 reference spells and 27 eligible candidates.
- 33 automated tests and verified analytical export hashes. The independent review confirmed historical similarity values, contributions and eligible ranks.
- Explicit zero-weight and sensitivity-cohort behaviour, with regression tests and preserved default analytical results.
- Native editable PBIP/PBIR/TMDL project, standalone PBIX, native five-page PDF, high-resolution report images and licensed processed demonstration tables.
- MIT licence for the original software and CC BY 4.0 data attribution retained for the Wyscout research dataset.

## Getting started

Download the complete ZIP for a portable review. Open `Recruitment.pbix` in Power BI Desktop to explore the imported data, or generate the local PBIP parameter with `python scripts/generate_powerbi.py --configure-only` before refreshing. Run `run.ps1` to rebuild from the pinned source assets; `run.ps1 -Offline` uses verified cached files. The source card documents manual pinned-file acquisition if the download service returns HTTP 403.

See the [technical validation](https://github.com/franciscosilva08/football-recruitment-intelligence/blob/v1.0.0/docs/v1-release-validation.md), [historical case study](https://github.com/franciscosilva08/football-recruitment-intelligence/blob/v1.0.0/docs/recruitment-case-study.md), and [roadmap](https://github.com/franciscosilva08/football-recruitment-intelligence/blob/v1.0.0/docs/roadmap.md).

This is independent historical research for scouting review and technical demonstration. Future spatial analysis, xT, machine learning and AI work is planned in later phases.
