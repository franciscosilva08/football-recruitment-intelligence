"""Build and verify a local technical review archive using explicit inputs."""

import argparse
import json
from pathlib import Path
import re
import zipfile

from package_v12_review import ROOT, sha256, validate_name
from package_v121_review import OUTPUT as PREVIOUS, verify_review

DEFAULT = ROOT / "data/releases/football-recruitment-intelligence-v1.3-approval-candidate.zip"
CATALOG = "data/processed/v1.3/"
LOCAL_CATALOG = CATALOG + "catalog.sqlite"
MANIFEST = "REVIEW-MANIFEST.json"
PORTFOLIO_DRAFT = "docs/v1.3/portfolio-draft.md"
PUBLIC_REQUIRED = {"docs/v1.3/github-release-notes.md", "docs/v1.3/recruitment-examples.md", "DATA_ATTRIBUTION.md"}
REQUIRED = {
    "run_v13.ps1", "config/wyscout-domestic.toml", "docs/v1.3/progress.md",
    "docs/v1.3/technical-reference.md", "docs/v1.3/source-acceptance.md",
    "docs/v1.3/performance.json", "docs/v1.3/validation.md",
    "docs/v1.3/independent-review-corrections.md", "docs/v1.3/v1.4-provider-migration.md",
    "docs/v1.3/scripted-assistant-results.json", "tests/v13_multileague_assistant.json",
    "tests/v13_openai_heldout.json", "scripts/evaluate_multileague_assistant.py",
    "docs/v1.3/openai-heldout-review.md", "docs/v1.3/openai-heldout-results.json",
    "docs/v1.3/openai-heldout-provider-audit.jsonl",
    "docs/v1.3/assistant-reliability.md", "docs/v1.3/reliability-live-validation-plan.md",
    "docs/v1.3/reliability-scripted-multileague.json", "docs/v1.3/reliability-scripted-historical.json",
    "docs/v1.3/live-gate-2-review.md", "docs/v1.3/live-gate-plan.md",
    "docs/v1.3/live-gate-2-repeat-results.json", "docs/v1.3/live-gate-2-repeat-provider-audit.jsonl",
    "docs/v1.3/live-gate-2-independent-results.json", "docs/v1.3/live-gate-2-independent-provider-audit.jsonl",
    "docs/v1.3/live-gate-3-freeze.md", "docs/v1.3/live-gate-3-review.md", "docs/v1.3/release-approval.md",
    *(f"docs/v1.3/live-gate-3-{case}-{record}" for case in ("original", "independent", "generalisation")
      for record in ("results.json", "provider-audit.jsonl")),
    "scripts/audit_v13_live.py", "tests/v13_openai_holdout_generalisation.json",
    "tests/v13_openai_holdout_independent.json", "tests/test_assistant_reliability.py",
    "src/football_recruitment/multileague.py", "tests/test_multileague.py", "web/tests/multileague.spec.ts",
    "web/dist/index.html", LOCAL_CATALOG,
    CATALOG + "catalog_manifest.json", CATALOG + "player_profiles.csv",
    "dashboards/screenshots/v1.3/multi-league-recruitment.png",
    "dashboards/screenshots/v1.3/eligibility-by-competition.png",
    "dashboards/screenshots/v1.3/club-scope-confirmation.png",
    "dashboards/screenshots/v1.3/home-390x844.png",
}
CREDENTIAL = re.compile(rb"\b(?:sk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{30,}|gh[pousr]_[A-Za-z0-9]{30,})\b")


def validate_member(name, content):
    if name != LOCAL_CATALOG:
        validate_name(name)
    if CREDENTIAL.search(content):
        raise ValueError(f"Possible credential in {name}")
    if any(path.encode() in content for path in (str(Path.home()), Path.home().as_posix())):
        raise ValueError(f"Unportable project path in {name}")


