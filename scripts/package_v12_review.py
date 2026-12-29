"""Create a sanitized review ZIP from the verified published V1.1 archive."""

import argparse
import hashlib
import json
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
BASE_SHA256 = "4415f6ac527ad739d73f4d08745e0481458aa87b287a12fe74618997767d36f4"
BASE = ROOT / "data/releases/football-recruitment-intelligence-v1.1.0.zip"
OUTPUT = (
    ROOT / "data/releases/football-recruitment-intelligence-v1.2-reliability-review.zip"
)
REQUIRED = {
    "web/dist/index.html",
    "docs/v1.2/final-review.md",
    "docs/v1.2/security.md",
    "docs/v1.2/samples/sample-scouting-report.pdf",
    "docs/v1.2/samples/sample-scouting-report.csv",
    "dashboards/powerbi/DynamicRecruitment/Recruitment.pbip",
    "dashboards/exports/v1.1/Recruitment.pbix",
    "dashboards/exports/v1.1/Recruitment.pdf",
    "data/processed/wyscout-spain-2017-18/analysis_manifest.json",
    "data/processed/wyscout-spain-2017-18-dynamic/dynamic_manifest.json",
    "dashboards/screenshots/v1.2/07-assistant-ollama.png",
    "dashboards/screenshots/v1.2/08-proposal-preview.png",
    "dashboards/screenshots/v1.2/09-proposal-rejected.png",
    "dashboards/screenshots/v1.2/10-proposal-applied.png",
    "docs/v1.2/correction-report.md",
    "docs/v1.2/heldout-evaluation.json",
    "docs/v1.2/reliability-checkpoint.md",
    "docs/v1.2/reliability-untouched-results.json",
    "docs/v1.2/reliability-round2-results.json",
}
FINAL_REQUIRED = {
    "docs/v1.2/extended-provider-evaluation.md",
    "docs/v1.2/extended-openai-results.json",
    "docs/v1.2/extended-ollama-results.json",
    "docs/v1.2/openai-interview-demo.md",
    "docs/v1.2/github-release-notes.md",
    "docs/v1.2/release-candidate-validation.md",
    "docs/v1.2/samples/openai-demo-scouting-report.pdf",
    "docs/v1.2/samples/openai-demo-scouting-report.csv",
    "dashboards/screenshots/v1.2/11-openai-shortlist.png",
    "dashboards/screenshots/v1.2/12-openai-rank-explanation.png",
    "dashboards/screenshots/v1.2/13-openai-proposal-preview.png",
    "dashboards/screenshots/v1.2/14-openai-confirmed-comparison.png",
    "dashboards/screenshots/v1.2/15-openai-scouting-report.png",
    "tests/v12_openai_extended.json",
    "web/tests/openai-demo.spec.ts",
}


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def inputs(final=False):
    exact = (
        ".env.example",
        ".gitignore",
        "README.md",
        "CHANGELOG.md",
        "DATA_ATTRIBUTION.md",
        "pyproject.toml",
        "requirements-v1.2.txt",
        "run_v12.ps1",
        "docs/roadmap.md",
        "docs/advanced-analytics-ai.md",
        "scripts/evaluate_assistant.py",
        "scripts/benchmark_v12.py",
        "scripts/package_v12_review.py",
        "tests/test_v12_assistant.py",
        "tests/v12_recruitment_evaluation.json",
        "tests/v12_local_evaluation.json",
        "tests/v12_heldout_evaluation.json",
        "tests/v12_openai_acceptance.json",
        "tests/v12_openai_extended.json",
        "tests/v12_reliability_untouched.json",
        "tests/v12_reliability_untouched_round2.json",
        "web/package.json",
        "web/package-lock.json",
        "web/tsconfig.json",
        "web/vite.config.ts",
        "web/index.html",
        "web/playwright.config.ts",
    )
    files = [ROOT / name for name in exact]
    if not final:
        files.append(ROOT / "portfolio/v1.2/portfolio-materials.md")
    for folder, suffixes in (
        ("src/football_recruitment/assistant", {".py"}),
        ("web/src", {".ts", ".tsx", ".css"}),
        ("web/tests", {".ts"}),
        ("web/dist", {".html", ".js", ".css"}),
        ("docs/v1.2", {".md", ".json", ".pdf", ".csv"}),
        ("dashboards/screenshots/v1.2", {".png"}),
    ):
        files.extend(
            p
            for p in (ROOT / folder).rglob("*")
            if p.is_file() and p.suffix in suffixes
        )
    for path in files:
        if not path.is_file() or not path.resolve().is_relative_to(ROOT.resolve()):
            raise ValueError(f"Missing or invalid review input: {path.name}")
    return {p.relative_to(ROOT).as_posix(): p.read_bytes() for p in files}


