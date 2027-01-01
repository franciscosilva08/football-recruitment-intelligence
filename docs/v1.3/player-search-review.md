# V1.3.1 player search and analytical eligibility

Home, Recruitment, Player Comparison and AI Assistant reuse the same native search dialog. Search by name or club, then narrow by position and competition-season. The input receives focus when the dialog opens. Arrow keys move between the input and result actions, Enter selects a focused action, and Escape closes the dialog. Results scroll independently. The empty Recruitment page centres the reference selection. The mobile dialog keeps its filters and list within the viewport.

## Selection workflow

- The default view lists profiles that can be selected in the current analytical context. **Include unavailable profiles** exposes the backend reason for each unavailable result. The count describes player profiles rather than fixtures.
- P. Diop’s Eibar profile has 852 verified minutes. With the default 900-minute analytical cohort, search offers **Review 600-minute cohort** only because the engine can validate the resulting scenario. **Apply and select player** changes the cohort and selects the reference together. The candidate minimum minutes retains its current value.
- A same-position comparison player can be analysed even when the shortlist’s age, club or other filters exclude that player. The existing ranking and comparison views still show candidate eligibility separately. Adding the peer’s competition to an active candidate scope requires a review and an explicit apply action.
- An unsuccessful selection leaves the dialog, query and filters open. **Refresh results** reloads eligibility and the scenario version. A stale selection cannot overwrite a more recent scenario.
- After rebuilding the frontend, restart an already running local server so it serves the matching backend API. If search receives an older response, the dialog remains open and shows restart instructions.

## Backend contract

`GET /api/players?selection=reference` and `selection=peer` use the active session snapshot. The response includes the snapshot ID, matched and eligible profile counts, and each returned profile’s eligibility status. An eligible profile has a proposed patch. Unavailable profiles report `insufficient_minutes`, `incomplete_metrics`, `unsupported_position`, `incompatible_cohort` or `insufficient_sample`. The existing lookup without the `selection` parameter remains available. Search and scenario application use the same validated engine patch, complete-case population and sample-size safeguards. The application validates the patch again on submission.

The single-scope minimum remains two complete profiles. Multi-scope scoring still requires 20 complete profiles per competition-season and position. The API tests use synthetic incomplete metrics and a small Bundesliga cohort to exercise these states. Those fixtures do not modify the catalog. Browser tests also exercise the display of those reasons using fixture responses.

## Offline validation

- 241 Python tests, 23 Edge browser tests and 27 scripted assistant turns passed. The frontend build passed. The browser suite includes the six established viewport sizes between 390 × 844 and 1920 × 1080 and a regression for the older backend response. The optional live OpenAI and Ollama browser tests were skipped.
- Verified all 38 historical export hashes, both catalog exports and the exact Dani Parejo benchmark. The original configuration returned 123 cohort profiles and 27 eligible candidates, with Fabián ranked first at 69.61480682459036.

[Desktop threshold review](../../dashboards/screenshots/v1.3.1/player-search-desktop.png) · [Mobile player search](../../dashboards/screenshots/v1.3.1/player-search-mobile.png).

V1.3.1 remains a local review. The published V1.3.0 archive and the historical Power BI projects remain separate. [Published V1.3.0](https://github.com/franciscosilva08/football-recruitment-intelligence/releases/tag/v1.3.0) · [V1.4 source-integration plan](v1.4-provider-migration.md).
