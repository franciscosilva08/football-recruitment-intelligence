import csv
import sqlite3
from bisect import bisect_left, bisect_right
from io import StringIO
import json
from math import fsum, isfinite, sqrt

from fastapi.testclient import TestClient
import pytest

from football_recruitment.assistant.api import create_app
from football_recruitment.assistant.contracts import ScenarioPatch, Settings
from football_recruitment.assistant.engine import RecruitmentEngine, available_features
from football_recruitment.assistant.orchestration import run_turn, validated_user_constraints
from football_recruitment.assistant.providers import Budget, Call, OpenAITurn
from football_recruitment.assistant.scope_intent import interpret_scope
from football_recruitment.assistant.state import Session, Workspace
from football_recruitment.assistant.tools import execute
from football_recruitment.dynamic import DEFAULT_OUTPUT, DEFAULT_SOURCE, ORIGINAL, strategies, verify
from football_recruitment.multileague import DEFAULT_CATALOG, read_database, validate_catalog
from football_recruitment.warehouse import event_row


@pytest.fixture(scope="module")
def engine():
    if not (DEFAULT_CATALOG / "catalog_manifest.json").is_file():
        pytest.skip("Generate the domestic catalog with python -m football_recruitment.multileague")
    return RecruitmentEngine(catalog=DEFAULT_CATALOG)


def test_invalid_coordinate_preserves_event_identity_and_records_evidence():
    event = {"id": 9, "matchId": 2, "teamId": 3, "playerId": 4, "eventSec": 5,
             "matchPeriod": "1H", "eventId": 8, "eventName": "Pass", "subEventId": 85,
             "subEventName": "Simple pass", "positions": [{"x": -1, "y": 2}, {"x": 60, "y": 4}], "tags": []}
    with pytest.raises(ValueError, match="coordinates"):
        event_row(event)
    issues = []
    row = event_row(event, issues)
    assert row[:4] == (9, 2, 3, 4)
    assert row[10:14] == (None, None, 60, 4)
    assert issues[0][:3] == (2, 3, "invalid_event_coordinates")


def test_catalog_inventory_and_relational_identity(engine):
    manifest = validate_catalog(DEFAULT_CATALOG)
    assert len({item["competition"]["season_id"] for item in manifest["scopes"].values()}) == 5
    with read_database(DEFAULT_CATALOG / "catalog.sqlite") as db:
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
        assert db.execute("SELECT SUM(matches), SUM(events), SUM(profiles) FROM coverage").fetchone() == (1826, 3071395, 2691)
        assert db.execute("""SELECT count(*) FROM (
            SELECT s.scope,s.player_id FROM player_club_spell s
            GROUP BY s.scope,s.player_id HAVING count(DISTINCT s.team_id)>1
        )""").fetchone()[0] > 0
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            db.execute("DELETE FROM coverage")


def test_baseline_and_cross_league_modes(engine):
    verify(DEFAULT_SOURCE)
    verify(DEFAULT_OUTPUT, "dynamic_manifest.json")
    original = engine.results(engine.default)
    assert (original["cohort_size"], original["eligible_count"]) == (123, 27)
    assert original["candidates"][0]["similarity"] == 69.61480682459036
    all_scopes = list(engine.scopes)
    within = engine.patch(engine.default, ScenarioPatch(candidate_scopes=all_scopes))
    pooled = engine.patch(within, ScenarioPatch(normalisation="pooled"))
    w, p = engine.results(within), engine.results(pooled)
    assert (w["cohort_size"], w["eligible_count"]) == (579, 141)
    assert sum(row["eligible_count"] for row in w["candidate_coverage"]) == 141
    assert sum(row["cohort_size"] for row in w["candidate_coverage"]) == 579
    assert w["eligible_count"] == p["eligible_count"]
    assert w["candidates"][0]["spell_id"] != p["candidates"][0]["spell_id"]
    moved = engine.compare_scenarios(within, pooled)
    assert not moved["same_cohort"]
    assert all(not row["distance_changes"] for row in moved["rows"])
    comparison = engine.compare(within)
    assert comparison["peer"]["scope"] != "spain"
    assert 100 - sum(x["contribution"] for x in comparison["metrics"]) ** 0.5 == pytest.approx(comparison["similarity"])


