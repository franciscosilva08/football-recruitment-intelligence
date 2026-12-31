# V1.2.1 technical validation

31 December 2026. Local review on Windows.

| Area | Result |
|---|---|
| Regression suite | 104 Python tests and all nine legacy scripted conversation turns passed. |
| Frontend | TypeScript and Vite production build passed. |
| Browser | Sixteen Edge tests passed against a separate offline backend. The two optional live provider tests were skipped. |
| Historical analysis | All 38 manifest-listed export hashes matched. The 54 scenarios and 633,362 ordered player-spell comparisons were preserved. |
| Parejo demonstration | 123 cohort spells, 27 eligible and Fabián first at 69.61480682459036. |
| Publication | Local feature branch and technical review archive. Public V1.0, V1.1 and V1.2.0 remain the release references. |

## Browser acceptance

- The desktop Home opened without a ranking or assistant request. Player search, shortlist, manual comparison, same-tab reload, reset, restore and deliberate demo loading worked.
- The assistant handled a reference-dependent request in an empty session, compared two explicit historical players without activating a scenario, and opened the exact comparison evidence. The first proposed reference required confirmation.
- A defensive weighting preview preserved the active scenario until confirmation. Both rejection and application worked. A conversational scenario comparison opened the corresponding analytical results. The browser downloaded an associated scouting PDF.
- At 390 CSS pixels the home and assistant stayed within the viewport. The browser covered the composer, reference-free activity screening, an injected quota response and the Standard Analytics recovery path. The default-disabled OpenAI mode surfaced its configuration status.
- The manual workflow covered custom weights, strategy comparison, CSV export and undo.
- Contextual tests covered manual reference selection, a prepared question without an automatic request, transitions between both assistant views, provider branding, and explicit proposal rejection. The server test independently checked that the provider receives current filters, weights, shortlist and selected peer evidence.
- The priority tests reconciled a 75%/25% custom strategy with the engine, checked zero and invalid input, and verified preview and application separately. Comparison rows were reconciled with engine raw values, signed gaps, normalized weights and distance shares, including a zero-distance case.

The [before-and-after review](ux-redesign.md) links the genuine Edge captures. The tests use the scripted provider and mock provider errors. No paid inference ran during this milestone. Original early model outcomes and failures remain in the [V1.2.0 evaluation](../v1.2/extended-provider-evaluation.md).

## Responsive viewport checks

The [automated browser matrix](../../web/tests/viewport-layout.spec.ts) uses Edge at 100% browser zoom, with dimensions measured inside the browser content area.

| CSS viewport | Home actions and assistant controls | Long conversation |
|---|---|---|
| 1920 × 1080 | Fully visible at startup | History scrolls independently |
| 1536 × 864 | Fully visible at startup | History scrolls independently |
| 1440 × 900 | Fully visible at startup | History scrolls independently |
| 1280 × 720 | Fully visible at startup | History scrolls independently |
| 768 × 1024 | Fully visible at startup | History scrolls independently |
| 390 × 844 | Fully visible at startup | History scrolls independently |

The desktop Home actions share one row. The 1280 × 720 case used a 1.25 device scale factor to emulate 125% display scaling with browser zoom unchanged. The tests also exercise a 1280 × 640 content area and a 390 × 430 phone-sized area where page scrolling keeps the composer accessible. At the six requested sizes, the checks assert the page stays within the viewport while conversation history overflows, and that scrolling the thread leaves the composer in place. A separate test checks reading-position preservation, following new messages, **Jump to latest**, multiline keyboard entry and a visible quota error.

Recruitment, Player Comparison, Strategy Simulation, Scouting Reports and Settings were checked at 1280px and 390px. These pages retain vertical document scrolling so the analytical controls and tables remain readable. The browser checks emulated viewport dimensions and display scaling on Windows. The short phone viewport test emulates reduced space, without launching a physical mobile keyboard.

## Preservation and scope

Scenario state uses a nullable reference and server-owned snapshots. Pending proposals remain bound to the active snapshot. Reset, manual changes, new conversation and provider changes invalidate pending confirmations. The first confirmed or manually selected reference pins the comparison baseline. Restorable history and conversations remain limited to the supported session lifecycle. Provider preferences persist independently where enabled in the local backend environment.

The archive inherits the native PBIP/PBIR/TMDL source, standalone PBIX, native PDF and licensed analytical snapshot from the verified published release. The UX pass used the existing Windows computer and made no new claim about Power BI Desktop or a second physical computer. The prior [Pillow advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) remains documented in the V1.2.0 release record.
