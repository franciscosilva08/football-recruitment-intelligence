# V1.3 technical reference

## Installation and verification

From the project directory on Windows, run `.\run_v13.ps1 -Test` with Python 3.12 and Node.js 22 available. Use `-Offline` after dependencies and the frontend have been built. `-SetupOnly` verifies the data and exits without starting the service. In an extracted review, the included derived files allow Standard Analytics to run independently of the raw archives. To rebuild raw partitions, acquire the verified four-file cache as described in [source acceptance](source-acceptance.md). Run `.\run_v13.ps1 -Import -Offline -SetupOnly`. To refresh an individual competition, add `-Competition england` or another configured scope. An existing complete partition is reused when its scope, source pins, pipeline version and checksum match.

The release archive includes the portable application catalog and the verified historical exports. Generate the full set of fact partitions before updating individual competitions in an extracted copy. [V1.3.0 release](https://github.com/franciscosilva08/football-recruitment-intelligence/releases/tag/v1.3.0).

## Application data flow

```mermaid
flowchart LR
    S[Pinned Wyscout files] --> V[Source verification and SQLite scope partitions]
    V --> E[Exposure validation and player-club aggregation]
    E --> C[Portable catalog and coverage manifest]
    C --> R[Deterministic recruitment engine]
    R --> A[FastAPI]
    A --> W[React workspace and report exports]
    W --> T[Assistant request and validated tool arguments]
    T --> R
    R --> B[Evidence and pending scenario preview]
    B --> W
```

The assistant provider proposes typed calls. The engine executes validated operations and renders answers from the evidence they return. Applying a preview is a separate user action. The verified benchmark and historical exports remain independently executable through Standard Analytics. [Recruitment examples](recruitment-examples.md) · [Evidence and scope limitations](live-gate-3-review.md).

## Warehouse and identity

The ingestion adapter discovers configured competition-seasons, verifies source pins and builds one SQLite partition per scope. The relational fact partitions contain fixtures, teams per fixture, rosters, substitutions, events, reconstructed playing time, exposure issues, match aggregates and player-club-season aggregates. Constraints reject duplicate fixtures and invalid foreign keys. Indexes on event player and match-team support exposure checks and aggregation. The catalog combines normalized scope identity with indexes on scope, position and minutes and on provider-native player ID. It stores observed first and last valid appearances per club spell. Multiple spells indicate multiple clubs observed in the season, without establishing transfer dates or contracts. Provider-native IDs are preserved. The optional identity-link tables can record independently reviewed cross-provider links when future providers are accepted. No links have been populated.

```mermaid
erDiagram
    PROVIDER ||--o{ COMPETITION : identifies
    PROVIDER ||--o{ SEASON : identifies
    COMPETITION ||--o{ COMPETITION_SEASON : combines
    SEASON ||--o{ COMPETITION_SEASON : combines
    COMPETITION_SEASON ||--|| COVERAGE : records
    COMPETITION_SEASON ||--o{ PLAYER_CLUB_SPELL : includes
    PLAYER_IDENTITY ||--o{ PLAYER_CLUB_SPELL : represents
    TEAM_IDENTITY ||--o{ PLAYER_CLUB_SPELL : hosts
    MATCH ||--|{ MATCH_TEAM : includes
    MATCH_TEAM ||--o{ ROSTER : lists
    MATCH_TEAM ||--o{ EVENT : attributes
    ROSTER ||--o| PLAYING_TIME : reconstructs
```

Competition-season scopes use configured unique keys backed by the provider's competition and season IDs. Existing keys such as `spain` continue to identify the original 2017/18 scope. Use a distinct key for each additional season. The V1.3 catalog is additive and has its own manifest. It never writes to the original analytical export directories.

## Cross-league scoring

The default computes average-rank percentiles separately by competition-season, nominal position and minimum verified minutes. Candidates and the reference must have complete values for the position's feature set. Cross-league requests require at least 20 complete profiles in each included position cohort. Eligibility such as age, playing time, similarity and club filters is applied after scaling. A candidate's rank is relative to the eligible cohort.

An alternative pooled mode combines the reference and candidate competition-seasons before computing percentiles. Within-competition scoring emphasizes relative standing locally. Pooling can put more weight on competition and team environments and larger cohorts. In the five-league Parejo example both modes initially return 579 cohort profiles and 141 eligible candidates. Within-competition scoring leads with W. Cyprien at 83.89 and pooled scoring leads with T. Ndombèlé at 83.68, using the source spelling. These are descriptive percentile distances, affected by exposure, playing style, position labels and recorded event definitions. They do not measure league strength or establish tactical fit. No missing metric is imputed.

## Browser and API

- Search by player or club, then narrow by position and the actual competition-season options. The result card identifies the club, competition, season, position and reconstructed exposure.
- In Recruitment, select one or more candidate competition-seasons and the normalisation mode, then apply criteria. An empty scope selection follows the reference. Candidate clubs can be restricted independently. Click Compare on a result or choose a peer manually. Picking a peer from a new competition adds that competition to the active criteria.
- Eligibility by competition divides eligible profiles by that competition's complete-case cohort. The bar and accompanying label use that same denominator. Select a league in the chart to drill into its shortlist.
- When a scope change would leave a club outside the selected leagues, the application asks you to remove or replace the conflicting restriction. Confirm the revised filter, or cancel to keep the current scenario. Undo and restore retain the recorded club restrictions and scope.
- Settings lists coverage, quarantine totals, supported metrics and provenance. The scouting PDF and CSV record competition context, normalisation and limitations.
- `GET /api/players` accepts `scope` and `season_id`, with validation of supported scope and season pairings. `GET /api/catalog` supplies coverage and candidate clubs. Scenario PATCH accepts `candidate_scopes` and `normalisation`. The same typed fields are available to the assistant. Assistant scope, preset and eligibility changes use a staged proposal, with apply or reject controlled by the user. Cross-league assistant validation includes offline regression and approved live replays. [Latest results and limitations](live-gate-3-review.md).

- The candidate scope API returns `409 club_scope_conflict` for conflicting club filters. The response identifies the compatible club IDs. A client can retry with the user's explicit replacement filters and the original scenario base ID for stale-update protection. [Assistant scope interpretation and evaluation](independent-review-corrections.md).

The assistant resolves independently validated name, club, competition-season and optional position fields to a stable spell ID. Explicit recruitment constraints are bound between schema validation and tool execution. Read-only rankings can evaluate a specified candidate scope from the active reference. Scenario changes still produce a pending proposal. The answer validator accepts only evidence from executed tools, with one bounded corrective turn when evidence is unavailable and no change is staged. [Reliability architecture and regressions](assistant-reliability.md).

## Presentation platform

V1.3 uses the React and TypeScript workspace for interactive analysis and reporting. That keeps consent controls, methodology and eligibility logic in one presentation workflow. The previously validated [V1.1 Power BI release](https://github.com/franciscosilva08/football-recruitment-intelligence/releases/tag/v1.1.0) and its [documentation](../v1.1-dynamic-recruitment.md) remain available for reproducing the earlier La Liga BI milestone.
