"""Create a release archive from explicit V1.1 source and licensed-data allowlists."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from football_recruitment.dynamic import DEFAULT_SOURCE, DEFAULT_OUTPUT, verify

DOCS = ("source-acceptance", "playing-time", "metrics", "similarity", "recruitment-case-study",
        "power-bi-automation", "pre-release-audit", "v1-release-validation", "release-notes", "roadmap",
        "advanced-analytics-ai", "v1.1-technical-audit", "v1.1-dynamic-recruitment", "v1.1-acceptance",
        "v1.1-release-notes", "v1.1-final-validation")
SCRIPTS = ("generate_powerbi.py", "generate_dynamic_powerbi.py", "validate_powerbi.py",
           "check_powerbi_desktop.ps1", "check_dynamic_desktop.ps1", "dynamic_acceptance_cases.py", "measure_dynamic_ui.ps1",
           "prepare_v11_review.py")
SCREENSHOTS = ("recruitment-overview.png", "player-profile.png", "player-comparison.png",
               "talent-identification.png", "methodology-data-quality.png")


def public_document(name, path):
    text = path.read_text(encoding="utf-8-sig")
    if name == "docs/source-acceptance.md":
        # Publish only the accepted research source, excluding the private source-selection audit.
        _, accepted = text.split("## Accepted source card\n", 1)
        text = "# Accepted data source\n\nThe historical project uses Wyscout public soccer match event data, Spanish La Liga 2017/18.\n\n## Accepted source card\n" + accepted
    elif name == "docs/power-bi-automation.md":
        text = text.split("\n## Portfolio release readiness\n", 1)[0].rstrip() + "\n"
    return (text.rstrip() + "\n").encode("utf-8")


def build(output, acceptance, ui_timings, standalone):
    baseline = verify(DEFAULT_SOURCE)
    dynamic = verify(DEFAULT_OUTPUT, "dynamic_manifest.json")
    if dynamic["source_run_id"] != baseline["run_id"]:
        raise ValueError("Dynamic and baseline provenance do not agree")
    files = {"README.md", "LICENSE", "DATA_ATTRIBUTION.md", "pyproject.toml", "requirements.txt",
             "requirements-powerbi.txt", "CHANGELOG.md", "docs/sqlite-schema.sql", "run.ps1", "run_dynamic.ps1", ".gitignore", ".gitattributes"}
    files.update(f"docs/{name}.md" for name in DOCS)
    files.update(f"scripts/{name}" for name in SCRIPTS)
    tracked = subprocess.check_output(["git", "ls-files"], cwd=ROOT, text=True).splitlines()
    files.update(name for name in tracked if name.startswith(("src/football_recruitment/", "tests/", "config/", "dashboards/powerbi/"))
                 and not name.endswith("/expressions.tmdl"))
    files.update(f"dashboards/screenshots/{name}" for name in SCREENSHOTS)
    files.update(f"dashboards/exports/{name}" for name in ("Recruitment.pbix", "Recruitment.pdf", "dashboard-preview.png", *(f"pdf-page-{i}.png" for i in range(1, 6))))
    files.update(f"dashboards/screenshots/v1.1/{name}" for name in SCREENSHOTS)
    files.update(f"dashboards/exports/v1.1/{name}" for name in ("Recruitment.pbix", "Recruitment.pdf", *(f"pdf-page-{i}.png" for i in range(1, 6))))
    for folder, manifest, name in ((DEFAULT_SOURCE, baseline, "analysis_manifest.json"), (DEFAULT_OUTPUT, dynamic, "dynamic_manifest.json")):
        files.update((folder / item).relative_to(ROOT).as_posix() for item in (name, *manifest["exports_sha256"]))
    # The placeholder is replaced after extraction; no personal or host-specific path is shipped.
    portable = 'expression DataFolder = "SELECT_LOCAL_EXPORT_FOLDER" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n'
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for name in sorted(files):
            path = ROOT / name
            if not path.is_file() or not path.resolve().is_relative_to(ROOT):
                raise ValueError(f"Missing or unsafe review file: {name}")
            if name == "requirements.txt":
                archive.writestr(name, "# Python 3.12+ standard library; no mandatory packages.\n")
            elif name in ("docs/source-acceptance.md", "docs/power-bi-automation.md"):
                archive.writestr(name, public_document(name, path))
            else:
                archive.write(path, name)
        for name in ("Recruitment", "DynamicRecruitment"):
            archive.writestr(f"dashboards/powerbi/{name}/Recruitment.SemanticModel/definition/expressions.tmdl", portable)
        archive.write(acceptance, "data/review/desktop-acceptance.json")
        archive.write(ui_timings, "data/review/desktop-ui-timings.json")
        archive.write(standalone, "data/review/desktop-standalone-acceptance.json")
    with zipfile.ZipFile(output) as archive:
        if archive.testzip() is not None:
            raise ValueError("Review archive failed CRC verification")
        names = archive.namelist()
        if len(names) != len(set(names)) or len(names) != len(files) + 5:
            raise ValueError("Review archive inventory mismatch")
        forbidden = (".git/", ".venv/", "__pycache__/", ".pbi/", "data/raw/", "portfolio/interview-preparation/", "scouting.py")
        if any(term in name for term in forbidden for name in names):
            raise ValueError("Unexpected private or generated file in review archive")
        # Scan textual source/definitions. Raw source, private history and local caches are absent.
        for name in names:
            if name != "scripts/prepare_v11_review.py" and Path(name).suffix in (".md", ".py", ".ps1", ".toml", ".tmdl", ".json", ".pbip", ".pbir", ".pbism"):
                content = archive.read(name).lower()
                if any(marker in content for marker in (b"c:\\users\\", b"c:/users/", b"-----begin private key-----", b"ghp_")):
                    raise ValueError(f"Possible private path or credential in {name}")
    print(f"Verified {len(names)} files in {output} ({output.stat().st_size:,} bytes)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--acceptance", type=Path, required=True)
    parser.add_argument("--ui-timings", type=Path, required=True)
    parser.add_argument("--standalone", type=Path, required=True)
    args = parser.parse_args()
    build(args.output, args.acceptance, args.ui_timings, args.standalone)


if __name__ == "__main__":
    main()
