"""Restricted analytical functions available to the assistant."""

from dataclasses import dataclass
from typing import Annotated, Literal

from pydantic import Field

from .contracts import (
    Age,
    CohortMinimum,
    Contract,
    Group,
    GroupAdjustment,
    Minutes,
    Name,
    ScenarioPatch,
    Spell,
)
from .reports import report_data


class Empty(Contract):
    pass


class Search(Contract):
    query: Name
    position: Group | None = None
    offset: Annotated[int, Field(ge=0, le=600)] = 0
    limit: Annotated[int, Field(ge=1, le=12)] = 8


class Resolve(Contract):
    query: Name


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


class Report(Contract):
    objective: Annotated[str, Field(min_length=1, max_length=200)]
    count: Annotated[int, Field(ge=1, le=3)] = 3


def compact_results(engine, scenario):
    result = engine.results(scenario)
    result["candidates"] = result["candidates"][:8]
    return result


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
        scenario = engine.patch(
            scenario,
            ScenarioPatch(reference_id=args.reference_id, peer_id=args.peer_id),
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
        lambda e, w, a: e.search(a.query, a.position, a.offset, a.limit),
    ),
    "resolve_player_identity": Tool(
        Resolve,
        "Resolve an exact stable ID or unique name; ambiguous names require clarification.",
        lambda e, w, a: e.resolve(a.query),
    ),
    "get_player_profile": Tool(
        Profile,
        "Raw metrics and complete-case cohort percentiles for a historical spell.",
        lambda e, w, a: e.player_profile(a.spell_id, a.cohort_minimum),
    ),
    "find_similar_players": Tool(
        Empty,
        "Get current eligible ranking (first eight maximum).",
        lambda e, w, a: compact_results(e, w.current.scenario),
    ),
    "set_recruitment_scenario": Tool(
        ScenarioPatch,
        "Change active reference, peer, eligibility or weights; null fields leave unchanged. Age bounds are inclusive. Use stable IDs.",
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
            a.position, a.strategy, a.max_age, a.min_minutes, a.cohort_minimum, a.limit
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
