"""Restricted analytical functions available to the assistant."""

from dataclasses import dataclass
from typing import Annotated, Literal

from pydantic import Field, model_validator

from .contracts import (
    Age,
    CohortMinimum,
    Contract,
    Group,
    GroupAdjustment,
    Minutes,
    Name,
    Normalisation,
    ScenarioPatch,
    ScopeIDs,
    Spell,
)
from .reports import report_data


class Empty(Contract):
    pass


class Ranking(Contract):
    candidate_scopes: ScopeIDs | None = None


class LookupScope(Contract):
    scope: Annotated[str, Field(pattern=r"^[a-z0-9-]{1,48}$")] | None = None
    season_id: Annotated[int, Field(gt=0)] | None = None


class Resolve(LookupScope):
    player_name: Name | None = Field(default=None, description="Player name only")
    club: Name | None = None
    competition: Name | None = Field(default=None, description="Catalog competition name")
    season: Name | None = Field(default=None, description="Historical season label, e.g. 2017/18")
    position: Literal["MID", "DEF", "FWD", "GKP"] | None = None
    role: Literal["reference", "peer"] | None = None
    query: Name | None = Field(default=None, description="Legacy name or spell ID; use player_name for new lookups")

    @model_validator(mode="after")
    def one_name(self):
        if (self.player_name is None) == (self.query is None):
            raise ValueError("Supply exactly one player_name or legacy query")
        return self


class Search(LookupScope):
    query: Name
    position: Group | None = None
    offset: Annotated[int, Field(ge=0, le=10000)] = 0
    limit: Annotated[int, Field(ge=1, le=12)] = 8


class Profile(Contract):
    spell_id: Spell
    cohort_minimum: CohortMinimum = 900


class Peer(Contract):
    peer_id: Spell = Field(
        description="Stable spell_id for the second explicitly named player, or comparison peer"
    )
    reference_id: Spell | None = Field(
        default=None,
        description="Stable spell_id for the first explicitly named player; null only for comparison with the active recruitment reference",
    )


class Explanation(Contract):
    peer_id: Spell | None = None


class RankedPair(Contract):
    first_id: Spell = Field(
        description="Stable spell_id for the first candidate in the user's ranking question"
    )
    second_id: Spell = Field(
        description="Stable spell_id for the second candidate in the user's ranking question"
    )


class Position(Contract):
    position: Group


class SnapshotRequest(Contract):
    snapshot_id: Name = "previous"


class ScenarioComparison(SnapshotRequest):
    target: Literal["active", "proposed"] | None = None


class Screen(Contract):
    position: Group
    strategy: Name
    max_age: Age
    min_minutes: Minutes = 900
    cohort_minimum: CohortMinimum = 900
    limit: Annotated[int, Field(ge=1, le=8)] = 5
    candidate_scopes: ScopeIDs | None = None
    normalisation: Normalisation | None = None


class Report(Contract):
    objective: Annotated[str, Field(min_length=1, max_length=200)]
    count: Annotated[int, Field(ge=1, le=3)] = 3


def compact_results(engine, scenario):
    result = engine.results(scenario)
    result["candidates"] = result["candidates"][:8]
    return result


def rank(engine, workspace, args):
    scenario = workspace.current.scenario
    if args.candidate_scopes is not None:
        scenario = engine.patch(scenario, ScenarioPatch(candidate_scopes=args.candidate_scopes))
    return compact_results(engine, scenario)


def update(engine, workspace, patch):
    # Null optional fields from strict provider schemas signify no change.
    patch = ScenarioPatch.model_validate(patch.model_dump(exclude_none=True))
    before = workspace.current.scenario
    after = engine.patch(before, patch)
    workspace.change(after, "Assistant criteria")
    return {
        "scenario": after.model_dump(),
        "results": compact_results(engine, after),
        "changed": before != after,
    }


def adjust(engine, workspace, args):
    before = workspace.current.scenario
    after = engine.adjust(before, args)
    workspace.change(after, "Assistant weight adjustment")
    comparison = engine.compare_scenarios(before, after)
    comparison["rows"] = comparison["rows"][:10]
    return {
        "adjustment": args.model_dump(),
        "results": compact_results(engine, after),
        "comparison": comparison,
    }


def compare(engine, workspace, args):
    return engine.compare(workspace.current.scenario, args.peer_id)


def compare_explicit(engine, workspace, args):
    scenario = workspace.current.scenario
    if args.reference_id:
        peer_scope = engine.identity(args.peer_id)["scope"]
        reference_scope = engine.identity(args.reference_id)["scope"]
        scopes = sorted({peer_scope, reference_scope})
        scenario = engine.patch(
            scenario,
            ScenarioPatch(reference_id=args.reference_id, peer_id=args.peer_id,
                          candidate_scopes=scopes, club_ids=[]),
        )
    return engine.compare(scenario, args.peer_id)