def verify(path, *, public=False):
    with zipfile.ZipFile(path) as archive:
        manifest = json.loads(archive.read(MANIFEST))
        entries = manifest["files"]
        required = REQUIRED | (PUBLIC_REQUIRED if public else {PORTFOLIO_DRAFT})
        if not required <= set(entries) or set(archive.namelist()) != {*entries, MANIFEST}:
            raise ValueError("Missing or unexpected archive content")
        if public and PORTFOLIO_DRAFT in entries:
            raise ValueError("Portfolio draft must stay local")
        if len(archive.namelist()) != len(entries) + 1 or archive.testzip() is not None:
            raise ValueError("Duplicate or corrupt member")
        for name, metadata in entries.items():
            body = archive.read(name)
            validate_member(name, body)
            if metadata != {"bytes": len(body), "sha256": sha256(body)}:
                raise ValueError(f"Archive member hash mismatch: {name}")
        export_manifest = json.loads(archive.read(CATALOG + "catalog_manifest.json"))
        for name, expected in export_manifest["exports"].items():
            if sha256(archive.read(CATALOG + name)) != expected:
                raise ValueError(f"Analytical export mismatch: {name}")
    return len(entries)


def build(output, previous, *, public=False):
    baseline = verify_review(previous)
    with zipfile.ZipFile(previous) as archive:
        files = {name: archive.read(name) for name in baseline["files"] if not name.startswith("web/dist/")}
    exact = [
        ".env.example", ".gitattributes", ".gitignore", "README.md", "CHANGELOG.md", "DATA_ATTRIBUTION.md",
        "docs/roadmap.md", "docs/v1.2/user-guide.md", "run_v13.ps1", "pyproject.toml",
        "web/package.json", "web/package-lock.json", "web/index.html", "web/playwright.config.ts",
        "config/wyscout-domestic.toml", "scripts/benchmark_v13.py",
        "scripts/benchmark_v12.py", "scripts/package_v121_review.py", "tests/test_v12_assistant.py",
        "scripts/package_v13_review.py", "scripts/evaluate_assistant.py", "scripts/evaluate_multileague_assistant.py",
        "scripts/audit_v13_live.py", "tests/v13_openai_holdout_generalisation.json",
        "tests/test_multileague.py", "tests/test_assistant_reliability.py",
        "tests/v13_openai_holdout_independent.json", LOCAL_CATALOG, CATALOG + "catalog_manifest.json",
        CATALOG + "player_profiles.csv", "tests/v13_multileague_assistant.json", "tests/v13_openai_heldout.json",
    ]
    paths = [ROOT / name for name in exact]
    for folder, suffixes in (
        ("src/football_recruitment", {".py"}), ("web/src", {".ts", ".tsx", ".css"}),
        ("web/tests", {".ts"}), ("web/dist", {".js", ".css", ".html"}),
        ("docs/v1.3", {".json", ".jsonl", ".md"}),
        ("dashboards/screenshots/v1.3", {".png"}),
        ("dashboards/screenshots/v1.3.1", {".png"}),
    ):
        paths.extend(p for p in (ROOT / folder).rglob("*") if p.is_file() and p.suffix in suffixes and ".pbi" not in p.parts)
    for path in paths:
        name = path.relative_to(ROOT).as_posix()
        files[name] = path.read_bytes()
    if public:
        files.pop(PORTFOLIO_DRAFT, None)
    manifest = {
        "previous_review_sha256": sha256(previous.read_bytes()),
        "files": {name: {"bytes": len(body), "sha256": sha256(body)} for name, body in sorted(files.items())},
    }
    files[MANIFEST] = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(".tmp")
    with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for name, body in sorted(files.items()):
            archive.writestr(zipfile.ZipInfo(name), body, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
    count = verify(temporary, public=public)
    temporary.replace(output)
    checksum = sha256(output.read_bytes())
    output.with_suffix(".sha256").write_text(f"{checksum}  {output.name}\n", encoding="ascii", newline="\n")
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous", type=Path, default=PREVIOUS)
    parser.add_argument("--output", type=Path, default=DEFAULT)
    parser.add_argument("--verify-only", action="store_true")
    parser.add_argument("--public", action="store_true", help="Require publication materials and omit the local portfolio draft")
    args = parser.parse_args()
    count = verify(args.output, public=args.public) if args.verify_only else build(args.output, args.previous, public=args.public)
    print(f"{count} files verified; SHA-256 {sha256(args.output.read_bytes())}")
