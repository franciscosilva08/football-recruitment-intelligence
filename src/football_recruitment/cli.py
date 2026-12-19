"""Command-line entry point for source acquisition and ingestion."""

import argparse
import json
from pathlib import Path
import tomllib

from .ingestion import FILES, acquire
from .warehouse import build_database
from .reporting import generate_outputs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("config/wyscout-spain.toml"))
    parser.add_argument("--offline", action="store_true", help="Require verified local source archives")
    args = parser.parse_args()
    with args.config.open("rb") as stream:
        config = tomllib.load(stream)
    raw_dir = Path(config["paths"]["raw"])
    database = Path(config["paths"]["database"])
    files = [acquire(source, raw_dir, args.offline) for source in FILES]
    metadata = build_database(database, raw_dir, config["competition"], files, config["competition"].get("age_reference_date"))
    manifest_path = database.with_suffix(".manifest.json")
    manifest_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(metadata["quality"], indent=2))
    print(f"Validated database: {database}\nManifest: {manifest_path}")
    if "analysis" in config:
        summary = generate_outputs(database, Path(config["paths"]["exports"]), config, metadata)
        print(f"Screening run {summary['run_id']}: {summary['cohort_size']} reference spells, {summary['candidate_count']} candidates")


if __name__ == "__main__":
    main()
