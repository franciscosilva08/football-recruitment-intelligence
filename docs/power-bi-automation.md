# Power BI implementation and validation

Validated on 18 December 2026 using Power BI Desktop `2.154.956.0 (26.05)` on Windows. The native project uses PBIP, PBIR and TMDL. Its five pages were generated programmatically and opened, refreshed and inspected in Desktop. Interaction and changed-data refresh checks used a fresh, byte-equivalent copy to avoid recovery state from earlier editing attempts. The final project at `dashboards/powerbi/Recruitment/Recruitment.pbip` was subsequently opened directly, refreshed and passed the live semantic model verification script.

## Open and refresh

1. The technical review ZIP includes all 12 imported CSV tables, the shortlist, report and analysis manifest. Extract it to a writable Windows folder. To rebuild the inputs independently or change the analysis, run the analytical pipeline from the root (`powershell -NoProfile -ExecutionPolicy Bypass -File .\run.ps1`).
2. With Desktop closed, run `python scripts/generate_powerbi.py --configure-only` from the extracted root. This verifies the imported CSV hashes against the manifest and writes the local `DataFolder` expression. The review ZIP includes a portable placeholder expression, and the command replaces it with the path on the reviewer's computer. To regenerate all source definitions use `python scripts/generate_powerbi.py` in a fresh copy. The machine-specific expression is ignored by Git.
3. Open `dashboards/powerbi/Recruitment/Recruitment.pbip` in Power BI Desktop and use Home > Refresh (Base > Atualizar on the installed Portuguese UI). The model starts without a cached dataset on a clean checkout, so the first refresh is necessary. No manual CSV imports, relationships, DAX authoring or visual construction are required.
4. Change the recruitment criteria in `config/wyscout-spain.toml`, rerun the analysis, verify the run succeeded, then select Refresh again. Preserve the export folder path and field schema. Changing the export folder requires regenerating the local parameter and reopening the project. Close Desktop before regenerating model or report definitions. Use a fresh project copy for full generation if Desktop has saved automatically generated date tables or other metadata changes; the generator's definitions are the source of truth.

The local Desktop's auto-recovery state caused a cyclic-query refresh error during an intermediate edit/reopen attempt. A fresh project copy was opened and refreshed successfully. If an intermediate editing session leaves recovery banners or stale query changes, close that report without saving those changes and open a fresh copy of the generated project. Do not remove unrelated Desktop recovery files.

