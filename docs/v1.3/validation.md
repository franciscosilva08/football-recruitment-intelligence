# V1.3 technical review validation

## Analytical reproduction

The rebuilt catalog covers 1,826 fixtures, 3,071,395 events and 2,691 player-club profiles in five 2017/18 competition-seasons. The validity window is reconstructed nominal exposure. There are 49 quarantined team-matches, with the original component source and explicit reasons available for audit. The original 14 baseline and 24 dynamic export checks passed. The Parejo reference still has 123 cohort profiles and 27 eligible under the original criteria. Fabián remains first at 69.61480682459036.

The offline five-league rebuild took 66.46 seconds in the workspace, including validation and catalog generation. The five individual imports took 11.30 to 13.96 seconds, and indexing and CSV generation took 0.25 seconds. A separate destination rebuilt all five partitions in 64.63 seconds. The catalog manifest, SQLite index, player profile CSV and five partition hashes matched byte for byte under the same Windows and Python environment. The earlier cached rerun completed in 1.11 seconds. The checksum comparison covers the two independent output directories on this computer.

## Application checks

| Check | Result |
|---|---|
| Python regression suite | 238 passed, including 90 independent ranking and metric contribution reconciliations, 19 focused reliability checks, reviewer scope examples and club-conflict API checks |
| Scripted assistant evaluation | 9/9 historical turns and 18/18 multi-league turns passed |
| Offline Edge | 18 passed and two optional live provider tests skipped |
| Responsive sizes | 1920 × 1080, 1536 × 864, 1440 × 900, 1280 × 720, 768 × 1024 and 390 × 844 |
| Full interaction | Five-league shortlist, eligibility proportions, club-filter confirmation and cancellation, drill-down, undo, pooled comparison, comparison evidence and a confirmed Premier League proposal |
| Dependency and production build | Fresh Windows dependency installation, production frontend compilation and pip check passed |

The scripted records include tool arguments and confirmation checks. [Historical replay](reliability-scripted-historical.json) · [Multi-league replay](reliability-scripted-multileague.json).

The initial OpenAI holdout scored 7 of 12. The subsequent original-corpus repeat scored 10 of 12 and the independent corpus scored 7 of 12 with the frozen exact-argument checks. Each measured run preserved scenario integrity in all 12 turns. The two follow-up runs cost an estimated USD 0.10212825 under their shared USD 0.30 cap. Both results fell below the 11-turn gate. The reliability refinement was then validated offline. Its snapshot adjudication remains separate from the historical scores. [Earlier live validation and failure analysis](live-gate-2-review.md) · [Initial held-out evaluation](openai-heldout-review.md) · [Reliability refinement](assistant-reliability.md).

The subsequent approved live reliability run passed both frozen 12-turn replays at 11/12 strict each. The six-turn generalisation sample scored 4/6. Scenario integrity held in every turn. The Parejo benchmark, 38 historical export hashes and two portable catalog export hashes passed verification at the approval checkpoint. [Latest live records, usage and diagnostic details](live-gate-3-review.md).

## Review archive

`scripts/package_v13_review.py` builds and verifies the local approval candidate and writes a SHA-256 sidecar. The archive packages all three frozen corpora, historical and latest live audits, scripted result records, tests, production frontend and the portable five-league catalog. First setup in a separate directory on the same Windows computer uses `run_v13.ps1 -SetupOnly -Test`. Subsequent verification adds `-Offline`. The archive excludes the working environment, credentials, spending ledger and raw event partitions.

For V1.3.0, packaging with `--public` adds the publication notes and recruitment examples and keeps the local CV and LinkedIn drafts in the private workspace. The public release checksums cover the complete ZIP and both published preview images. [Release assets and notes](github-release-notes.md).

## Performance and scalability

The indexed event partitions total about 359 MB, compared with about 73 MB for Spain. The portable catalog and player profile CSV total approximately 2.1 MB. The application loads verified profiles, caches complete-case percentile cohorts, then scores against the selected reference on demand. This keeps the packaged application data small and avoids a cross-product of player pairs. The full catalog and fact partitions support independent inspection and reproduction.

The following values are warmed medians in milliseconds from 25 local samples. API search includes FastAPI and test-client overhead.

| Operation | La Liga | Five leagues |
|---|---:|---:|
| Player search | 0.270 | 1.631 |
| Recruitment ranking | 0.265 | 1.466 |
| Metric comparison | 0.461 | 1.550 |
| API search | 2.730 | 4.743 |

The observed Edge update from applying the five-league filters to seeing the new eligibility count was 66 ms for one browser run. These figures describe local observations and include variation from cache, machine load and display. [Benchmark samples and archive sizes](performance.json).

## Actual browser evidence

- [Five-league recruitment shortlist](../../dashboards/screenshots/v1.3/multi-league-recruitment.png)
- [Interactive eligibility chart](../../dashboards/screenshots/v1.3/eligibility-by-competition.png)
- [Home on laptop](../../dashboards/screenshots/v1.3/home-1280x720.png) and [Home on mobile](../../dashboards/screenshots/v1.3/home-390x844.png)
- [Assistant evidence on desktop](../../dashboards/screenshots/v1.3/assistant-evidence-1920x1080.png) and [Assistant on mobile](../../dashboards/screenshots/v1.3/assistant-390x844.png)

## Remaining limitations

The source covers a single historical season and one verified provider. The catalog can represent additional scopes and independently reviewed identity links. New provider feeds and cross-provider comparisons require their own source and equivalence gates. Reported similarity is a position-aware event profile comparison. Historical activity, eligibility and reconstructed minutes cannot establish current player quality, transfer feasibility or suitability for a prospective club. Scope settings persist in active and restored workspace snapshots. A server restart starts a new workspace session. Reproducibility was exercised in different directories on the same Windows computer.
