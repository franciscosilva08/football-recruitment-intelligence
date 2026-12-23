"""Write reproducible Python oracles and DAX queries for live Desktop acceptance."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from football_recruitment.dynamic import AUTO_PEER, DEFAULT_SOURCE, ORIGINAL, POSITION_DEFAULT, cohort, pairs, read_profiles, shortlist, strategies
from football_recruitment.similarity import spell_id


def cases(source):
    rows = read_profiles(source / "player_season_stats.csv")
    references = {row["player_id"]: row for row in rows if row["minutes"] >= 1200}
    specs = [(3286, ORIGINAL, 900, 16, 23, 900, 0), (8287, "Balanced", 900, 18, 30, 1200, 0),
             (3346, "Defensive contribution", 900, 16, 23, 900, 0), (14723, "Passing and distribution", 600, 16, 30, 600, 60),
             (next(r["player_id"] for r in references.values() if r["position_group"] == "DEF"), "Balanced", 900, 16, 30, 900, 0),
             (next(r["player_id"] for r in references.values() if r["position_group"] == "FWD"), "Goal threat", 1200, 16, 30, 1200, 0),
             (3286, ORIGINAL, 900, 16, 23, 3600, 100),
             (3286, "Balanced", 900, 16, 35, 900, 0)]
    # Repeat the eight independent review cases, followed by explicit peer and
    # default-control regressions. Use stable IDs from the licensed snapshot.
    specifications = [(spec, None, False) for spec in specs]
    specifications.extend([
        ((3286, ORIGINAL, 900, 16, 23, 900, 0), 261127, False),
        ((3286, ORIGINAL, 900, 16, 23, 900, 0), 20922, False),
        ((3286, ORIGINAL, 900, 16, 23, 900, 0), None, True),
        ((next(r["player_id"] for r in references.values() if r["position_group"] == "DEF"), ORIGINAL, 900, 16, 30, 900, 0), None, False),
    ])
    output = []
    for (person, strategy, exposure, lo, hi, mins, threshold), explicit_peer, automatic in specifications:
        ref = references[person]
        key = spell_id(ref)
        group = ref["position_group"]
        by_id, ranks, _ = cohort(rows, group, exposure)
        weights = strategies(group).get(strategy)
        club_test = person == 3286 and strategy == "Balanced"
        allowed_clubs = {684} if club_test else None
        top_count = 5 if club_test else 10
        ordered = pairs(by_id, ranks, key, weights) if weights else []
        result = shortlist(ordered, ref, lo, hi, mins, threshold, exclude_club=not club_test, clubs=allowed_clubs)
        strategy_choice = POSITION_DEFAULT if automatic else strategy
        filters = [f'TREATAS({{"{key}"}}, ReferenceSpells[Spell ID])',
                   f'TREATAS({{"{strategy_choice}"}}, Strategies[Strategy])',
                   f'TREATAS({{{exposure}}}, CohortMinimum[Minimum])', f'TREATAS({{{lo}}}, AgeMinimum[Minimum])',
                   f'TREATAS({{{hi}}}, AgeMaximum[Maximum])', f'TREATAS({{{mins}}}, CandidateMinimum[Minimum])',
                   f'TREATAS({{{threshold}}}, ScoreMinimum[Minimum])']
        if club_test:
            filters.extend(['TREATAS({684}, CandidateClubs[Team id])',
                            'TREATAS({"Include reference club"}, ClubPolicy[Policy])',
                            "TREATAS({5}, 'TopCount'[Count])"])
        best = result[0]["candidate_spell_id"] if result else None
        peer_key = best
        if explicit_peer:
            peer_key = next(spell_id(row) for row in rows if row["player_id"] == explicit_peer)
            filters.append(f'TREATAS({{"{peer_key}"}}, PeerSpells[Spell ID])')
        elif automatic:
            filters.append(f'TREATAS({{"{AUTO_PEER}"}}, PeerSpells[Spell ID])')
        filter_text = ", ".join(filters)
        summary = f'EVALUATE CALCULATETABLE(ROW("Cohort",[Cohort size],"Eligible",[Eligible candidates],"Best",[Best eligible key],"Score",[Peer score],"Rank",[Peer rank],"Status",[Scenario status],"Peer",[Peer key],"Clubs",[Active clubs]), {filter_text})'
        ranking = f'EVALUATE CALCULATETABLE(FILTER(SUMMARIZECOLUMNS(Profiles[Spell ID], "Rank",[Displayed rank],"Score",[Displayed score]), NOT ISBLANK([Rank])), {filter_text}) ORDER BY [Rank]'
        details = f'EVALUATE CALCULATETABLE(FILTER(SUMMARIZECOLUMNS(Features[Feature],"Weight",[Feature weight],"Ref",[Reference percentile],"Peer",[Peer percentile],"Distance",[Distance contribution]), NOT ISBLANK([Distance])), {filter_text})'
        alternatives = f'EVALUATE CALCULATETABLE(SUMMARIZECOLUMNS(Alternatives[Strategy],"Similarity",[Alternate score],"Rank",[Alternate rank]), {filter_text})'
        age_counts = f'EVALUATE CALCULATETABLE(SUMMARIZECOLUMNS(Profiles[Age], "Count", [Eligible age count]), {filter_text}) ORDER BY Profiles[Age]'
        peer = next((p for p in ordered if p["candidate_spell_id"] == peer_key), None)
        expected_details = []
        expected_alt = []
        if peer:
            expected_details = [dict(feature=f, weight=w, ref=ranks[f][key], peer=ranks[f][peer_key],
                                     distance=w*(ranks[f][peer_key]-ranks[f][key])**2) for f,w in weights.items()]
            for alternate, alternate_weights in strategies(group).items():
                alt_ordered = pairs(by_id, ranks, key, alternate_weights)
                candidate = next(p for p in alt_ordered if p["candidate_spell_id"] == peer_key)
                eligible = shortlist(alt_ordered, ref, lo, hi, mins, threshold, exclude_club=not club_test, clubs=allowed_clubs)
                rank = next((p["rank"] for p in eligible if p["candidate_spell_id"] == peer_key), None)
                expected_alt.append(dict(strategy=alternate, similarity=candidate["similarity"], rank=rank))
        expected_ages = {age: sum(p["candidate_age"] == age for p in result) for age in sorted({p["candidate_age"] for p in result})}
        suffix = " | explicit peer " + str(explicit_peer) if explicit_peer else (" | automatic controls" if automatic else "")
        output.append(dict(name=f'{ref["player_name"]} | {strategy} | {exposure} | {lo}-{hi} | {mins} | {threshold}{suffix}',
                           summary=summary, ranking=ranking, details=details, alternatives=alternatives, ages=age_counts,
                           expected_cohort=len(by_id), eligible=len(result), expected=result[:top_count], expected_alternatives=expected_alt,
                           expected_details=expected_details, expected_ages=expected_ages,
                           expected_peer=peer_key, expected_peer_score=peer["similarity"] if peer else None,
                           expected_clubs="Real Betis" if club_test else "All clubs (reference-club policy applies)", best=best))
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(json.dumps(cases(args.source), indent=2, ensure_ascii=False), encoding="utf-8")
