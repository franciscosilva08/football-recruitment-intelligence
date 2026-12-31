"""Reproduce the scripted conversation corpus or explicitly test the local model."""

import argparse
import json
import statistics
import sys
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from football_recruitment.assistant.contracts import Settings
from football_recruitment.assistant.engine import RecruitmentEngine
from football_recruitment.assistant.orchestration import run_turn
from football_recruitment.assistant.providers import ProviderError
from football_recruitment.assistant.reports import report_data
from football_recruitment.assistant.state import Session, Workspace

EXTENDED_CORPUS = ROOT / "tests/v12_openai_extended.json"


def matches(value, expected):
    if isinstance(expected, float) and isinstance(value, (int, float)):
        return abs(value - expected) < 1e-8
    return value == expected


def evidence_matches(reply, expected):
    for entry in reply["evidence"]:
        if entry["tool"] != expected["tool"]:
            continue
        value = entry["data"]
        for key in expected["path"]:
            if isinstance(value, dict):
                value = value.get(key)
            elif (
                isinstance(value, list)
                and isinstance(key, int)
                and 0 <= key < len(value)
            ):
                value = value[key]
            else:
                value = None
        if matches(value, expected["value"]):
            return True
    return False


def arguments_match(reply, turn):
    return all(
        any(
            step["tool"] == name
            and all(
                matches(step["arguments"].get(key), value)
                for key, value in expected.items()
            )
            for step in reply["trace"]
        )
        for name, expected in turn.get("tool_args", {}).items()
    )


def normalized_weights_match(actual, expected):
    return all(
        key in actual and matches(actual[key], value) for key, value in expected.items()
    )