def test_api_competition_and_season_filters(engine):
    with TestClient(create_app(engine=engine, testing=True)) as client:
        season = engine.scopes["france"]["season_id"]
        response = client.get("/api/players", params={"scope": "france", "season_id": season})
        assert response.status_code == 200
        assert all(r["scope"] == "france" for r in response.json()["players"])
        assert client.get("/api/players", params={"scope": "italy", "season_id": season}).status_code == 422
        assert client.get("/api/players", params={"scope": "portugal"}).status_code == 422


def test_contextual_search_and_explicit_exposure_change(engine):
    with TestClient(create_app(engine=engine, testing=True)) as client:
        session = client.post("/api/sessions", json={}).json()
        headers = {"X-Session-Id": session["session_id"]}

        def find(query, **params):
            return client.get("/api/players", headers=headers, params={"query": query, "selection": "reference", "scope": "spain", **params}).json()

        parejo = find("Dani Parejo")["players"][0]
        assert parejo["age"] > engine.default.max_age and parejo["eligibility"]["status"] == "eligible"
        hidden = find("Diop")
        assert hidden["players"] == [] and hidden["matched_profiles"] >= 1
        diop = next(p for p in find("Diop", include_unavailable=True)["players"] if p["team_name"] == "Eibar")
        unavailable = diop["eligibility"]
        assert diop["minutes"] == 852 and unavailable["status"] == "insufficient_minutes"
        assert find("Neto", include_unavailable=True, position="GKP")["players"][0]["eligibility"]["status"] == "unsupported_position"
        failure = client.patch("/api/scenario", headers=headers, json={"reference_id": diop["spell_id"]})
        assert failure.status_code == 422 and failure.json()["code"] == "insufficient_minutes"
        assert client.get("/api/state", headers=headers).json()["current"] == session["state"]["current"]
        option, = unavailable["alternatives"]
        assert option["minimum"] == 600
        applied = client.patch("/api/scenario", headers=headers | {"X-Scenario-Base": hidden["base_id"]}, json=option["patch"]).json()
        assert applied["current"]["scenario"]["reference_id"] == diop["spell_id"]
        assert applied["current"]["scenario"]["cohort_minimum"] == 600
        assert applied["current"]["scenario"]["min_minutes"] == 900


def test_peer_search_uses_position_and_validated_cross_league_patch(engine):
    with TestClient(create_app(engine=engine, testing=True)) as client:
        headers = {"X-Session-Id": client.post("/api/sessions", json={}).json()["session_id"]}
        current = client.post("/api/demo", headers=headers).json()["current"]

        def find(query, scope):
            return client.get("/api/players", headers=headers, params={"query": query, "selection": "peer", "scope": scope, "include_unavailable": True}).json()["players"][0]

        assert find("Messi", "spain")["eligibility"]["status"] == "incompatible_cohort"
        modric = find("Modric", "spain")
        assert modric["age"] > engine.default.max_age and modric["eligibility"]["status"] == "eligible"
        peer = find("Tolisso", "germany")["eligibility"]
        assert peer["status"] == "eligible" and peer["added_scope"] == "Bundesliga 2017/18"
        reject = client.patch("/api/scenario", headers=headers, json={"peer_id": peer["patch"]["peer_id"]})
        assert reject.status_code == 422 and reject.json()["code"] == "incompatible_cohort"
        assert client.get("/api/state", headers=headers).json()["current"] == current
        result = client.patch("/api/scenario", headers=headers, json=peer["patch"]).json()
        assert set(result["current"]["scenario"]["candidate_scopes"]) == {"spain", "germany"}


