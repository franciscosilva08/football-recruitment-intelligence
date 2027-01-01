# Scouting workflow and contextual assistant

## Starting a recruitment search

Home offers a player search, an assistant entry and an explicit historical demonstration inside one football-pitch banner. The fresh workspace starts empty. The integrated search accepts names or clubs and distinguishes the available historical player spells.

The dedicated assistant supports questions before a reference is selected. In the analytical workspaces, **Explain this ranking**, **Explain this comparison** and **Explore alternative priorities** open the same conversation in a side panel. Opening a panel or choosing a suggested question fills the composer. The scout submits the question explicitly. **Open full assistant** moves to the dedicated page with the same conversation, scenario and draft.

When a question is sent, the backend supplies the active reference, selected peer when present, filters, normalized weights, strategy name and a bounded shortlist. The comparison view also supplies the displayed peer's metric evidence. Strategy simulation can add recent scenario weight and eligibility changes. The server derives these fields from its own session. The browser sends the question, read-only preference and workspace name. The provider selects validated tools, and the engine calculates the figures. New proposals remain pending until the scout confirms them.

The conversation shows provider branding and availability. Settings retains exact model identifiers, configuration, tokens and spending information. The conversation keeps tool diagnostics behind **Technical details and tool trace**.

## Recruitment priorities

- Choose a position-appropriate preset or adjust individual metrics with sliders and precise number fields. The metric definitions describe the recorded events and rates.
- The percentages express relative importance. Zero excludes a metric. An all-zero draft or an invalid input disables preview and application.
- **Reset to default** resets the draft to the position defaults. **Preview priorities** computes eligible counts and shortlist movement using the same engine as the active ranking. The current ranking remains in use until **Apply weights** is selected.
- The preview records the originating scenario ID. The server rejects application if a different scenario became active in the meantime.

## Similarity breakdown

Each row shows both players' raw values, percentiles, the signed candidate-minus-reference gap and the active importance. Percentiles describe position within the historical cohort. Similarity describes resemblance in the selected metrics.

A metric's distance share is its weighted squared percentile gap divided by the total squared distance. It measures the makeup of the distance and does not subtract points directly from the similarity score. All shares are unavailable when the total distance is zero. **Advanced methodology** retains the full numerical breakdown and formula.

## Browser captures

- [Integrated Home on desktop](../../dashboards/screenshots/v1.2.1/home-1920x1080.png) and [phone](../../dashboards/screenshots/v1.2.1/home-390x844.png)
- [Contextual assistant on laptop](../../dashboards/screenshots/v1.2.1/contextual-ranking-1280x720.png) and [phone](../../dashboards/screenshots/v1.2.1/contextual-assistant-390x844.png)
- [Recruitment priority preview](../../dashboards/screenshots/v1.2.1/recruitment-priorities-1440x900.png) and [Similarity Breakdown](../../dashboards/screenshots/v1.2.1/similarity-breakdown-1440x900.png)

The new assistant captures use the scripted provider. Previously recorded live GPT-5.4 mini results remain part of the V1.2.0 evidence.
