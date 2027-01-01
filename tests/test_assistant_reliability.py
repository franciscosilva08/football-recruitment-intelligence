"""Offline contracts for lookup, request scope, evidence and frozen evaluations."""

import json
from pathlib import Path

import httpx2
from openai import OpenAI
import pytest

from football_recruitment.assistant.contracts import ScenarioPatch, Settings
from football_recruitment.assistant.engine import RecruitmentEngine
from football_recruitment.assistant.orchestration import run_turn
from football_recruitment.assistant.player_lookup import HistoricalScopeError
from football_recruitment.assistant.providers import Budget, Call, OpenAITurn, ProviderError, Reply
from football_recruitment.assistant.state import Session, Workspace
from football_recruitment.assistant.tools import execute
from football_recruitment.multileague import DEFAULT_CATALOG
from scripts.evaluate_assistant import read_heldout_corpus


@pytest.fixture(scope="module")
def engine():
    if not (DEFAULT_CATALOG / "catalog_manifest.json").is_file():
        pytest.skip("Generate the domestic catalog with python -m football_recruitment.multileague")
    return RecruitmentEngine(catalog=DEFAULT_CATALOG)


@pytest.mark.parametrize(("arguments", "spell"), [
    ({"player_name": "Fabian", "club": "Real Betis", "competition": "La Liga",
      "season": "2017-2018", "position": "MID"}, "795-181144-684-346195"),
    ({"player_name": "Corentin Tolisso", "club": "Bayern", "competition": "Bundesliga",
      "season": "2017/18", "position": "MID"}, "426-181137-2444-209091"),
    ({"query": "C. Tolisso Bayern Bundesliga 2017/18", "scope": "germany",
      "season_id": 181137}, "426-181137-2444-209091"),
    ({"query": "W. Cyprien Nice 2017/18", "scope": "france",
      "season_id": 181189}, "412-181189-3775-228983"),
    ({"query": "A. Iwobi Arsenal Premier League 2017/18", "club": "Arsenal"}, "364-181150-1609-230020"),
])
def test_identity_fields_and_legacy_lookup(engine, arguments, spell):
    result = execute(engine, None, "resolve_player_identity", arguments)
    assert result["status"] == "resolved"
    assert result["player"]["spell_id"] == spell


def test_identity_constraints_never_fall_back_to_another_spell(engine):
    assert engine.resolve(player_name="Fabián")["status"] == "ambiguous"
    assert engine.resolve(player_name="C. Tolisso", club="Nice")["status"] == "missing"
    assert engine.resolve(player_name="Fabián", club="Betis", position="GKP")["status"] == "missing"
    assert engine.resolve(player_name="A. Iwobi Arsenal")["status"] == "missing"
    with pytest.raises(HistoricalScopeError):
        engine.resolve(player_name="Fabián", club="Betis", competition="Liga Portugal")
    with pytest.raises(HistoricalScopeError):
        engine.resolve(player_name="Fabián", club="Betis", season="2025/26")
    with pytest.raises(HistoricalScopeError):
        engine.resolve(player_name="Fabián", competition="La Liga", season_id=181189)


class ScriptedTurn:
    def __init__(self, tool, arguments):
        self.tool = tool
        self.arguments = arguments

    def step(self, feedback=()):
        if feedback:
            return Reply(final={"kind": "answer", "evidence_ids": [feedback[0][1]["evidence_id"]], "reason": None})
        return Reply(calls=[Call("fixture", self.tool, self.arguments)])

    def close(self):
        pass


def test_explicit_normalisation_requires_a_preview_and_keeps_context(engine):
    current = engine.patch(engine.default, ScenarioPatch(candidate_scopes=["spain", "england", "germany"]))
    session = Session(Workspace.create(current), Settings(provider="mock"))
    question = "Rerank with pooled percentiles using the currently selected leagues."

    def wrong_tool(*_):
        return ScriptedTurn("compare_recruitment_scenarios", {"snapshot_id": "original"})

    with pytest.raises(ProviderError, match="not authorized"):
        run_turn(engine, session, question, wrong_tool)
    assert session.workspace.proposal is None

    def preview(*_):
        return ScriptedTurn("set_recruitment_scenario", {
            "normalisation": "within_competition", "candidate_scopes": ["france"],
        })

    reply = run_turn(engine, session, question, preview)
    assert reply["kind"] == "answer"
    proposal = session.workspace.proposal
    assert proposal["scenario"] == current.model_copy(update={"normalisation": "pooled"})
    assert session.workspace.current.scenario == current
    session.workspace.decide(proposal["id"], apply=False)
    assert session.workspace.current.scenario == current