def test_search_reports_incomplete_metrics_and_small_competition_cohorts(engine):
    modified = RecruitmentEngine(catalog=DEFAULT_CATALOG)
    modified.profiles["795-181144-684-346195"]["progressive_completed_passes_90"] = None
    native = engine.population("MID", 900, ("germany",))[0]
    ids = {"426-181137-2444-209091", *list(native)[:18]}
    modified.season_rows["germany"] = [modified.profiles[key] for key in ids]

    with TestClient(create_app(engine=modified, testing=True)) as client:
        headers = {"X-Session-Id": client.post("/api/sessions", json={}).json()["session_id"]}
        client.post("/api/demo", headers=headers)

        def find(query, scope, selection):
            return client.get("/api/players", headers=headers, params={"query": query, "selection": selection, "scope": scope, "include_unavailable": True}).json()["players"][0]["eligibility"]

        incomplete = find("Fabián", "spain", "reference")
        assert incomplete["status"] == "incomplete_metrics" and "alternatives" not in incomplete
        small = find("Tolisso", "germany", "peer")
        assert small["status"] == "insufficient_sample" and small["alternatives"] == []


def test_contextual_preview_cancel_and_confirm(engine):
    with TestClient(create_app(engine=engine, testing=True)) as client:
        session = client.post("/api/sessions", json={}).json()
        headers = {"X-Session-Id": session["session_id"]}
        client.post("/api/settings", headers=headers, json={"provider": "mock", "model": ""}).raise_for_status()
        client.post("/api/demo", headers=headers, json={}).raise_for_status()
        original = client.get("/api/state", headers=headers).json()["current"]
        request = {"message": "Restrict the current shortlist to the Premier League.", "view": "recruitment"}
        for apply in (False, True):
            preview = client.post("/api/assistant", headers=headers, json=request)
            preview.raise_for_status()
            state = client.get("/api/state", headers=headers).json()
            assert state["current"] == original
            proposal = state["proposal"]
            assert proposal["scenario"]["candidate_scopes"] == ["england"]
            assert all(p["scope"] == "england" for p in proposal["results"]["candidates"])
            client.post("/api/proposal/decision", headers=headers, json={"proposal_id": proposal["id"], "apply": apply}).raise_for_status()
        state = client.get("/api/state", headers=headers).json()
        assert state["current"]["scenario"]["candidate_scopes"] == ["england"]
        response = client.post("/api/assistant", headers=headers, json={
            "message": "Can I analyse Portuguese players from the 2025/26 season?", "view": "recruitment"
        }).json()
        assert response["reply"]["kind"] == "unsupported"
        assert client.get("/api/state", headers=headers).json()["current"] == state["current"]


def test_reference_free_screening_is_scoped(engine):
    screen = execute(engine, None, "screen_position", {
        "position": "MID", "strategy": "Balanced", "max_age": 22,
        "candidate_scopes": ["germany", "france"],
    })
    assert screen["players"]
    assert all(p["scope"] in ("germany", "france") and p["age"] < 23 for p in screen["players"])


def test_report_records_cross_league_scope_and_weights(engine):
    with TestClient(create_app(engine=engine, testing=True)) as client:
        session = client.post("/api/sessions", json={}).json()
        headers = {"X-Session-Id": session["session_id"]}
        client.patch("/api/scenario", headers=headers, json={
            "reference_id": engine.default.reference_id, "candidate_scopes": ["france"], "normalisation": "pooled",
        }).raise_for_status()
        response = client.post("/api/reports/csv", headers=headers, json={"objective": "Historical comparison", "count": 2})
        response.raise_for_status()
        rows = list(csv.DictReader(StringIO(response.content.decode("utf-8-sig"))))
        assert len(rows) == 2
        assert all(r["candidate_competition"] == "Ligue 1" and r["candidate_season"] == "2017/18"
                   and r["normalisation"] == "pooled" for r in rows)


def test_scripted_reference_resolution_and_multi_league_proposal(engine):
    with TestClient(create_app(engine=engine, testing=True)) as client:
        session = client.post("/api/sessions", json={}).json()
        headers = {"X-Session-Id": session["session_id"]}
        client.post("/api/settings", headers=headers, json={"provider": "mock"}).raise_for_status()
        turn = client.post("/api/assistant", headers=headers, json={
            "message": "Find players similar to Dani Parejo across the five available leagues.", "view": "assistant"
        }).json()
        assert turn["state"]["current"]["scenario"] is None
        assert set(turn["state"]["proposal"]["scenario"]["candidate_scopes"]) == set(engine.scopes)
        assert turn["state"]["proposal"]["results"]["eligible_count"] == 141


