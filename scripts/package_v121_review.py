"""Assemble the V1.2.1 offline review from the verified published V1.2.0 ZIP."""

import argparse
import json
import zipfile
from pathlib import Path

from package_v12_review import ROOT, inputs, sha256, validate_name, verify

RELEASES = ROOT / "data/releases"
BASE = RELEASES / "football-recruitment-intelligence-v1.2.0.zip"
BASE_HASH = "028d9e4f8f5e01a699b23f9cf672329320adbee7fb492ee0f9a5c3596cbb5dcd"
OUTPUT = RELEASES / "football-recruitment-intelligence-v1.2.1-technical-review.zip"
REQUIRED = {
    *(
        f"docs/v1.2.1/{name}.md"
        for name in (
            "ux-redesign",
            "validation",
            "github-release-notes",
            "scouting-experience",
        )
    ),
    *(
        f"dashboards/screenshots/v1.2.1/{name}.png"
        for name in (
            "01-v120-recruitment-desktop",
            "02-home-desktop",
            "03-home-mobile",
            "04-assistant-proposal-desktop",
            "05-recruitment-desktop",
            "06-assistant-mobile",
            "07-assistant-evidence-desktop",
            "contextual-ranking-1280x720",
            "contextual-assistant-390x844",
            "recruitment-priorities-1440x900",
            "similarity-breakdown-1440x900",
            *(
                f"{page}-{viewport}"
                for page in ("home", "assistant", "assistant-evidence")
                for viewport in ("1920x1080", "1280x720", "390x844")
            ),
        )
    ),
    "scripts/package_v121_review.py",
    "web/src/AssistantView.tsx",
    "web/src/RecruitmentMetrics.tsx",
    "web/tests/recruitment-experience.spec.ts",
    "web/tests/viewport-layout.spec.ts",
    "web/tests/contextual-scouting.spec.ts",
}


def verify_review(path):
    manifest = verify(path, final=True)
    if (
        manifest.get("published_v120_archive_sha256") != BASE_HASH
        or not REQUIRED <= manifest["files"].keys()
    ):
        raise ValueError("Invalid V1.2.1 provenance or missing review deliverables")
    return manifest


def build(path):
    if sha256(BASE.read_bytes()) != BASE_HASH:
        raise ValueError("Published V1.2.0 archive hash mismatch")
    manifest = verify(BASE, final=True)
    with zipfile.ZipFile(BASE) as archive:
        files = {
            name: archive.read(name)
            for name in manifest["files"]
            if not name.startswith("web/dist/")
        }
    files.update(inputs(final=True))
    for name in REQUIRED - files.keys():
        files[name] = (ROOT / name).read_bytes()
    for name in files:
        validate_name(name)
    manifest["published_v120_archive_sha256"] = BASE_HASH
    manifest["files"] = {
        name: {"bytes": len(body), "sha256": sha256(body)}
        for name, body in sorted(files.items())
    }
    files["REVIEW-MANIFEST.json"] = (
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    ).encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    with zipfile.ZipFile(
        temporary, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
    ) as archive:
        for name, body in sorted(files.items()):
            archive.writestr(name, body)
    verify_review(temporary)
    temporary.replace(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    if not args.verify_only:
        build(args.output)
    manifest = verify_review(args.output)
    print(f"{len(manifest['files'])} verified file hashes")
    print(f"SHA-256 {sha256(args.output.read_bytes())}")
