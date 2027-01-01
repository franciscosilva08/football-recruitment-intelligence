"""Time verified local analytics and API handlers without invoking AI providers."""

import argparse
from pathlib import Path
from statistics import median
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fastapi.testclient import TestClient

from football_recruitment.assistant.api import create_app
from football_recruitment.assistant.contracts import ScenarioPatch
from football_recruitment.assistant.engine import RecruitmentEngine
from football_recruitment.dynamic import canonical_json
from football_recruitment.multileague import DEFAULT_CATALOG, validate_catalog


def elapsed(function):
    start = perf_counter()
    value = function()
    return value, (perf_counter() - start) * 1000


def samples(function):
    times = sorted(elapsed(function)[1] for _ in range(25))
    return {"median_ms": round(median(times), 3), "p95_ms": round(times[23], 3)}


def run():
    catalog = validate_catalog(DEFAULT_CATALOG)
    measurements = {"partition_bytes": {key: data["bytes"] for key, data in catalog["scopes"].items()}}
    for label, path in (("la_liga", None), ("five_competitions", DEFAULT_CATALOG)):
        engine, load = elapsed(lambda: RecruitmentEngine(catalog=path))
        scenario = engine.default
        if path:
            scenario = engine.patch(scenario, ScenarioPatch(candidate_scopes=list(engine.scopes)))
        with TestClient(create_app(engine=engine, testing=True)) as client:
            def search_api():
                client.get("/api/players", params={"query": "Parejo"}).raise_for_status()

            measurements[label] = {
                "startup_ms": round(load, 3),
                "search": samples(lambda: engine.search("Parejo")),
                "ranking": samples(lambda: engine.results(scenario)),
                "comparison": samples(lambda: engine.compare(scenario)),
                "api_search": samples(search_api),
            }
    return measurements


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(canonical_json(run()), encoding="utf-8", newline="\n")
