# Live OpenAI scouting demonstration

This five-minute walkthrough was completed in Microsoft Edge on a Windows computer with the live OpenAI Responses adapter and `gpt-5.4-mini-2026-03-17`. The workspace used the verified Wyscout La Liga 2017/18 snapshot. The first Playwright walkthrough passed in 22.8 seconds. The 17.4-second capture replay brought the latest assistant answer into view and produced five 2,400-pixel-wide screenshots from the actual application.

Start with “This is an analyst-supervised recruitment workspace. The assistant interprets requests and selects evidence. Python calculates the historical similarities and changes, and I decide whether to apply a proposed scenario.”

| Step | What to do and explain |
|---|---|
| 1. Select the benchmark | In Settings, select OpenAI API and save the backend-configured snapshot. In Recruitment, select **Search players**, find Dani Parejo and choose his Valencia spell. |
| 2. Explore similar players | Ask “Show the active Parejo shortlist in read-only mode.” Show the 123-spell midfield cohort, 27 eligible candidates and Fabián at 69.61. Expand the ranking tool trace. [Live shortlist](../../dashboards/screenshots/v1.2/11-openai-shortlist.png) |
| 3. Explain a ranking | Ask “Why is Fabián (spell ID 795-181144-684-346195) ranked above Pablo Fornals (spell ID 795-181144-682-399676) for Dani Parejo? Explain the difference in the active ranking.” Use the displayed 6.57-point difference and the feature gaps to explain rank 1 versus rank 3. The spell IDs disambiguate the historical profiles. [Live rank explanation](../../dashboards/screenshots/v1.2/12-openai-rank-explanation.png) |
| 4–5. Change priorities and preview | Ask “Preview a doubled defensive contribution weighting.” Review the pending criteria, weights and ranking changes. Interception tags and ground-duel win percentage each rise from 15.0% to 23.1% after normalization. The original stays active throughout the preview. [Live pending proposal](../../dashboards/screenshots/v1.2/13-openai-proposal-preview.png) |
| 6–7. Confirm and compare | Select **Apply proposal**, open **Strategy simulation** and choose the pinned **Original demonstration**. Inspect rank and score movement. Fabián remains first with a recalculated score of 70.57, and Brais Méndez moves from fifth to third. Show why the candidate count stays at 27. [Live confirmed comparison](../../dashboards/screenshots/v1.2/14-openai-confirmed-comparison.png) |
| 8. Generate a report | Ask “Prepare a scouting report for the top 3 candidates. Use this exact objective: Historical recruitment screening”. Open **Scouting reports**, keep the matching objective and count, and download the PDF and CSV. Show that both exports use the active Custom scenario and that the report commentary is associated with its objective and selected candidates. [Live report screen](../../dashboards/screenshots/v1.2/15-openai-scouting-report.png) · [PDF](samples/openai-demo-scouting-report.pdf) · [CSV](samples/openai-demo-scouting-report.csv) |

Close with the shared-corpus results and an example of a blocked response. Explain how the engine uses broad historical position groups and how recruitment staff would combine this screen with role context and video review. [Matched provider evaluation](extended-provider-evaluation.md)

The capture replay used eight OpenAI requests, 22,946 input tokens and 221 output tokens at an estimated USD 0.018204. The four assistant turns took 2.914 s, 2.103 s, 1.497 s and 1.389 s end to end.

Use the saved captures for an interview without paid credentials or internet access. With no cloud usage, the manual Standard Analytics workflow can show the same calculations and exports. Local Ollama is available when installed, with provider-specific reliability documented in the evaluation.
