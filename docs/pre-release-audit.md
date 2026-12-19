# Pre-release technical audit

**19 December 2026 | Local technical review | Historical La Liga 2017/18 MVP**

This document records the pre-release checkpoint. The subsequent owner-approved V1.0 corrections, MIT licensing and release evidence are recorded in [V1.0 release validation](v1-release-validation.md).

## Verdict and scope

The software, analytical workflow and native Power BI report support independent technical review and an entry-level football recruitment analytics portfolio. The final review examined the source, configuration, SQL design, tests, generated outputs, native report definitions, visual exports, public-facing documentation and private repository history. The accepted research dataset and its derived analytical tables accompany the review package. Original-code licensing and external publication remain owner decisions. Advanced spatial analytics, machine learning and AI remain prospective research.

## Findings and corrective actions

| Area | Finding and action | Assessment |
| --- | --- | --- |
| Analytical correctness | Independently recomputed average-rank percentiles using pairwise counts, all 615 feature contributions, 123 similarity scores and all 27 eligible ranks. Maximum score error was `1.42e-14`. The top ten matched the exported shortlist. | Passed for implemented model |
| Statistical reasoning | Weighted percentile distance is bounded and interpretable; ties, fixed cohort, eligibility and sensitivity are documented. Weights express a hypothesis. No predictive target or calibrated confidence is available; omission of progression changes 7 of the top ten. | Suitable for exploratory screening |
| Football interpretation | Nominal position data describes broad groups, three team-match exposures are excluded, stoppage events contribute to regulation-minute rates, and tag-based progression/duel measures are limited. Case study explains the Fabián/Asensio results and footage-review questions. | Appropriate with stated limitations |
| Provenance and rights | Rechecked DataCite rights metadata for all four pinned DOI versions on 19 December; each records CC BY 4.0. Downloaded all four assets from their pinned URLs in a fresh run. Added SHA-256 verification alongside provider size/MD5 checks. | Passed within accepted source scope |
| SQL design | Stable IDs, match/team/roster foreign keys, composite player/club grains, raw events, derived exposure facts and views, and parameterised insert statements support reproducible joins. Read-only integrity and foreign-key checks passed. Match and season sums both equal 747,989 minutes. | Appropriate for one competition snapshot |
| Architecture | Acquisition, warehouse, exposure, metrics, comparison, exports and BI generation have separate modules. Python standard library and SQLite suffice. Data processing and semantic model contracts are explicit. Multi-run storage, streaming ingestion and possession models remain future work. | Maintainable MVP |
| Pipeline reliability | Database replacement occurs after integrity checks. CSV exports are staged and the manifest is written last. Added preflight validation of all 12 Power BI imports against the recorded hashes; incomplete or altered tables fail configuration. The workflow supports a single writer. An interruption during individual export replacement requires a rerun before refreshing. | Corrected release-critical mismatch risk |
| Test coverage | Expanded automated coverage to 30 passing tests, covering pinned SHA-256, tampered/missing import manifests and the existing synthetic fixture, metric, exposure, age, eligibility and sensitivity cases. The full real-data run checks relational integrity and exposure. Formal code-coverage percentage and cross-version CI remain unmeasured. | Meaningful unit and integration evidence |
| Reproducibility | Clean Windows/Python 3.12.10 source checkout downloaded the four files online, rebuilt the warehouse, ran 30 tests and generated the native project. All 14 current output hashes were checked. Thirteen matched the previously validated run; `players.csv` changed to omit unnecessary birth-date and nationality columns. The run ID, candidate scores and rankings are unchanged. | Passed on this Windows environment |
| Power BI functionality | All 75 schema-bearing definitions validated against Microsoft schemas. The updated project opened in a separate directory and refreshed all 12 business tables. Seven active single-direction many-to-one business relations and two hidden Desktop date relations were observed. Reconciled all row counts, source totals, focus measures, percentiles and pooled rates. Explicitly return zero for empty candidate/profile counts. | Passed native model checks |
| Power BI visual quality | Five genuine Desktop screenshots are embedded in README. Native PDF export was produced and inspected page by page. Consistent typography, colour, readable key cards and comparison scales support review. The Talent table's last column requires horizontal scrolling; some methodology chart labels truncate, with the full labels visible in the accompanying table. PDF shows the current view of scrollable tables. | Suitable, with documented layout limits |
| Portability | `--configure-only` checks imported data and writes one local Power Query parameter. The source project in the ZIP contains a neutral placeholder, all 12 required CSVs, native definitions, theme and scripts. The PBIX was saved using Desktop and a generic demonstration folder. Refresh instructions cover relocation. A recurring Desktop recovery-state cyclic query error was resolved using a fresh project copy. | Portable with one local setup command |
| Dependencies | Core execution and tests require Python 3.12+ standard library only. Optional published-schema validation uses a pinned jsonschema dependency set; `pip check` passed in the reviewed environment. The private legacy script's dependencies are outside the review release. | Minimal and explicit |
| Documentation | README includes installation, online/offline execution, tests, architecture, methodology, caveats, all five actual screenshots, PDF link and data attribution. Source and field definitions, exposure, case study, native refresh and roadmap documentation describe the verified workflow. | Reviewed and updated |
| Repository and security | Reviewed all seven prior Git commits and 157 unique tracked blobs before the final fixes, including targeted private-key, token, password, email and home-path patterns. No matching text signatures or tracked raw/archive/database files were found. No remote was configured. The private repository contains an early dataset experiment whose redistribution rights remain unresolved, so the review release uses an allowlist and omits the private history and experiment. | Sanitised candidate only |
| Personal information | Omitted private author identity, Git author/email metadata, original audit, application materials, exact player birth dates and nationality from the review package. Source athlete identities, historical ages, clubs and performance statistics remain because they are required to understand this sports research. No account ribbon is included in screenshots. PDF author metadata was empty; PBIX package members were inspected for known private strings. Automated pattern scanning cannot prove absence of all secrets in arbitrary compressed binaries. | Reviewed; retain final owner review |
| Professional presentation | A technically grounded entry-level portfolio demonstration with data engineering, SQL, analytics and BI evidence. The owner should be prepared to explain empirical feature choices, source limitations, statistical distance and the live report. Describe AI as future development and acknowledge AI-assisted implementation where relevant. | Ready for owner review |