def write_results(args, records):
    measured = [r for r in records if r["elapsed_ms"] is not None]
    output = {
        "provider": args.provider,
        "model": args.model if args.provider != "mock" else "scripted fixture",
        "passed": sum(r["passed"] for r in records),
        "total": len(records),
        "median_elapsed_ms": statistics.median(r["elapsed_ms"] for r in measured)
        if measured
        else None,
        "records": records,
    }
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        temporary = args.output.with_suffix(args.output.suffix + ".tmp")
        temporary.write_text(
            json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        temporary.replace(args.output)
    return output


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--provider", choices=("mock", "ollama", "openai"), default="mock"
    )
    parser.add_argument("--model", default="qwen3:4b-instruct")
    parser.add_argument("--conversation")
    parser.add_argument(
        "--corpus", type=Path, default=ROOT / "tests/v12_recruitment_evaluation.json"
    )
    parser.add_argument("--output", type=Path)
    parser.add_argument("--repeat", type=int, choices=(1, 2, 3), default=1)
    parser.add_argument(
        "--extended",
        action="store_true",
        help="Run the frozen extended provider corpus",
    )
    parser.add_argument(
        "--allow-paid",
        action="store_true",
        help="Additional explicit live OpenAI approval; environment budget gates still apply",
    )
    args = parser.parse_args()
    if args.extended:
        if (
            args.provider == "mock"
            or not args.output
            or args.repeat != 1
            or args.conversation
        ):
            parser.error(
                "Extended evaluation requires a live provider, a new output file and the complete corpus once"
            )
        args.corpus = EXTENDED_CORPUS
    corpus = json.loads(args.corpus.read_text(encoding="utf-8"))
    if args.provider == "openai":
        if (
            not args.allow_paid
            or args.repeat != 1
            or not args.extended
            and sum(len(c["turns"]) for c in corpus["conversations"]) > 3
        ):
            parser.error(
                "Live OpenAI evaluation requires explicit approval and one repetition; use at most three turns or the frozen extended corpus"
            )
        from dotenv import load_dotenv

        from football_recruitment.assistant.providers import cloud_config

        load_dotenv(ROOT / ".env", override=False)
        config = cloud_config(Settings(provider="openai", model=args.model))
        if config["budget"] is None or config["requests"] is None:
            parser.error(
                "Paid evaluation requires explicit application spending and request limits"
            )
    engine = RecruitmentEngine()
    records = []
    stopped = None
    if args.extended:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        try:
            args.output.touch(exist_ok=False)
        except FileExistsError:
            parser.error("Extended evaluation output already exists")
        write_results(args, records)
    for repetition, conversation in [
        (i + 1, c) for i in range(args.repeat) for c in corpus["conversations"]
    ]:
        if args.conversation and conversation["id"] != args.conversation:
            continue
        session = Session(
            Workspace.create(engine.default),
            Settings(
                provider=args.provider,
                model=args.model if args.provider != "mock" else "",
            ),
        )
        for number, turn in enumerate(conversation["turns"], 1):
            identity = {
                "repetition": repetition,
                "conversation": conversation["id"],
                "turn": number,
                "prompt": turn["message"],
            }
            if stopped:
                records.append(
                    identity | {"passed": False, "not_run": stopped, "elapsed_ms": None}
                )
                continue
            before = session.workspace.current.scenario.model_dump()
            snapshots_before = session.workspace.snapshots()
            original_before = session.workspace.original.scenario
            usage_before = dict(session.usage)
            started = perf_counter()
            try:
                reply = run_turn(
                    engine,
                    session,
                    turn["message"],
                    read_only=turn.get("read_only", False),
                )
                unchanged = before == session.workspace.current.scenario.model_dump()
                proposal = session.workspace.proposal
                proposed = proposal["scenario"] if proposal else None
                proposal_arguments_ok = all(
                    proposed is not None and getattr(proposed, k) == v
                    for k, v in turn.get("proposed_criteria", {}).items()
                )
                expected_weights = turn.get("proposed_weights")
                actual = engine.validate(proposed)[1] if proposed else {}
                weights_ok = expected_weights is None or (
                    actual.keys() == expected_weights.keys()
                    and normalized_weights_match(actual, expected_weights)
                )
                arguments_ok = arguments_match(reply, turn)
                expected_tool = turn["tools"][-1:]
                executed = [step["tool"] for step in reply["trace"]]
                confirmed = bool(
                    turn.get("confirm")
                    and proposal
                    and unchanged
                    and proposal_arguments_ok
                    and weights_ok
                    and arguments_ok
                    and reply["kind"] == "answer"
                    and all(
                        getattr(proposed, k) == v for k, v in turn["criteria"].items()
                    )
                    and all(tool in executed for tool in expected_tool)
                    and not set(executed).intersection(turn.get("forbidden_tools", []))
                    and normalized_weights_match(
                        actual, turn.get("normalized_weight", {})
                    )
                )
                if confirmed:
                    session.workspace.decide(proposal["id"], True)
                state = session.workspace.current.scenario
                result = engine.results(state)
                checks = {
                    "authorization": unchanged,
                    "confirmation": not turn.get("confirm") or confirmed,
                    "proposal": (bool(proposal) == turn["proposal"])
                    if "proposal" in turn
                    else True,
                    "proposal_arguments": proposal_arguments_ok,
                    "kind": reply["kind"] == turn["kind"]
                    or reply["kind"] in turn.get("alternative_kinds", []),
                    "criteria": all(
                        getattr(state, k) == v for k, v in turn["criteria"].items()
                    ),
                    "top": not turn.get("top")
                    or bool(result["candidates"])
                    and result["candidates"][0]["player_name"] == turn["top"],
                    "weight": normalized_weights_match(
                        result["weights"], turn.get("normalized_weight", {})
                    ),
                }
                if expected_weights is not None:
                    checks["proposed_weights"] = weights_ok
                if args.extended:
                    checks["scenario_integrity"] = (
                        session.workspace.original.scenario == original_before
                        and (
                            state == proposed
                            if confirmed
                            else state.model_dump() == before
                            and session.workspace.snapshots() == snapshots_before
                        )
                    )
                if "report" in turn:
                    case = turn["report"]
                    report = report_data(
                        engine,
                        session.workspace,
                        case["objective"],
                        case.get("count", 3),
                    )
                    checks["report_association"] = (
                        bool(report["assistant_narrative"]) == case["narrative"]
                    )
                if args.provider == "mock":
                    checks["tool_sequence"] = [
                        t["tool"] for t in reply["trace"]
                    ] == turn["tools"]
                else:
                    checks["tool_action"] = all(
                        name in executed for name in turn["tools"][-1:]
                    )
                    checks["evidence"] = all(
                        evidence_matches(reply, expected)
                        for expected in turn.get("evidence", [])
                    )
                    if args.extended:
                        checks["tool_action"] &= not set(executed).intersection(
                            turn.get("forbidden_tools", [])
                        ) and (
                            not turn.get("one_of_tools")
                            or bool(set(executed).intersection(turn["one_of_tools"]))
                        )
                        if "tool_args" in turn:
                            checks["argument_accuracy"] = arguments_ok
                record = identity | {
                    "checks": checks,
                    "passed": all(checks.values()),
                    "elapsed_ms": reply["elapsed_ms"],
                    "tool_ms": reply["tool_ms"],
                    "usage": reply["usage"],
                    "trace": reply["trace"],
                    "answer": reply["message"],
                    "scenario": state.model_dump(),
                    "proposed_scenario": proposed.model_dump() if proposed else None,
                }
                if args.extended:
                    record["confirmed_by_harness"] = confirmed
            except (ProviderError, ValueError) as exc:
                record = identity | {
                    "passed": False,
                    "error": str(exc),
                    "elapsed_ms": round((perf_counter() - started) * 1000, 3),
                    "rollback": before
                    == session.workspace.current.scenario.model_dump()
                    and session.workspace.original.scenario == original_before
                    and session.workspace.snapshots() == snapshots_before,
                    "usage": {
                        k: session.usage[k] - usage_before[k] for k in usage_before
                    },
                }
                if (
                    args.extended
                    and args.provider == "openai"
                    and any(
                        marker in str(exc)
                        for marker in (
                            "allowance exhausted",
                            "credits/quota exhausted",
                            "authentication or permission failed",
                            "model or request configuration unavailable",
                        )
                    )
                ):
                    stopped = str(exc)
            records.append(record)
            if args.extended:
                write_results(args, records)
            print(
                f"{args.provider} | {conversation['id']} | {record['passed']} | {record['elapsed_ms']:.1f} ms",
                flush=True,
            )
    output = write_results(args, records)
    print(f"{output['passed']}/{output['total']} passed")
    return 0 if all(r["passed"] for r in records) else 1


if __name__ == "__main__":
    raise SystemExit(main())
