"""Run one approved V1.3 corpus and audit provider requests without storing credentials."""

import argparse
import json
import os
from pathlib import Path
import sys
from time import perf_counter

from dotenv import dotenv_values

import evaluate_assistant as evaluation
from football_recruitment.assistant import orchestration
from football_recruitment.assistant.providers import CLOUD_BUDGET


MODEL = "gpt-5.4-mini-2026-03-17"
GENERALISATION = "v13_openai_holdout_generalisation.json"
SETTINGS = {
    "FRI_ENABLE_OPENAI": "true",
    "FRI_OPENAI_MODEL": MODEL,
    "FRI_OPENAI_LIMIT_MODE": "application",
    "FRI_OPENAI_BUDGET_USD": "0.30",
    "FRI_OPENAI_MAX_REQUESTS": "48",
    "FRI_OPENAI_MAX_INPUT_TOKENS": "24000",
    "FRI_OPENAI_MAX_OUTPUT_TOKENS": "600",
    "FRI_OPENAI_INPUT_USD_PER_MILLION": "0.75",
    "FRI_OPENAI_OUTPUT_USD_PER_MILLION": "4.50",
    "FRI_OPENAI_TIMEOUT_SECONDS": "30",
}


def output_items(response):
    items = []
    for item in response.output:
        if item.type == "function_call":
            items.append({"type": item.type, "tool": item.name, "arguments": item.arguments})
        elif item.type == "message":
            for content in item.content:
                entry = {"type": content.type}
                if content.type == "output_text":
                    entry["text"] = content.text
                items.append(entry)
    return items


def run(args):
    evaluation.read_heldout_corpus(args.corpus)
    if (evaluation.ROOT / ".env").exists() or args.credentials.resolve().parent == evaluation.ROOT:
        raise ValueError("Run from an isolated archive extraction with credentials retained in the original workspace")
    key = dotenv_values(args.credentials, interpolate=False).get("OPENAI_API_KEY")
    if not key:
        raise ValueError("The local credential assignment is missing")
    if args.results.exists() or args.audit.exists():
        raise ValueError("Use new paths for results and audit")
    args.audit.parent.mkdir(parents=True, exist_ok=True)
    os.environ.update(SETTINGS)
    if args.corpus.name == GENERALISATION:
        totals = CLOUD_BUDGET.totals()
        if not totals or totals["requests"] == 0:
            raise ValueError("Run the two prespecified replays before the generalisation corpus")
        # The approved supplemental run has its own request headroom on the same spending ledger.
        os.environ["FRI_OPENAI_MAX_REQUESTS"] = str(totals["requests"] + 24)
    os.environ["OPENAI_API_KEY"] = key
    native_turn = orchestration.OpenAITurn
    native_run_turn = evaluation.run_turn
    turn_number = 0

    with args.audit.open("x", encoding="utf-8", newline="\n") as stream:
        def append(record):
            stream.write(json.dumps({"turn": turn_number, **record}, ensure_ascii=False) + "\n")
            stream.flush()

        def audited_turn(*args, **kwargs):
            turn = native_turn(*args, **kwargs)
            request = turn.client.responses.create
            request_number = 0

            def dispatch(**payload):
                nonlocal request_number
                request_number += 1
                citations = payload["text"]["format"]["schema"]["properties"]["evidence_ids"]
                entry = {
                    "event": "provider_request",
                    "request": request_number,
                    "corrective_context": any(
                        isinstance(item, dict) and item.get("role") == "developer" for item in payload["input"]
                    ),
                    "allowed_evidence_ids": citations["items"].get("enum", []),
                }
                started = perf_counter()
                try:
                    response = request(**payload)
                except Exception as exc:
                    entry["response_ms"] = round((perf_counter() - started) * 1000, 3)
                    entry["http_status"] = getattr(exc, "status_code", None)
                    entry["error_code"] = getattr(exc, "code", None)
                    entry["error_parameter"] = getattr(exc, "param", None)
                    append(entry)
                    raise
                entry["response_ms"] = round((perf_counter() - started) * 1000, 3)
                entry["status"] = response.status
                entry["model"] = response.model
                entry["service_tier"] = response.service_tier
                entry["usage"] = response.usage.model_dump() if response.usage else None
                entry["output"] = output_items(response)
                append(entry)
                return response

            turn.client.responses.create = dispatch
            return turn

        def evaluated_turn(engine, session, user, **kwargs):
            nonlocal turn_number
            turn_number += 1
            before = session.workspace.current
            usage_before = dict(session.usage)
            record = {"event": "turn_outcome", "prompt": user, "active_before": before.scenario.model_dump()}
            try:
                reply = native_run_turn(engine, session, user, **kwargs)
                record.update(kind=reply["kind"], executed=reply["trace"], evidence=reply["evidence"])
                return reply
            except Exception as exc:
                record.update(error=type(exc).__name__, executed=getattr(exc, "tool_trace", []))
                raise
            finally:
                record["active_unchanged_before_confirmation"] = before == session.workspace.current
                record["usage"] = {key: session.usage[key] - usage_before[key] for key in usage_before}
                append(record)

        orchestration.OpenAITurn = audited_turn
        evaluation.run_turn = evaluated_turn
        sys.argv = [
            "evaluate_assistant", "--provider", "openai", "--model", MODEL,
            "--v13-heldout", "--allow-paid", "--corpus", str(args.corpus), "--output", str(args.results),
        ]
        append({"event": "run_start", "corpus": args.corpus.name, "ledger": CLOUD_BUDGET.totals(),
                "spending_cap_usd": SETTINGS["FRI_OPENAI_BUDGET_USD"],
                "request_cap": int(os.environ["FRI_OPENAI_MAX_REQUESTS"])})
        try:
            return evaluation.main()
        finally:
            append({"event": "run_end", "ledger": CLOUD_BUDGET.totals()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--credentials", type=Path, required=True)
    parser.add_argument("--corpus", type=Path, required=True)
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--allow-paid", action="store_true", required=True)
    return run(parser.parse_args())


if __name__ == "__main__":
    sys.exit(main())