def test_scope_conflict_is_atomic_and_restores_exact_club_filters(engine):
    with TestClient(create_app(engine=engine, testing=True)) as client:
        headers = {"X-Session-Id": client.post("/api/sessions", json={}).json()["session_id"]}
        client.post("/api/demo", headers=headers, json={}).raise_for_status()
        active = client.patch("/api/scenario", headers=headers, json={
            "candidate_scopes": list(engine.scopes), "club_ids": [1659, 3775],
        }).json()["current"]
        response = client.patch("/api/scenario", headers=headers, json={"candidate_scopes": ["france"]})
        assert response.status_code == 409
        assert response.json()["compatible_club_ids"] == [3775]
        assert "AFC Bournemouth" in response.json()["detail"]
        assert client.get("/api/state", headers=headers).json()["current"] == active

        updated = client.patch("/api/scenario", headers=headers | {"X-Scenario-Base": active["id"]}, json={
            "candidate_scopes": ["france"], "club_ids": [3775],
        }).json()
        assert updated["current"]["scenario"]["club_ids"] == [3775]
        assert all(candidate["team_id"] == 3775 for candidate in updated["results"]["candidates"])
        restored = client.post("/api/restore", headers=headers, json={"snapshot_id": active["id"]}).json()
        assert restored["current"]["scenario"] == active["scenario"]
        assert client.post("/api/undo", headers=headers, json={}).json()["current"] == updated["current"]


def test_club_conflict_on_reference_change_and_in_assistant_preview(engine):
    with TestClient(create_app(engine=engine, testing=True)) as client:
        headers = {"X-Session-Id": client.post("/api/sessions", json={}).json()["session_id"]}
        client.post("/api/settings", headers=headers, json={"provider": "mock"}).raise_for_status()
        initial = client.patch("/api/scenario", headers=headers, json={
            "reference_id": "364-181150-1659-302518", "club_ids": [1659],
        }).json()["current"]
        response = client.patch("/api/scenario", headers=headers, json={"reference_id": engine.default.reference_id})
        assert response.status_code == 409
        assert response.json()["compatible_club_ids"] == []
        reply = client.post("/api/assistant", headers=headers, json={"message": "Restrict the current shortlist to Ligue 1."}).json()
        assert reply["reply"]["kind"] == "clarification"
        assert "AFC Bournemouth" in reply["reply"]["message"]
        assert reply["state"]["current"] == initial
        assert reply["state"]["proposal"] is None


@pytest.mark.parametrize(("message", "reference", "candidates", "reason"), [
    ("Search only the Bundesliga, excluding the Premier League.", None, {"germany"}, None),
    ("Find players similar to Dani Parejo in La Liga, only candidates from the Premier League.", "spain", {"england"}, None),
    ("Use Dani Parejo in La Liga as the reference and limit candidates to the Bundesliga and Ligue 1.", "spain", {"germany", "france"}, None),
    ("Search all available competitions except Serie A and Ligue 1.", None, {"spain", "england", "germany"}, None),
    ("Consider every available competition for Parejo's candidates, apart from Serie A and Ligue 1. Use all available leagues except those two in the preview.",
     None, {"spain", "england", "germany"}, None),
    ("Do not include the Premier League.", None, {"spain", "france", "germany", "italy"}, None),
    ("Do not restrict the shortlist to the Bundesliga.", None, None, "competition_scope"),
    ("Find similar players to Dani Parejo in the Premier League.", None, None, "competition_scope"),
    ("Search only Bundesliga and exclude Bundesliga.", None, None, "competition_scope"),
    ("Limit candidates to the Bundesliga 2018/19.", None, None, "historical_scope"),
    ("Find Dani Parejo in La Liga.", None, None, None),
])
def test_competition_scope_interpretation(engine, message, reference, candidates, reason):
    intent = interpret_scope(message, engine.scopes, engine.scopes)
    assert intent.reference == reference
    assert (set(intent.candidates) if intent.candidates is not None else None) == candidates
    assert intent.reason == reason