@pytest.mark.parametrize("message", [
    "Do not use pooled percentiles for this search.",
    "Preview pooled or within-league percentile normalisation.",
    "Read only. Apply pooled percentiles to the active criteria.",
])
def test_normalisation_conflicts_clarify_locally(engine, message):
    session = Session(Workspace.create(engine.default), Settings(provider="mock"))

    def unexpected_provider(*_):
        pytest.fail("A conflicting request should be clarified before dispatch")

    assert run_turn(engine, session, message, unexpected_provider)["kind"] == "clarification"
    assert session.workspace.proposal is None


def test_read_only_ranking_binds_explicit_scope_without_staging(engine):
    session = Session(Workspace.create(engine.default), Settings(provider="mock"))

    def ranking(*_):
        return ScriptedTurn("find_similar_players", {"candidate_scopes": ["england"]})

    reply = run_turn(engine, session, "Read only: find similar players, only candidates from Ligue 1.", ranking)
    evidence = reply["evidence"][0]["data"]
    assert evidence["dataset"]["candidate_scopes"] == ["france"]
    assert evidence["reference"]["scope"] == "spain"
    assert evidence["candidates"] and all(row["scope"] == "france" for row in evidence["candidates"])
    assert session.workspace.current.scenario == engine.default
    assert session.workspace.proposal is None


def test_confirmed_qualified_reference_drives_subsequent_answers(engine):
    session = Session(Workspace.create(engine.default), Settings(provider="mock"))

    class ReferenceTurn(ScriptedTurn):
        def step(self, feedback=()):
            if feedback and feedback[0][0].name == "resolve_player_identity":
                reference_id = feedback[0][1]["data"]["player"]["spell_id"]
                return Reply(calls=[Call("select", "set_recruitment_scenario", {"reference_id": reference_id})])
            if feedback and feedback[0][0].name == "set_recruitment_scenario":
                return Reply(calls=[Call("rank", "find_similar_players", {})])
            if feedback:
                return Reply(final={"kind": "answer", "evidence_ids": ["E2", "E3"], "reason": None})
            return super().step(feedback)

    def reference(*_):
        return ReferenceTurn("resolve_player_identity", {
            "player_name": "Corentin Tolisso", "club": "Bayern", "competition": "Bundesliga",
            "season": "2017/18", "position": "MID", "role": "reference",
        })

    question = "Use Corentin Tolisso from Bayern in the Bundesliga as the reference and limit candidates to Ligue 1 and the Premier League."
    assert run_turn(engine, session, question, reference)["kind"] == "answer"
    proposal = session.workspace.proposal
    assert session.workspace.current.scenario == engine.default
    session.workspace.decide(proposal["id"], apply=True)
    active = session.workspace.current

    def ranking(*_):
        return ScriptedTurn("find_similar_players", {})

    result = run_turn(engine, session, "Which player leads this shortlist? Keep the scenario unchanged.", ranking)
    evidence = result["evidence"][0]["data"]
    assert evidence["reference"]["spell_id"] == "426-181137-2444-209091"
    assert evidence["eligible_count"] == 56
    assert evidence["candidates"][0]["similarity"] == pytest.approx(93.32003221451791)

    def adjust(*_):
        return ScriptedTurn("simulate_recruitment_strategy", {"group": "Defensive contribution", "factor": 0.5})

    result = run_turn(engine, session, "Preview half the Defensive contribution weight in the same competitions.", adjust)
    evidence = result["evidence"][0]["data"]
    assert evidence["results"]["reference"] == engine.identity(active.scenario.reference_id)
    assert evidence["results"]["weights"]["interception_tags_90"] == pytest.approx(0.08823529411764706)
    session.workspace.decide(session.workspace.proposal["id"], apply=False)
    assert session.workspace.current == active


