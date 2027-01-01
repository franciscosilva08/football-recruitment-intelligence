# Representative AI-assisted recruitment examples

These examples summarize recorded V1.3.0 OpenAI evaluation turns over the 2017/18 Wyscout catalog. The browser images show the application UI and its scripted evidence demonstration. The scores below come from the analytical evidence captured during the live evaluation. [Full evaluation and remaining limitations](live-gate-3-review.md).

![Five-league recruitment workspace](../../dashboards/screenshots/v1.3/multi-league-recruitment.png)

![Assistant evidence panel in the scripted browser demonstration](../../dashboards/screenshots/v1.3/assistant-evidence-1920x1080.png)

## Confirm a reference and review the shortlist

The evaluator asked for C. Tolisso of Bayern München as the reference, with Premier League and Ligue 1 candidates. The assistant resolved his Bundesliga spell and returned a pending preview. After explicit confirmation, a read-only follow-up returned G. Lo Celso first at **93.32/100** among **56** eligible profiles. A later read-only comparison resolved W. Cyprien of Nice at **86.61/100** and identified ground-duel win percentage, chance creation and interceptions as the largest weighted percentile differences for the pair. [Independent replay, turns 1, 2 and 4](live-gate-3-independent-results.json).

## Preview a weighting change and cancel it

The evaluator requested a preview with the defensive contribution weight group halved. The tool recalculated normalized weights and kept the selected competitions. W. Cyprien moved from third to second in the preview. Eligibility stayed at 56, and one player entered and one left the displayed shortlist. The evaluator cancelled the preview and retained the active scenario. [Independent replay, turn 3](live-gate-3-independent-results.json).

## Preview pooled percentiles and verify coverage

With Dani Parejo as reference and Premier League, Bundesliga and La Liga selected, the assistant previewed pooled percentile normalisation. The preview contained **84** eligible profiles and placed C. Tolisso first at **78.25/100**. The evaluator cancelled it. In a separate read-only turn, the assistant corrected an answer with missing evidence by calling the data coverage tool. The verified response listed all five supported competition-seasons. [Original replay, turns 3 and 12](live-gate-3-original-results.json).

The figures are weighted percentile resemblance within each stated historical scenario. Differences across scenarios depend on reference, population, exposure, percentile mode and weights. Reviewing footage, current performance and tactical context remains a separate recruitment step. [Analytical methodology](technical-reference.md) · [Data attribution](../../DATA_ATTRIBUTION.md).