def test_qualified_player_lookup_keeps_the_club_and_season(engine):
    player = engine.resolve("L. Cook from Bournemouth", "england", 181150)["player"]
    assert player["spell_id"] == "364-181150-1659-302518"
    assert player["team_name"] == "AFC Bournemouth"
    assert engine.resolve("L. Cook from Liverpool", "england", 181150)["status"] == "missing"
    with pytest.raises(ValueError, match="Season does not belong"):
        engine.resolve("L. Cook from Bournemouth", "france", 181150)


def test_pooling_the_selected_leagues_preserves_the_active_scope(engine):
    current = engine.patch(engine.default, ScenarioPatch(candidate_scopes=["spain", "england", "germany"]))
    user = "Preview pooled percentile normalisation for the leagues we have selected."
    proposal = Call("pool", "set_recruitment_scenario", {
        "normalisation": "pooled", "candidate_scopes": ["spain", "england", "germany", "italy"],
    })
    intent = interpret_scope(user, engine.scopes, engine.candidate_scopes(current))
    args = validated_user_constraints(user, proposal, {}, current, intent)
    patched = engine.patch(current, ScenarioPatch.model_validate(args))
    assert patched.normalisation == "pooled"
    assert patched.candidate_scopes == current.candidate_scopes


@pytest.mark.parametrize(("question", "tool", "arguments"), (
    ("Preview two times Progression, and let me decide whether to apply it.",
     "simulate_recruitment_strategy", {"group": "Progression", "factor": 2}),
    ("Read only. Explain which competitions this historical workspace supports.",
     "get_data_quality_information", {}),
))
def test_live_failure_replays_stay_within_the_same_budget(engine, monkeypatch, question, tool, arguments):
    import httpx2
    from openai import OpenAI

    for key, value in {
        "FRI_ENABLE_OPENAI": "true", "OPENAI_API_KEY": "fixture-key",
        "FRI_OPENAI_MODEL": "fixture-model", "FRI_OPENAI_LIMIT_MODE": "application",
        "FRI_OPENAI_BUDGET_USD": "0.90", "FRI_OPENAI_MAX_REQUESTS": "48",
        "FRI_OPENAI_MAX_INPUT_TOKENS": "24000", "FRI_OPENAI_MAX_OUTPUT_TOKENS": "600",
        "FRI_OPENAI_INPUT_USD_PER_MILLION": "0.75", "FRI_OPENAI_OUTPUT_USD_PER_MILLION": "4.50",
    }.items():
        monkeypatch.setenv(key, value)
    current = engine.patch(engine.default, ScenarioPatch(candidate_scopes=["spain", "france", "germany", "italy"]))
    workspace = Workspace.create(current)
    workspace.change(engine.default, "Demonstration")
    workspace.change(current, "Confirmed assistant proposal")
    for _ in range(3):
        workspace.add_chat("user", "Review the eligible competition cohorts under the current criteria. " * 10)
        workspace.add_chat("assistant", "Candidate scopes and weights are in the evidence from the active scenario. " * 10)
    session = Session(workspace, Settings(provider="openai", model="fixture-model"))
    requests = []

    def handle(request):
        requests.append(json.loads(request.content))
        output = [{
            "type": "function_call", "id": "fc_test", "call_id": "call_test",
            "name": tool, "arguments": json.dumps(arguments), "status": "completed",
        }] if len(requests) == 1 else [{
            "type": "message", "id": "msg_test", "role": "assistant", "status": "completed",
            "content": [{"type": "output_text", "annotations": [],
                         "text": '{"kind":"answer","evidence_ids":["E1"],"reason":null}'}],
        }]
        return httpx2.Response(200, json={
            "id": "resp_test", "object": "response", "model": "fixture-model",
            "created_at": 1, "status": "completed", "output": output,
            "usage": {"input_tokens": 100, "output_tokens": 20, "total_tokens": 120},
        })

    client = OpenAI(api_key="fixture-key", max_retries=0,
                    http_client=httpx2.Client(transport=httpx2.MockTransport(handle)))

    def factory(settings, usage, messages, tools, schema, *_):
        return OpenAITurn(settings, usage, messages, tools, schema, client=client, budget=Budget())

    result = run_turn(engine, session, question, factory)
    assert result["kind"] == "answer"
    assert session.workspace.current.scenario == current
    assert len(requests) == result["usage"]["provider_requests"] == 2
    tool_payload = json.loads(requests[1]["input"][-1]["output"])["data"]
    full_evidence = result["evidence"][0]["data"]
    if tool == "simulate_recruitment_strategy":
        assert session.workspace.proposal["scenario"].strategy == "Custom"
        assert tool_payload["comparison"]["entered"] == full_evidence["comparison"]["entered"]
        assert len(tool_payload["results"]["candidates"]) == 3
        assert len(full_evidence["comparison"]["rows"]) > 3
    else:
        assert all("clubs" not in row for row in tool_payload["coverage"])
        assert all("clubs" in row for row in full_evidence["coverage"])


