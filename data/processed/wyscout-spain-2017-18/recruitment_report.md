# Historical recruitment screening

La Liga 2017/18 | Run `7c04ee831e1cc471f591`

Reference: Dani Parejo (Valencia); 3007 valid nominal minutes.
Reference population: 123 MID player/club spells. Eligible candidates: 27.
The screening examines measured statistical resemblance for further video review. It does not evaluate current transfer availability or future potential.

| Rank | Player | Club | Age | Minutes | Similarity |
| ---: | --- | --- | ---: | ---: | ---: |
| 1 | Fabián | Real Betis | 22 | 2662 | 69.61 |
| 2 | Marco Asensio | Real Madrid | 22 | 1839 | 69.31 |
| 3 | Pablo Fornals | Villarreal | 22 | 2622 | 63.04 |
| 4 | Saúl | Atlético Madrid | 23 | 3067 | 61.48 |
| 5 | Brais Méndez | Celta de Vigo | 21 | 952 | 59.18 |
| 6 | E. Bardhi | Levante | 22 | 1579 | 58.03 |
| 7 | Samu Castillejo | Villarreal | 23 | 2084 | 57.77 |
| 8 | Zubeldía | Real Sociedad | 21 | 1577 | 55.63 |
| 9 | J. Lerma | Levante | 23 | 2139 | 54.65 |
| 10 | Joan Jordán | Eibar | 23 | 2403 | 53.42 |

## Method and limitations

Weighted Euclidean distance on cohort percentiles. Candidate age and club filters are applied after scaling. Scores describe a broad nominal position profile. The progressive pass metric is a coordinate-based proxy; team style and possession are not adjusted. 3 team-matches were quarantined in this snapshot. Consult the quality and contribution CSVs for the actual run.

| Feature | Normalized weight |
| --- | ---: |
| progressive_completed_passes_90 | 30.00% |
| chance_creating_actions_90 | 25.00% |
| shots_90 | 15.00% |
| interception_tags_90 | 15.00% |
| ground_duel_win_pct | 15.00% |

## Sensitivity

| Scenario | Candidate count | Top-k overlap | Max rank change |
| --- | ---: | ---: | ---: |
| equal_weights | 27 | 9 / 10 | 7 |
| omit_progressive_completed_passes_90 | 27 | 3 / 10 | 19 |
| omit_chance_creating_actions_90 | 27 | 8 / 10 | 14 |
| omit_shots_90 | 27 | 9 / 10 | 8 |
| omit_interception_tags_90 | 27 | 9 / 10 | 2 |
| omit_ground_duel_win_pct | 27 | 8 / 10 | 10 |
| minimum_600 | 29 | 9 / 10 | 4 |
| minimum_1200 | 23 | 9 / 10 | 4 |

Data: Wyscout public soccer match event dataset, Pappalardo and Massucco (2019), [Figshare collection v5](https://doi.org/10.6084/m9.figshare.c.4415000.v5), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Transformed and analysed by the project author. References: [Scientific Data](https://doi.org/10.1038/s41597-019-0247-7), [PlayeRank](https://doi.org/10.1145/3343172).