def validate_name(name):
    path = PurePosixPath(name)
    forbidden = {
        ".git",
        ".venv",
        ".venv-v12",
        "node_modules",
        "__pycache__",
        ".pbi",
        ".pytest_cache",
        ".env",
        "raw",
    }
    if (
        path.is_absolute()
        or "\\" in name
        or ":" in name
        or ".." in path.parts
        or set(path.parts) & forbidden
        or path.suffix in {".sqlite", ".sqlite3", ".db", ".pyc"}
        or any(
            part.startswith(".env.") and part != ".env.example" for part in path.parts
        )
    ):
        raise ValueError("Unsafe archive member")


def check_inventory(names, final=False):
    required = (
        REQUIRED | FINAL_REQUIRED
        if final
        else REQUIRED | {"portfolio/v1.2/portfolio-materials.md"}
    )
    if (
        not required <= set(names)
        or final
        and any(name.startswith("portfolio/v1.2/") for name in names)
        or len(
            [name for name in names if name.startswith("dashboards/screenshots/v1.2/")]
        )
        < 7
    ):
        raise ValueError("Required review deliverable is absent")


def build(base, output, final=False):
    if sha256(base.read_bytes()) != BASE_SHA256:
        raise ValueError(
            "Published V1.1 archive hash does not match the recorded release"
        )
    with zipfile.ZipFile(base) as archive:
        if archive.testzip() is not None or len(archive.namelist()) != len(
            set(archive.namelist())
        ):
            raise ValueError("Invalid V1.1 archive")
        files = {
            name: archive.read(name)
            for name in archive.namelist()
            if not name.endswith("/")
        }
    files.update(inputs(final))
    for name in files:
        validate_name(name)
    check_inventory(files, final)
    manifest = {
        "published_v11_base_sha256": BASE_SHA256,
        "files": {
            name: {"bytes": len(content), "sha256": sha256(content)}
            for name, content in sorted(files.items())
        },
    }
    files["REVIEW-MANIFEST.json"] = (
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    ).encode("utf-8")
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(
        output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
    ) as archive:
        for name, content in sorted(files.items()):
            archive.writestr(name, content)
    verify(output, final)
    print(f"{len(files)} verified archive entries; {output.stat().st_size:,} bytes")
    print("SHA-256 " + sha256(output.read_bytes()))


def verify(output, final=False):
    with zipfile.ZipFile(output) as archive:
        names = archive.namelist()
        if archive.testzip() is not None or len(names) != len(set(names)):
            raise ValueError("Invalid archive")
        manifest = json.loads(archive.read("REVIEW-MANIFEST.json"))
        if manifest.get("published_v11_base_sha256") != BASE_SHA256:
            raise ValueError("Unexpected baseline archive provenance")
        check_inventory(names, final)
        if set(names) != (set(manifest["files"]) | {"REVIEW-MANIFEST.json"}):
            raise ValueError("Archive inventory mismatch")
        for name, expected in manifest["files"].items():
            validate_name(name)
            content = archive.read(name)
            if (
                len(content) != expected["bytes"]
                or sha256(content) != expected["sha256"]
            ):
                raise ValueError(f"Archive hash mismatch: {name}")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", type=Path, default=BASE)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--verify-only", action="store_true")
    parser.add_argument(
        "--final",
        action="store_true",
        help="Require the live evaluation and demonstration deliverables",
    )
    args = parser.parse_args()
    if args.verify_only:
        manifest = verify(args.output, args.final)
        print(f"Verified {len(manifest['files'])} file hashes")
    else:
        build(args.base, args.output, args.final)