@pytest.mark.parametrize("query", ("Dani Parejo", "Sergio Ramos", "Messi"))
@pytest.mark.parametrize("minimum", (600, 900, 1200))
@pytest.mark.parametrize("normalisation", ("within_competition", "pooled"))
@pytest.mark.parametrize("scopes", (
    ["spain"], ["england"], ["germany"], ["france", "italy"],
    ["spain", "england", "france", "germany", "italy"],
))
def test_independent_ranking_and_contribution_reconciliation(engine, query, minimum, normalisation, scopes):
    profile = engine.search(query, scope="spain")["players"][0]
    reference = engine.profiles[profile["spell_id"]]
    group = reference["position_group"]
    scenario = ScenarioPatch(reference_id=profile["spell_id"], candidate_scopes=scopes,
                             cohort_minimum=minimum, normalisation=normalisation)
    active = engine.patch(None, scenario)
    result = engine.results(active)
    features = available_features(group)
    weights = strategies(group)[ORIGINAL if group == "MID" else "Balanced"]
    populations = {}
    for row in engine.profiles.values():
        if (row["scope"] in {*scopes, "spain"} and row["position_group"] == group
                and row["minutes"] >= minimum
                and all(row[name] is not None and isfinite(row[name]) for name in features)):
            key = row["scope"] if normalisation == "within_competition" else "pooled"
            populations.setdefault(key, []).append(row)

    percentiles = {}
    for population in populations.values():
        ordered_values = {name: sorted(row[name] for row in population) for name in features}
        for row in population:
            percentiles[row["spell_id"]] = {
                name: (bisect_left(values, row[name]) + bisect_right(values, row[name]) + 1) * 50 / len(values)
                for name, values in ordered_values.items()
            }
    ref_ranks = percentiles[reference["spell_id"]]
    contributions = {}
    ranked = []
    for key, ranks in percentiles.items():
        row = engine.profiles[key]
        if (row["scope"] in scopes and row["player_id"] != reference["player_id"]
                and row["team_id"] != reference["team_id"] and row["minutes"] >= 900
                and row["age"] is not None and 16 <= row["age"] <= 23):
            contributions[key] = {name: weights.get(name, 0) * (ranks[name] - ref_ranks[name]) ** 2 for name in features}
            score = 100 - sqrt(fsum(contributions[key].values()))
            ranked.append((-score, row["player_id"], row["team_id"], key))
    ranked.sort()
    assert result["cohort_size"] == len(percentiles)
    assert result["eligible_count"] == len(ranked)
    assert [row["spell_id"] for row in result["candidates"]] == [row[-1] for row in ranked[:10]]
    for row, expected in zip(result["candidates"], ranked):
        assert row["similarity"] == pytest.approx(-expected[0], abs=1e-10)
    if ranked:
        key = ranked[0][-1]
        comparison = engine.compare(active, key)
        assert {metric["feature"]: metric["contribution"] for metric in comparison["metrics"]} == pytest.approx(contributions[key], abs=1e-10)