def explain_rank_difference(engine, workspace, args):
    scenario = workspace.current.scenario
    first, second = (
        engine.compare(scenario, args.first_id),
        engine.compare(scenario, args.second_id),
    )
    a = {m["feature"]: m for m in first["metrics"]}
    b = {m["feature"]: m for m in second["metrics"]}
    differences = [
        {
            "feature": f,
            "label": a[f]["label"],
            "first_distance": a[f]["contribution"],
            "second_distance": b[f]["contribution"],
            "difference": b[f]["contribution"] - a[f]["contribution"],
        }
        for f in a
    ]
    return {
        "first": first["peer"],
        "second": second["peer"],
        "first_score": first["similarity"],
        "second_score": second["similarity"],
        "first_rank": first["rank"],
        "second_rank": second["rank"],
        "reference": first["reference"],
        "score_difference": first["similarity"] - second["similarity"],
        "differences": sorted(
            differences, key=lambda row: (-abs(row["difference"]), row["feature"])
        ),
        "dataset": first["dataset"],
    }


def scenarios(engine, workspace, args):
    target = workspace.current.scenario
    if args.target == "proposed":
        if not workspace.proposal:
            raise ValueError("There is no pending scenario proposal")
        target = workspace.proposal["scenario"]
    difference = engine.compare_scenarios(
        workspace.find(args.snapshot_id).scenario, target
    )
    difference["target"] = args.target or "active"
    difference["rows"] = difference["rows"][:12]
    return difference


def report(engine, workspace, args):
    data = report_data(engine, workspace, args.objective, args.count)
    return {
        k: data[k]
        for k in (
            "objective",
            "reference",
            "dataset",
            "strategy",
            "weights",
            "eligible_count",
            "candidates",
            "comparisons",
            "limitations",
        )
    }


@dataclass(frozen=True)
class Tool:
    schema: type[Contract]
    description: str
    action: object
    mutates: bool = False


TOOLS = {
    "search_players": Tool(
        Search,
        "Search historical player and club names. Use returned stable spell IDs.",
        lambda e, w, a: e.search(a.query, a.position, a.offset, a.limit, a.scope, a.season_id),
    ),
    "resolve_player_identity": Tool(
        Resolve,
        "Resolve a player. Pass the name, club, competition, season and position as separate fields.",
        lambda e, w, a: e.resolve(**a.model_dump(exclude={"role"})),
    ),
    "get_player_profile": Tool(
        Profile,
        "Raw metrics and complete-case cohort percentiles for a historical spell.",
        lambda e, w, a: e.player_profile(a.spell_id, a.cohort_minimum),
    ),
    "find_similar_players": Tool(
        Ranking,
        "Get the first eight eligible results. An explicit candidate scope can be ranked without changing the scenario.",
        rank,
    ),
    "set_recruitment_scenario": Tool(
        ScenarioPatch,
        "Propose reference, peer, eligibility or weights changes. candidate_scopes contains available competition-season keys; [] means reference competition. Null fields leave unchanged.",
        update,
        True,
    ),
    "simulate_recruitment_strategy": Tool(
        GroupAdjustment,
        "Multiply active weights for a documented metric group by factor, then normalize and compare.",
        adjust,
        True,
    ),
    "compare_players": Tool(
        Peer,
        "Compare two explicit stable spell IDs, or the active reference if reference_id is null. Same position cohort; does not change scenario.",
        compare_explicit,
    ),
    "explain_similarity": Tool(
        Explanation,
        "Explain weighted squared percentile distances for specified or active peer.",
        compare,
    ),
    "explain_rank_difference": Tool(
        RankedPair,
        "Compare two candidates against active reference; identify metric-level distance differences and actual ranks.",
        explain_rank_difference,
    ),
    "get_available_metrics": Tool(
        Position,
        "List supported metric definitions and groups for a position.",
        lambda e, w, a: {
            "features": e.catalog()["positions"][a.position]["features"],
            "metrics": e.catalog()["metrics"],
            "groups": e.catalog()["metric_groups"],
        },
    ),
    "get_recruitment_strategies": Tool(
        Position,
        "Get normalized preset weights for a position.",
        lambda e, w, a: e.catalog()["positions"][a.position],
    ),
    "compare_recruitment_scenarios": Tool(
        ScenarioComparison,
        "Compare a baseline snapshot (original, previous or a recent ID) against the active or pending proposed scenario.",
        scenarios,
    ),
    "get_data_quality_information": Tool(
        Empty,
        "Historical dataset, coverage, provenance and limitations.",
        lambda e, w, a: e.data_quality(),
    ),
    "screen_position": Tool(
        Screen,
        "Reference-free weighted percentile activity screening; descriptive, not similarity or quality.",
        lambda e, w, a: e.screen_position(
            a.position, a.strategy, a.max_age, a.min_minutes, a.cohort_minimum, a.limit,
            a.candidate_scopes or (), a.normalisation or "within_competition",
        ),
    ),
    "generate_scouting_report": Tool(
        Report,
        "Prepare evidence for up to three candidates. PDF/CSV download in workspace Reports.",
        report,
    ),
}


def tool_schemas():
    return [
        {
            "name": name,
            "description": tool.description,
            "parameters": tool.schema.model_json_schema(),
        }
        for name, tool in TOOLS.items()
    ]


def execute(engine, workspace, name, arguments):
    if name not in TOOLS:
        raise ValueError("Tool is not authorized")
    tool = TOOLS[name]
    args = tool.schema.model_validate(arguments)
    return tool.action(engine, workspace, args)