The supported native file formats use Microsoft-documented schema versions for the report. The installed version does not support the later Desktop Bridge external-reload preview. Normal data refresh was validated in the installed app; no service, paid component or custom visual is used. See [PBIP](https://learn.microsoft.com/power-bi/developer/projects/projects-overview), [PBIR](https://learn.microsoft.com/power-bi/developer/projects/projects-report), [TMDL model folders](https://learn.microsoft.com/power-bi/developer/projects/projects-dataset) and [external editing](https://learn.microsoft.com/power-bi/developer/projects/projects-external-editing).

## Pages and interaction

| Page | Scouting decision | Controls |
| --- | --- | --- |
| Recruitment overview | Identify profiles eligible under the Python configuration and inspect the fixed run ranking | Club, age and minutes slicers; full candidate table and baseline top-ten chart |
| Player profile | Examine a selected historical club spell and its measured profile | Player/club selector, raw metrics, percentile bars, signed percentile differences |
| Player comparison | Understand measured resemblance to the fixed benchmark | Player/club selector, raw candidate/reference values, paired percentiles, squared-distance contributions and weights |
| Talent identification | Explore younger historical profiles beyond the comparison cohort | Default page filters age 16–23 and minutes 900–10,000; adjust in Filters pane, then use age/minutes/position/club slicers. Scatter and profile table show per-90 metrics; similarity is blank when the spell is outside the reference cohort. Scroll the table horizontally for the last column. |
| Methodology & data quality | Check coverage, excluded observations, sensitivity and assumptions | Fixed source counts, rank stability, feature weights, quarantine detail and attribution |

The report's reference cohort and similarity scores are frozen by the Python run. Slicers only change the displayed records. In the profile and comparison pages, no selected player defaults to the highest-ranked eligible spell; selecting a player/club changes the measures and charts. The player selector includes the source ID to distinguish homonyms. The earlier interactive check selected Brais Méndez; V1.0 report images display the default candidate Fabián. All display text authored for the report is English. Power BI's built-in UI labels and decimal separators reflect the installed application locale.

## Semantic model

12 imported business tables are defined in TMDL with typed Power Query partitions. `Profiles` has one record per competition/season/team/player spell. `MatchStats` has one row per valid player appearance and `Comparisons` has one row per reference spell. `Contributions` contains one row per spell/feature, and `RankChanges` contains one row per scenario/spell. `AnalysisRun`, `Sensitivity`, `Quality` and `ExposureIssues` provide run and source evidence. Players, clubs, and matches are dimensions. The `Chart label` is a short unique display label, while joins use stable source IDs and `Spell ID`. A single-run model preserves the competition and season from the current configured export; do not combine runs without compound run/spell keys.

Seven explicit relationships are active many-to-one with single-direction filters (fact to lookup as stored in the model):

| Many side | One side | Key |
| --- | --- | --- |
| Profiles | Players | Player ID |
| Profiles | Clubs | Team ID |
| MatchStats | Profiles | Spell ID |
| MatchStats | Matches | Match ID |
| Comparisons | Profiles | Spell ID |
| Contributions | Comparisons | Spell ID |
| RankChanges | Profiles | Spell ID |

The report-level analysis context is held in the disconnected single-row `AnalysisRun` table; this preserves cohort/reference counts when candidate filters change. Built-in automatic date/time also generated three hidden date relationships in the installed Desktop; the seven business relationships were verified independently. No duplicate filter paths were observed.

DAX measures calculate pooled rates as `90 * SUM(count) / SUM(minutes)` and pooled accuracy as `SUM(completed) / SUM(known outcomes)`. Single-spell similarity, raw values, percentiles and contributions use selected values rather than average scores. Default focus is resolved via the minimum fixed eligible rank. The source event and unattributed-event cards use exact integer text formatting, and the percentile comparison axes span 0–100. The Power Query source uses UTF-8 CSV parsing and en-US type conversions independent of the local display culture.

## Validation evidence (actual Desktop)

| Check | Result |
| --- | --- |
| Native definitions | 75 schema-bearing PBIP/PBIR/PBISM files validated against published Microsoft JSON schemas |
| Project loading | Five pages opened and navigated in Power BI Desktop |
| Data refresh | 12 business tables loaded; row counts exactly matched all 12 source CSV files |
| Relationship inspection | Seven active, single-direction, many-to-one business relations; three hidden auto-date relations |
| Source / quality | 380 matches, 628,659 events, 757 valid team-matches, 3 quarantined, 46,681 unattributed events |
| Exposure and profiles | 747,989 minutes in both season and player-match facts; 572 player/club profiles |
| Recruitment | 123 reference spells, 27 eligible; rank 1 Fabián 69.6148068245904, age 22, 2,662 minutes |
| Feature-level DAX | Five candidate/reference percentiles and weighted contributions queried from live model; raw values and gaps reconcile with the Python output |
| Club slicer | Real Betis selection displayed 2 candidates while reference cohort remained 123; clearing restored 27 |
| Player selector | Brais Méndez selection displayed 59.18 similarity and 952 minutes |
| Talent default filters | 67 historical profiles age 16–23 and 900+ nominal minutes, 127,955 minutes |
| Updated-data refresh | Temporary Python criteria max age 21 / top-k 3 produced 8 candidates, unchanged 123 reference spells. Desktop refreshed same report and returned run 9b6882532c19fe74506e and age 21. Restored original outputs, verified all 14 hashes and refreshed Desktop back to 27 candidates and run 87e91de1e06124df0c14. No definition rebuild used. |
| Automated tests | 27 existing analytical tests passed; visual metadata schema validation passed |
| Visual inspection | Five genuine Desktop page captures inspected; revised card compatibility, readable chart labels, exact control totals, fixed percentile scale and youth exposure filters. Dense talent table supports horizontal scrolling. |

The original report generation exposed duplicate model measure/column names and an invalid DAX variable name, corrected before final validation. Native legacy cards were used because the installed Desktop did not render the initially generated newer multi-card configuration. All five pages now show data and the requested key visuals, using built-in chart, slicer and table types only.

## Reverification and report maintenance

Run `python scripts/validate_powerbi.py` after installing the optional `requirements-powerbi.txt` dependency. It validates each schema-bearing artifact and accesses published Microsoft schemas via HTTPS. For the live model, open and refresh the report, obtain the process ID (`Get-Process PBIDesktop`), and run:

```powershell
powershell -NoProfile -File scripts/check_powerbi_desktop.ps1 -DesktopProcessId <PID>
```

This queries the local Analysis Services engine via the Desktop-bundled ADOMD client, compares table row counts and run totals with generated exports, checks business relationship cardinality/direction, and evaluates the focus, contributions and pooled-rate measures. It is read-only and uses no remote service. Actual screen interactions and readability still require visual review when layout or schema changes.

The cropped V1.0 screenshots in `dashboards/screenshots/` are 1393 × 784 actual Desktop canvas captures with the default historical run. They exclude the Desktop ribbon and account details. The native PDF and high-resolution page renders provide an unobstructed view, including the attribution footer. Data attribution: Wyscout public soccer match event dataset, Pappalardo and Massucco (2019), [Figshare collection v5](https://doi.org/10.6084/m9.figshare.c.4415000.v5), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The project transforms the original data into historical analytical results. See [source acceptance](source-acceptance.md), [metrics](metrics.md) and [similarity](similarity.md).

## Native review exports

The V1.0 package's `dashboards/exports/Recruitment.pdf` was exported from the reopened Power BI Desktop PBIX using File > Export > Export to PDF. Each of the five report pages is present. `pdf-page-1.png` through `pdf-page-5.png` are 2232 × 1286 raster renders of the native PDF; the dashboard preview is a cropped native report image. The report canvas text is English. The installed Desktop's built-in slicer labels and numeric separators reflect the Portuguese locale; key numeric cards use explicit English formatting. The wider Talent Identification table fits all seven columns and compact methodology charts use short readable labels.

The standalone `dashboards/exports/Recruitment.pbix` was saved using File > Save as > Browse this device, selecting Power BI file (`*.pbix`) as the file type. It was reopened in a separate location after the original import directory was moved out of reach. All 12 imported table counts, seven business relationships and historical measures passed the live verification script. Its imported data allows immediate report viewing. For a fresh refresh of the PBIX, first obtain or regenerate the processed CSVs. In Desktop, select Home > Transform data > Edit parameters, set `DataFolder` to the absolute path of the extracted `data/processed/wyscout-spain-2017-18` folder, apply the change and refresh. The saved PBIX uses a generic demonstration folder; the reviewer selects the correct local folder. The PBIP source project uses the automated configuration command above and is the editable source of truth.

Microsoft references: [Power BI projects](https://learn.microsoft.com/power-bi/developer/projects/projects-overview), [PDF export in Desktop](https://learn.microsoft.com/power-bi/collaborate-share/end-user-pdf?tabs=powerbi-desktop).