@pytest.mark.parametrize("outcome", ["recovered", "unavailable", "mutation"])
def test_openai_citation_schema_and_bounded_recovery(engine, monkeypatch, outcome):
    monkeypatch.setenv("FRI_ENABLE_OPENAI", "true")
    monkeypatch.setenv("OPENAI_API_KEY", "fixture-key")
    monkeypatch.setenv("FRI_OPENAI_MODEL", "fixture-model")
    monkeypatch.setenv("FRI_OPENAI_LIMIT_MODE", "provider")
    monkeypatch.setenv("FRI_OPENAI_INPUT_USD_PER_MILLION", "0.75")
    monkeypatch.setenv("FRI_OPENAI_OUTPUT_USD_PER_MILLION", "4.50")
    requests = []

    def respond(request):
        requests.append(json.loads(request.content))
        step = len(requests)
        if step == 2 and outcome != "unavailable":
            tool = "set_recruitment_scenario" if outcome == "mutation" else "get_data_quality_information"
            output = {"type": "function_call", "id": "fc_fixture", "call_id": "call_fixture",
                      "name": tool, "arguments": "{}", "status": "completed"}
        else:
            evidence_id = "E1" if step == 3 else "catalog-not-issued"
            answer = json.dumps({"kind": "answer", "evidence_ids": [evidence_id], "reason": None})
            output = {"type": "message", "id": f"msg_fixture_{step}", "role": "assistant", "status": "completed",
                      "content": [{"type": "output_text", "annotations": [], "text": answer}]}
        return httpx2.Response(200, json={
            "id": f"resp_fixture_{step}", "object": "response", "model": "fixture-model", "created_at": 1,
            "status": "completed", "output": [output],
            "usage": {"input_tokens": 100, "output_tokens": 20, "total_tokens": 120},
        })

    client = OpenAI(api_key="fixture-key", max_retries=0,
                    http_client=httpx2.Client(transport=httpx2.MockTransport(respond)))
    session = Session(Workspace.create(engine.default), Settings(provider="openai", model="fixture-model"))

    def factory(settings, usage, messages, tools, schema, *_):
        return OpenAITurn(settings, usage, messages, tools, schema, client=client, budget=Budget())

    question = "List all available competitions."
    if outcome == "recovered":
        reply = run_turn(engine, session, question, factory)
        assert [item["tool"] for item in reply["evidence"]] == ["get_data_quality_information"]
        assert len(requests) == 3
        cited = requests[2]["text"]["format"]["schema"]["properties"]["evidence_ids"]
        assert cited["items"]["enum"] == ["E1"]
    else:
        if outcome == "mutation":
            question = "Can you help me analyse this historical shortlist?"
        with pytest.raises(ProviderError, match="unavailable evidence|not authorized"):
            run_turn(engine, session, question, factory)
        assert len(requests) == 2
    initial = requests[0]["text"]["format"]["schema"]["properties"]["evidence_ids"]
    assert initial["maxItems"] == 0
    instruction = requests[1]["input"][-1]
    assert instruction["role"] == "developer"
    assert "Only cite these earned IDs: []" in instruction["content"]
    assert session.workspace.current.scenario == engine.default
    assert session.workspace.proposal is None


def test_independent_comparison_aliases_produce_the_same_evidence(engine):
    workspace = Workspace.create(engine.default)
    after = engine.patch(engine.default, ScenarioPatch(candidate_scopes=["spain", "england", "germany", "italy"], max_age=21))
    workspace.change(after, "Confirmed assistant proposal")
    expected = execute(engine, workspace, "compare_recruitment_scenarios", {"snapshot_id": "original", "target": "active"})
    observed = execute(engine, workspace, "compare_recruitment_scenarios", {"snapshot_id": "scenario-0", "target": "active"})
    assert expected == observed
    assert (observed["entered"], observed["after_eligible"]) == (9, 41)
    empty = Workspace.create(None)
    empty.change(engine.default, "First confirmed reference")
    assert empty.find("original").id == "scenario-1"


@pytest.mark.parametrize(("name", "turns"), [
    ("v13_openai_heldout.json", 12),
    ("v13_openai_holdout_independent.json", 12),
    ("v13_openai_holdout_generalisation.json", 6),
])
def test_frozen_corpus_bytes(name, turns, tmp_path):
    source = Path(__file__).with_name(name)
    assert sum(len(c["turns"]) for c in read_heldout_corpus(source)["conversations"]) == turns
    copy = tmp_path / name
    copy.write_bytes(source.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="frozen SHA-256"):
        read_heldout_corpus(copy)