## Verification record

| Evidence | Observed value |
| --- | --- |
| Historical run | `87e91de1e06124df0c14` |
| Source | 380 matches, 20 teams, 628,659 distinct events, 46,681 unattributed events |
| Exposure | 757 valid team-matches, 3 quarantined, 747,989 nominal minutes |
| Facts | 10,515 valid player-match rows, 572 player/club profiles |
| Comparison | 123 cohort spells, 27 eligible; rank 1 Fabián, 69.6148068245904 |
| Sensitivity | Equal weights 9/10, omission of progression 3/10, 600/1,200-minute thresholds 9/10 each |
| Automated tests | 30 passed |
| Power BI schemas | 75 validated |
| Native report | Five pages, 12 imported tables, seven business relationships |
| Native PDF | Five pages, all titles and report content present, no author metadata or refresh tooltip; 417,767 bytes |
| Standalone PBIX | Saved natively, 606,660 bytes. Reopened from a separate location with the original import directory moved out of reach; all 12 table counts, seven business relationships and historical model measures passed. The visible-candidate and profile counts return zero under an empty filter. Real Betis returns two candidates and the fixed reference cohort remains 123. The live `DataFolder` expression contains a generic demonstration location without the owner's home path. |
| Images | Five genuine 1282 × 720 Desktop screenshots plus five 2232 × 1286 native PDF page renders |

The initial Desktop verification also exercised club and player slicers and changed analytical parameters followed by Refresh. The current review reproduced its default statistical values after the data-minimisation and DAX changes. Independent verification on a second physical Windows computer remains outstanding. The documented workflow and relocated copy exercise provide evidence on the installed environment.

## Licence recommendation

Recommend MIT for the original software and project-owned report definitions, subject to owner approval and confirmation of rights in the original work. It is a conventional permissive licence that enables reuse and modification while retaining the copyright and permission notice, with a warranty disclaimer. Apache-2.0 is a reasonable alternative if an explicit patent grant and more extensive notice provisions are desirable. No original-code licence has been selected or applied in this review. [OSI MIT licence](https://opensource.org/license/mit), [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0).

The third-party Wyscout dataset remains under CC BY 4.0; the included transformed analytical tables, historical report and data-bearing visuals retain source attribution and identify the transformation. Attribution appears in the README, source card, historical case study and native report. The recommended software licence would cover the author's original code, rather than relicensing third-party observations. Optional dependencies retain their respective licences. [CC BY 4.0 deed](https://creativecommons.org/licenses/by/4.0/), [CC BY 4.0 legal code](https://creativecommons.org/licenses/by/4.0/legalcode).

Data collected by Wyscout, released by Luca Pappalardo and Emanuele Massucco (2019), [Soccer match event dataset, Figshare v5](https://doi.org/10.6084/m9.figshare.c.4415000.v5). The original observations were extracted, normalised, aggregated and scored. Cite [Scientific Data 6, 236](https://doi.org/10.1038/s41597-019-0247-7) and [PlayeRank](https://doi.org/10.1145/3343172). See [source acceptance](source-acceptance.md) for all component versions and source terms.

## Portfolio presentation

Suggested CV entry for owner review:

- Built a reproducible Python and SQLite football data pipeline processing 628,659 historical events across 380 matches, with source checks, playing-time reconstruction and relational validation.
- Implemented configurable player-profile similarity and sensitivity analysis across 572 player/club season profiles, with independently reconciled rankings and 30 automated tests.
- Generated and validated a five-page interactive Power BI report with native PBIP/PBIR/TMDL source, typed Power Query imports, DAX measures and reproducible refresh.

A short LinkedIn or portfolio description can present the independent historical recruitment case, its question, verified technical work and key limitations, with the actual PDF and case study. The project demonstrates a credible engineering workflow and football reasoning; employment, adoption, recruitment outcome and predictive claims require separate evidence. Use the [case study](recruitment-case-study.md) and [roadmap](roadmap.md) to discuss the verified MVP and the proposed spatial, xT, clustering, controlled data access, LLM and web application work.

## Release decision

The review package includes source code, configuration, tests, dependency definitions, execution and validation scripts, the native Power BI source and visual exports, the licensed processed analytical tables, the audit and historical case study. Large raw sources, SQLite databases, private history, caches and virtual environments are excluded. The standalone PBIX has cached imported data; the configuration instructions explain refreshing on another computer. The private source repository remains unpublished. External publication and final code licensing await owner approval.
