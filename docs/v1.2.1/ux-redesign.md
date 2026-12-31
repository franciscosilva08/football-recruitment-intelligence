# V1.2.1 user experience review

## Audit

The V1.2.0 landing page displayed a complete Parejo analysis before the scout chose a question. The assistant occupied the narrow third column beside filters and rankings. Conversation evidence was largely paragraph text or expandable diagnostic data. A first-time user had to work out which filters were preselected, how to start a different recruitment task, and where to find a proposed change.

The redesign prioritizes three paths: choose a reference manually, start with a scouting question, or deliberately load the historical demonstration. The analytical pages remain separate workspaces.

## Workspace behavior

- A new session starts with a nullable scenario snapshot. Rankings, a comparison and a reference appear only after choosing or applying a scenario. The first applied scenario becomes the session comparison baseline.
- The server distinguishes manual selection, proposal, explicit decision, reset and restoration. Reset clears the active analysis and conversation while retaining the bounded restore list. Reloading the same browser tab reconnects to the existing server session when it is still available.
- The assistant can perform reference-free activity screening or a read-only comparison of two named players. A reference-dependent operation requests a player when one is missing. Starting a recruitment scenario through chat creates a preview that requires a separate decision.
- Responses use cards for validated rankings, player pairs, weight or ranking changes, and report exports. The full answer and tool trace remain expandable. Opening a comparison from chat displays the exact analytical evidence. Manual comparisons remain available separately.
- The dedicated page keeps the composer visible below the scrolling conversation. Enter sends, Shift+Enter inserts a line break, and keyboard focus remains visible. New conversation clears chat and pending proposals while keeping the active analysis.

The workflow uses historical La Liga 2017/18 data. Candidate rankings use the existing weighted percentile similarity engine. Provider availability changes the conversational experience while the deterministic workflow remains available.

## Browser captures

- [V1.2.0 before](../../dashboards/screenshots/v1.2.1/01-v120-recruitment-desktop.png) and [V1.2.1 recruitment](../../dashboards/screenshots/v1.2.1/05-recruitment-desktop.png)
- [Desktop home](../../dashboards/screenshots/v1.2.1/02-home-desktop.png) and [mobile home](../../dashboards/screenshots/v1.2.1/03-home-mobile.png)
- [Assistant proposal](../../dashboards/screenshots/v1.2.1/04-assistant-proposal-desktop.png), [player comparison evidence](../../dashboards/screenshots/v1.2.1/07-assistant-evidence-desktop.png) and [mobile assistant](../../dashboards/screenshots/v1.2.1/06-assistant-mobile.png)

The V1.2.1 assistant screenshots show the scripted offline provider. The [historical live OpenAI recording](../v1.2/openai-interview-demo.md) uses the V1.2.0 interface.

## Viewport refinement

The compact Home header retains the football-pitch treatment. The three workflows sit in one row on desktop, with the assistant action visually emphasized. On phones the cards stack in reading order. Attribution remains in the footer.

The final Home integrates search, assistant and demonstration controls directly into the pitch banner. [Final scouting workflow and comparison guide](scouting-experience.md)

The assistant allocates the available viewport to the application navigation and the workspace. Inside the workspace, the provider header, scenario context and composer use their natural height. The conversation takes the remaining height and scrolls independently. Starter questions appear inside the empty conversation. New messages follow the reader when they are already near the latest exchange. Reading earlier messages keeps the current position, and **Jump to latest** returns to the newest content. At very short viewport heights, such as when a mobile keyboard reduces the available space, the page can scroll as needed for access.

| Browser viewport | Home | Assistant start | Assistant with evidence |
|---|---|---|---|
| 1920 × 1080 | [Home](../../dashboards/screenshots/v1.2.1/home-1920x1080.png) | [Assistant](../../dashboards/screenshots/v1.2.1/assistant-1920x1080.png) | [Evidence](../../dashboards/screenshots/v1.2.1/assistant-evidence-1920x1080.png) |
| 1280 × 720 | [Home](../../dashboards/screenshots/v1.2.1/home-1280x720.png) | [Assistant](../../dashboards/screenshots/v1.2.1/assistant-1280x720.png) | [Evidence](../../dashboards/screenshots/v1.2.1/assistant-evidence-1280x720.png) |
| 390 × 844 | [Home](../../dashboards/screenshots/v1.2.1/home-390x844.png) | [Assistant](../../dashboards/screenshots/v1.2.1/assistant-390x844.png) | [Evidence](../../dashboards/screenshots/v1.2.1/assistant-evidence-390x844.png) |
