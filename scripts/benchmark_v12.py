"""Measure local deterministic computation and HTTP latency without cloud calls."""

import argparse
import json
from pathlib import Path
import statistics
import sys
from time import perf_counter

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from football_recruitment.assistant.contracts import GroupAdjustment
from football_recruitment.assistant.engine import RecruitmentEngine
from football_recruitment.assistant.reports import report_data, pdf_report, csv_report
from football_recruitment.assistant.state import Workspace


def describe(values):
    ordered = sorted(values)
    return {
        "runs": len(values),
        "median_ms": round(statistics.median(values), 3),
        "p95_ms": round(ordered[min(len(ordered) - 1, int(0.95 * len(ordered)))], 3),
        "max_ms": round(max(values), 3),
    }


def measure(action, runs):
    times = []
    for _ in range(runs):
        start = perf_counter()
        action()
        times.append((perf_counter() - start) * 1000)
    return describe(times)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--http",
        action="store_true",
        help="Measure the running local server at port 8000",
    )
    parser.add_argument(
        "--samples", type=Path, help="Write representative PDF and CSV reports"
    )
    args = parser.parse_args()
    start = perf_counter()
    engine = RecruitmentEngine()
    timings = {"snapshot_load_ms": round((perf_counter() - start) * 1000, 3)}
    before = engine.default
    after = engine.adjust(
        before, GroupAdjustment(group="Defensive contribution", factor=2)
    )
    workspace = Workspace.create(before)
    workspace.change(after, "Double defensive contribution")
    timings["ranking"] = measure(lambda: engine.results(before), 100)
    timings["custom_ranking"] = measure(lambda: engine.results(after), 100)
    timings["scenario_comparison"] = measure(
        lambda: engine.compare_scenarios(before, after), 100
    )
    data = report_data(
        engine, workspace, "Historical midfield recruitment: defensive emphasis", 3
    )
    timings["report_pdf"] = measure(lambda: pdf_report(data), 10)
    timings["report_csv"] = measure(lambda: csv_report(data), 10)
    if args.samples:
        args.samples.mkdir(parents=True, exist_ok=True)
        (args.samples / "sample-scouting-report.pdf").write_bytes(pdf_report(data))
        (args.samples / "sample-scouting-report.csv").write_bytes(csv_report(data))
    if args.http:
        with httpx.Client(
            base_url="http://127.0.0.1:8000", trust_env=False, timeout=10
        ) as client:
            response = client.post("/api/sessions", json={})
            response.raise_for_status()
            client.headers["X-Session-Id"] = response.json()["session_id"]
            client.post("/api/demo", json={}).raise_for_status()
            backend = []

            def request():
                response = client.get("/api/state")
                response.raise_for_status()
                backend.append(float(response.headers["Server-Timing"].split("=")[-1]))

            timings["http_state_roundtrip"] = measure(request, 50)
            timings["http_state_server"] = describe(backend)
            client.post("/api/settings", json={"provider": "mock"}).raise_for_status()

            def mock():
                client.post(
                    "/api/assistant", json={"message": "Explain the limitations"}
                ).raise_for_status()

            timings["http_mock_end_to_end"] = measure(mock, 5)
    result = {
        "dataset": engine.dataset(),
        "measurements": timings,
        "scope": "Single Windows computer, loopback HTTP, no browser paint or paid-provider latency. Mock is scripted.",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(timings, indent=2))


if __name__ == "__main__":
    main()
