# Historical midfield recruitment case study

## Recruitment question

At the end of the 2017/18 Spanish La Liga season, which younger midfielder profiles warrant further video review for a role emphasising ball progression, chance creation and defensive involvement, using Valencia's Dani Parejo as the reference? This is an independent hypothetical scouting exercise using historical observations.

## Data and method

The Wyscout research dataset supplies 380 matches and 628,659 events. The pipeline checks full fixture coverage, reconstructs regulation-minute exposure from formations, substitutions and dismissals, and excludes three inconsistent team-match exposures. It produces 572 player/club season spells and preserves transfers as separate club spells.

The reference population comprises 123 nominal midfield spells with at least 900 valid nominal minutes and complete selected features. Each feature is transformed into an average-rank percentile within that fixed population. The weighted root-mean-square percentile gap from Parejo is subtracted from 100. The feature weights express an exploratory recruitment hypothesis.

| Feature | Weight |
| --- | ---: |
| Completed forward-progression proxy passes per 90 | 30% |
| Chance-creating actions per 90 | 25% |
| Shots per 90 | 15% |
| Interception-tagged events per 90 | 15% |
| Ground duel win percentage | 15% |

Eligibility is applied after feature scaling: age 16–23 on 20 May 2018, exclusion of Valencia and the benchmark player. The resulting 27 eligible spells are ranked for further analysis. Parejo recorded 3,007 valid nominal minutes, 22.39 progression proxy passes per 90 and 1.05 chance-creating actions per 90.

## Findings

| Rank | Historical player | Club | Age | Valid minutes | Similarity |
| ---: | --- | --- | ---: | ---: | ---: |
| 1 | Fabián | Real Betis | 22 | 2,662 | 69.61 |
| 2 | Marco Asensio | Real Madrid | 22 | 1,839 | 69.31 |
| 3 | Pablo Fornals | Villarreal | 22 | 2,622 | 63.04 |
| 4 | Saúl | Atlético Madrid | 23 | 3,067 | 61.48 |
| 5 | Brais Méndez | Celta de Vigo | 21 | 952 | 59.18 |

Fabián is the leading measured resemblance under these assumptions. His progression proxy rate was 14.84 per 90 versus Parejo's 22.39. Chance creation was 0.34 versus 1.05, contributing the greatest squared distance; interception-tag volume was higher (4.70 versus 3.86). The comparison identifies questions for footage review regarding progressive distribution, creative responsibilities and defensive opportunities. Asensio's second place illustrates the need to examine actual tactical deployment within a broad nominal position grouping.

## Sensitivity and decision use

| Scenario | Eligible spells | Top-ten overlap | Largest rank movement among common spells |
| --- | ---: | ---: | ---: |
| Equal weights | 27 | 9/10 | 7 |
| Omit progression | 27 | 3/10 | 19 |
| Minimum 600 minutes | 29 | 9/10 | 4 |
| Minimum 1,200 minutes | 23 | 9/10 | 4 |

The progression proxy materially influences the shortlist. The ranking supports prioritisation for video assessment, with alternative weights and feature gaps available to the reviewer. The analysis uses a single historical season with broad role labels, nominal minutes, and event-tag definitions. It lacks possession or team-style adjustment, tracking, fine-grained tactical roles, validated prediction targets, transfer prices and availability. A similarity score is a relative statistical distance; it has no calibrated recruitment-success interpretation. Current player circumstances and future development require separate evidence and professional football judgment.

See [similarity methodology](similarity.md), [metric definitions](metrics.md) and [Power BI validation](power-bi-automation.md) for calculation details, source quality and interactive report instructions.

Data: Pappalardo and Massucco (2019), Wyscout *Soccer match event dataset*, [Figshare collection v5](https://doi.org/10.6084/m9.figshare.c.4415000.v5), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The original observations have been extracted, normalised, aggregated and scored. Research references: [Scientific Data 6, 236](https://doi.org/10.1038/s41597-019-0247-7) and [PlayeRank](https://doi.org/10.1145/3343172).
