# Accepted data source

The historical project uses Wyscout public soccer match event data, Spanish La Liga 2017/18.

## Accepted source card

- Collection: Pappalardo, Luca and Massucco, Emanuele (2019), *Soccer match event dataset*, Figshare collection v5. Original event provider: Wyscout. The collection covers Spain, England, Italy, Germany and France in 2017/18, plus two international tournaments. Only Spain is validated/imported in this increment.
- Study: [Pappalardo et al. (2019), Scientific Data 6, 236](https://doi.org/10.1038/s41597-019-0247-7). Cite also [PlayeRank, DOI 10.1145/3343172](https://doi.org/10.1145/3343172) as requested by the collection authors.
- Competition ID 795, season ID 181144, matches 18 August 2017 through 20 May 2018. Grain: match, match/team, roster membership, substitution, individual event, player and team metadata.
- Retrieval: 18 December 2026; all four files downloaded locally and matched provider sizes and MD5. On 19 December a clean online run downloaded all four again and matched pinned SHA-256 values as well. The ingestion manifest records verification times and exact asset URLs. Initial acquisition happened during source review before the pipeline existed, so cached `retrieved_at_utc` fields remain null rather than inventing times.
- Rights: the individual versioned DataCite DOI metadata `rightsList` identifies CC BY 4.0 for each file below. The corresponding Figshare API version metadata currently returned empty license fields. The DOI registration supplies affirmative license evidence for each version, and the collection explicitly invites research use. [CC BY 4.0 legal code](https://creativecommons.org/licenses/by/4.0/legalcode).
- Reuse: credit the source and authors, cite the papers, link the material and license, and describe alterations (extraction, relational normalization, aggregation and analytical scoring). The license permits sharing and adaptation within its scope, including database rights, subject to attribution. Do not imply endorsement or use trademarks without appropriate permission. No raw files or generated data are committed by default.

| Component | Pinned DOI | Download file ID | Bytes | Provider MD5 |
| --- | --- | ---: | ---: | --- |
| Events | [7770599.v1](https://doi.org/10.6084/m9.figshare.7770599.v1) | 14464685 | 77,323,413 | `7c20e8647e7eda58d7838a0c7b1ec6ab` |
| Matches | [7770422.v1](https://doi.org/10.6084/m9.figshare.7770422.v1) | 14464622 | 645,097 | `51d80beb17480919f69a53a0152c2d71` |
| Players | [7765196.v3](https://doi.org/10.6084/m9.figshare.7765196.v3) | 15073721 | 1,737,347 | `f28ddf6326281efeda6488b2169f5609` |
| Teams | [7765310.v3](https://doi.org/10.6084/m9.figshare.7765310.v3) | 15073697 | 27,404 | `1381ff9449f21105090729cf0e086b5b` |

Reproduce the license evidence via `https://api.datacite.org/dois/` plus each full DOI and inspect `data.attributes.rightsList`. An asset can be downloaded directly from `https://ndownloader.figshare.com/files/` plus its file ID. The four assets total 79,733,261 bytes. The Spain event member uncompresses to 184,164,406 bytes; the loader reads one competition into memory and the resulting indexed SQLite database is approximately 72 MB.

If the direct URL returns HTTP 403 (as it did in the independent reviewer's execution environment), obtain the exact version from its DOI landing page using the provider's download control. Save the assets as `events.zip`, `matches.zip`, `players.json` and `teams.json` in `data/raw/wyscout/`. Run `powershell -NoProfile -ExecutionPolicy Bypass -File .\run.ps1 -Offline`. The pipeline verifies the asset size, provider MD5 and pinned SHA-256 before ingestion. The published demonstration CSVs and standalone report support review independently of the raw-data service.

## Actual coverage and quality

The first successful ingestion checked all directed home/away pairings exactly once, 20 distinct teams, 38 games per team, 380 unique regular played matches, 11 starters per side, two event periods per match and referential integrity. There are 628,659 unique event IDs, 13,673 roster entries, 2,195 substitutions and 619 distinct roster player IDs. The 616 with metadata have nonempty birth dates, which still require parsing and plausibility validation. Three IDs lack player metadata (3689, 298776, 503366). They were only unused bench members and have no events. Their identities remain null apart from the source IDs.

46,681 events have no attributed player, mainly interruptions and duels. Retain them for quality/context counts and exclude them from player-specific aggregation. There are 215 events with only a starting location and 1,881 without a subtype. Do not impute these. All nonzero event player IDs link to the corresponding match/team roster. The SQLite integrity check passed. These checks confirm fixture and archive coverage, not the correctness or completeness of every observed football action.

The provider's player role is a broad nominal group and may reflect a different reference date than the match. Lineup records have no position-specific intervals. Match-team IDs, rather than the metadata's current club, identify team spells. Substitution and dismissal minutes are recorded as integers, including stoppage-time values above 90. The next increment must reconstruct regulation-minute exposure, validate substitutions and dismissals, and document treatment of stoppage time. Age should be calculated as of a declared season date from validated birth dates.

## Next analytical contract (proposed)

The initial proposal below is retained as source-selection context. The accepted implementations, definitions and validation results now live in [metrics.md](metrics.md) and [similarity.md](similarity.md).

Use the historical nominal MID group; do not infer tactical roles from the broad label. A candidate benchmark is Dani Parejo (source player ID 3286, Valencia), whose identity and club were verified in the database. His exposure and feature validity must be established before the similarity run.

| Feature | Proposed definition | Limitation |
| --- | --- | --- |
| Passes per 90 | Count Wyscout Pass events per reconstructed 90 minutes | Opportunity and possession effects |
| Pass completion | Accurate-tagged passes / passes with known outcomes | Does not measure difficulty or tactical value |
| Progressive completed passes per 90 | Document an explicit coordinate-based distance-to-goal reduction rule using completed passes with endpoints | Experimental threshold; verify orientation and pitch units |
| Shots per 90 | Count provider Shot events, with set-piece/penalty treatment explicitly defined | Not shot quality |
| Interceptions per 90 | Count source interception tags once per event after verifying the official mapping | Event tagging and opportunity bias |

Before implementation verify tag mappings against the research documentation and separately accept any additional downloaded mapping file. Choose weights after feature distributions and correlations are reviewed. More advanced xT requires a documented training and validation method; it is deferred. This source has no continuous tracking or official OBV.

## Attribution for future outputs

Data: Wyscout public soccer match event dataset, Pappalardo and Massucco (2019), Figshare collection v5, CC BY 4.0. Analysis and transformations by the project author. Historical Spanish La Liga 2017/18. Cite both papers above and include the collection and license links in reports and the repository.
