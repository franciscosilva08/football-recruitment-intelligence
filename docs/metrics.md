# Performance metric definitions

The relational layer contains `playing_time`, `player_match_stats`, `player_season_counts`, `player_season_stats` and `player_season_totals`. Player-match rows include valid recorded appearances with zero nominal minutes; unused and quarantined roster rows remain available in `playing_time`. Event counts use only attributed events belonging to valid appearances. Second-half stoppage events are included in numerator counts, with regulation minutes in the denominator, as in common per-90 conventions. A player with zero total nominal minutes receives null per-90 rates. Ratios use known outcomes only and return null when no denominator exists.

Source definitions: [Wyscout event schema and tag definitions](https://support.wyscout.com/matches-wyid-events), [research paper](https://doi.org/10.1038/s41597-019-0247-7). These are local calculations from archived Wyscout events, rather than a current commercial product's official aggregate statistics.

| Metric | Count or denominator | Interpretation / limitation |
| --- | --- | --- |
| Goals | Goal tag 101 on shot or free-kick events (types 10/3), excluding own goal tag 102 | Includes penalties and direct set-piece goals; excludes duplicated goalkeeper save records |
| Assists / key passes | Tags 301 / 302, excluding save attempts | Provider-tagged actions, may occur on set pieces and other event types |
| Chance-creating actions | Any 301 or 302 once per event | Custom combined indicator, dependent on teammates and set-piece duties |
| Shots | Type 10 or type 3 subtype 33/35 (free-kick shot / penalty) | A directly scored corner is a goal but falls outside this explicit shot definition |
| Shot accuracy | 1801-tagged shots / shots carrying exactly one of 1801, 1802 | Provider accuracy tag, not a separately verified on-target definition |
| Passes / completed passes | Type 8 / accurate 1801 without 1802 | Excludes restart events encoded as type 3 |
| Pass accuracy | Completed / known pass outcomes (exactly one of 1801/1802) | Context and pass difficulty affect accuracy |
| Forward passes | Type 8 with end x > start x | Simple directional proxy, not the commercial pass taxonomy |
| Progressive completed passes | Accurate type 8 with end x minus start x >=10 on 0–100 attacking-oriented coordinates | Experimental longitudinal progress proxy, not an official progressive-pass definition or physical meters |
| Final-third entries | Accurate type 8 crossing x=66.67 from below | Completed-pass entry proxy, no carries |
| Interception tags / sliding tackle tags | 1401 / 1601 once per event, excluding save attempts | Counts tagged events, may reflect closely related actions; does not measure all tackles or unique recoveries |
| Ground / aerial duels | Type 1 subtype 11/12/13 or 10 | Duel records are player-side observations, not unique team contests |
| Duel win percentage | Tag 703 / duels with exactly one of 701,702,703 | Neutral (702) included in denominator; no unknown outcomes imputed |
| Successful take-on duels | Ground attacking duel subtype 11 with take-on tag 503/504 and accurate 1801 | Narrow dribble proxy, not all dribbles |

All per-90 metrics are count * 90 / nominal minutes; percentages are numerator * 100 / defined denominator. Negative counts are rejected. Ratios with numerator larger than denominator fail validation. Season-level statistics are summed by competition, season, team and stable player ID before defining rates. `player_season_totals` provides competition-wide counts and minutes per player with club-spell counts. Rate averages across clubs or matches would be statistically inappropriate. Display names normalize literal Unicode escapes, while identity joins always use source IDs.

Age is calculated at 20 May 2018 (configurable) from source birth dates, using completed years; ages outside 14–60 or malformed dates are excluded from age-filter eligibility. The provider nominal role is the comparison position group. The source does not identify a player's exact on-pitch position or variations within a match. Therefore comparing nominal midfielders is an exploratory broad-position analysis. Goalkeeper-specific metrics and xG/xA/xT/OBV are outside this milestone.

## Real-data checks

10,515 valid player-match rows, 572 player/club season spells, 16 players with multiple club spells, one zero-minute spell, no missing/invalid ages among included spells. All 760 source team scores reconcile with 994 attributed attacking/free-kick goals and 30 own goals credited to the opponent, including the quarantined matches. The analytical layer excludes those games for the affected teams, yielding 988 attributed goals across valid appearances. All percentage numerators are bounded by their denominators and season exposure reconciles with the minutes layer.

In the 123 nominal midfielder spells with at least 900 valid minutes, Pearson correlation between passes/90 and the progressive-pass proxy/90 is 0.92; pass accuracy also correlates with the proxy (0.69). This motivates excluding total pass volume and pass accuracy from the primary comparison feature set while retaining both metrics as scouting context. The proxy describes measured forward passing, rather than a player's true ability to progress the ball.
