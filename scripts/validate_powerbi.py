"""Validate generated PBIR/PBIP metadata against Microsoft published JSON schemas."""

import argparse
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

import jsonschema
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT7


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[1] / "dashboards/powerbi/Recruitment")
    root = parser.parse_args().project
    cache = {}

    def get(uri):
        if uri not in cache:
            try:
                with urlopen(uri, timeout=30) as response:
                    cache[uri] = json.load(response)
            except HTTPError:
                prefix = "https://developer.microsoft.com/json-schemas/"
                if not uri.startswith(prefix):
                    raise
                # The embedded schema filenames in the official repository use a hyphen.
                fallback = uri.replace(prefix, "https://raw.githubusercontent.com/microsoft/json-schemas/main/").replace("schema.embedded.json", "schema-embedded.json")
                with urlopen(fallback, timeout=30) as response:
                    cache[uri] = json.load(response)
        return cache[uri]

    registry = Registry(retrieve=lambda uri: Resource.from_contents(get(uri), default_specification=DRAFT7))
    count = 0
    errors = []
    for path in sorted(root.rglob("*")):
        if path.suffix not in (".json", ".pbip", ".pbir", ".pbism") or ".pbi" in path.parts:
            continue
        content = json.loads(path.read_text(encoding="utf-8-sig"))
        if "$schema" not in content:
            continue
        validator = jsonschema.Draft7Validator(get(content["$schema"]), registry=registry)
        errors.extend(f"{path.relative_to(root)}: {list(error.path)}: {error.message}" for error in validator.iter_errors(content))
        count += 1
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Validated {count} project definition files against published schemas.")


if __name__ == "__main__":
    main()
