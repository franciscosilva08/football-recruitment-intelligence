"""Replay V1.3 assistant tool fixtures against the verified five-league catalog."""

import argparse
from copy import deepcopy
from itertools import count
import json
from pathlib import Path

from evaluate_assistant import ROOT, evidence_matches, normalized_weights_match

from football_recruitment.assistant.contracts import ScenarioPatch, Settings
from football_recruitment.assistant.engine import RecruitmentEngine
from football_recruitment.assistant.orchestration import run_turn
from football_recruitment.assistant.providers import Call, ProviderError, Reply
from football_recruitment.assistant.state import Session, Workspace
from football_recruitment.dynamic import canonical_json
from football_recruitment.multileague import DEFAULT_CATALOG

CORPUS = ROOT / "tests/v13_multileague_assistant.json"


class FixtureTurn:
    def __init__(self, fixture):
        self.batches = iter(fixture.get("calls", []))
        self.ids = count(1)
        self.evidence = []

    def step(self, feedback=()):
        self.evidence.extend(result["evidence_id"] for _, result in feedback)
        batch = next(self.batches, None)
        if batch is not None:
            return Reply(calls=[Call(str(next(self.ids)), name, args) for name, args in batch])
        return Reply(final={"kind": "answer", "reason": None, "evidence_ids": self.evidence})

    def close(self):
        pass


def assess(engine, session, fixture):
    workspace = session.workspace
    before = deepcopy((workspace.current, workspace.original, workspace.snapshots(), workspace.proposal))
    result = run_turn(
        engine, session, fixture["message"],
        factory=lambda *_: FixtureTurn(fixture),
        read_only=fixture.get("read_only", False), view=fixture.get("view", "assistant"),
    )
    after = session.workspace
    actual_calls = [[step["tool"], step["arguments"]] for step in result["trace"]]
    corrected = {step["tool"]: step["submitted_arguments"] for step in result["trace"] if "submitted_arguments" in step}
    proposal = after.proposal
    expected = fixture.get("proposal")
    weights = fixture.get("weights", {})
    checks = {
        "kind": result["kind"] == fixture["kind"],
        "arguments": actual_calls == fixture.get("executed", []),
        "argument_rewrites": corrected == fixture.get("corrected", {}),
        "evidence": all(evidence_matches(result, assertion) for assertion in fixture.get("evidence", [])),
        "before_confirmation": (after.current, after.original, after.snapshots()) == before[:3],
        "proposal": (proposal is not None) == (expected is not None) and (
            expected is None or all(getattr(proposal["scenario"], key) == value for key, value in expected.items())
        ),
        "normalized_weights": not weights or (
            proposal is not None and normalized_weights_match(engine.validate(proposal["scenario"])[1], weights)
        ),
        "provider_usage": result["usage"]["provider_requests"] == 0,
    }
    if "preserve_pending" in fixture:
        checks["preserve_pending"] = after.proposal == before[3]
        checks["proposal"] = checks["preserve_pending"]
    decision = fixture.get("decision")
    if decision and all(checks.values()):
        proposed = proposal["scenario"]
        apply = decision == "apply"
        after.decide(proposal["id"], apply)
        checks["decision"] = after.proposal is None and (
            after.current.scenario == proposed if apply else after.current == before[0]
        )
    elif decision:
        checks["decision"] = False
    return {
        "case": fixture["id"], "passed": all(checks.values()), "checks": checks,
        "kind": result["kind"], "trace": result["trace"], "usage": result["usage"],
        "elapsed_ms": result["elapsed_ms"],
    }


def evaluate(catalog, corpus):
    engine = RecruitmentEngine(catalog=catalog)
    if len(engine.coverage) != 5:
        raise ValueError("This evaluation requires the verified five-league catalog.")
    records = []
    for conversation in json.loads(corpus.read_text(encoding="utf-8"))["conversations"]:
        seed = engine.default
        if "initial" in conversation:
            initial = conversation["initial"]
            seed = engine.patch(seed, ScenarioPatch.model_validate(initial)) if initial is not None else None
        session = Session(Workspace.create(seed), Settings(provider="mock"))
        for fixture in conversation["turns"]:
            try:
                record = assess(engine, session, fixture)
            except (ProviderError, ValueError) as error:
                record = {"case": fixture["id"], "passed": False, "error": str(error)}
            records.append(record)
    return {
        "mode": "scripted tool replay", "catalog_run": engine.catalog_run,
        "passed": sum(record["passed"] for record in records), "total": len(records), "records": records,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, default=DEFAULT_CATALOG)
    parser.add_argument("--corpus", type=Path, default=CORPUS)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = evaluate(args.catalog, args.corpus)
    if args.output:
        args.output.write_text(canonical_json(result), encoding="utf-8", newline="\n")
    for record in result["records"]:
        print(f"{record['case']} | {'PASS' if record['passed'] else 'FAIL'}")
    print(f"{result['passed']}/{result['total']} scripted turns passed")
    return int(result["passed"] != result["total"])


if __name__ == "__main__":
    raise SystemExit(main())
