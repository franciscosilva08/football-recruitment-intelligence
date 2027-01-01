"""Deterministic, evidence-rich PDF and CSV generation for local reports."""

import csv
from html import escape
from io import BytesIO, StringIO
import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import reportlab

from .engine import FEATURES, LIMITATIONS


def report_data(engine, workspace, objective, count):
    scenario = workspace.current.scenario
    results = engine.results(scenario)
    candidates = results["candidates"][:count]
    comparisons = [engine.compare(scenario, p["spell_id"]) for p in candidates]
    previous = workspace.previous()
    sensitivity = (
        engine.compare_scenarios(previous.scenario, scenario)
        if previous and previous.scenario
        else None
    )
    if sensitivity is None:
        # A clearly labeled equal-weight comparison, computed from the same cohort and filters.
        from .contracts import MetricWeight, ScenarioPatch

        equal = engine.patch(
            scenario,
            ScenarioPatch(
                weights=[
                    MetricWeight(feature=f, weight=1.0) for f in results["weights"]
                ]
            ),
        )
        sensitivity = engine.compare_scenarios(scenario, equal)
        sensitivity["label"] = (
            "Active strategy versus equal weights (same active metrics)"
        )
    else:
        sensitivity["label"] = "Previous strategy versus active strategy"
    narrative = (
        workspace.narrative
        if workspace.narrative
        and workspace.narrative["snapshot_id"] == workspace.current.id
        and workspace.narrative["scenario"] == scenario.model_dump()
        and workspace.narrative["operation"] == "generate_scouting_report"
        and workspace.narrative["reference_id"] == scenario.reference_id
        and workspace.narrative["candidate_ids"] == [p["spell_id"] for p in candidates]
        and workspace.narrative["objective"] == objective
        else None
    )
    return {
        "objective": objective,
        "scenario": scenario.model_dump(),
        "reference": results["reference"],
        "dataset": results["dataset"],
        "strategy": results["strategy"],
        "weights": results["weights"],
        "clubs": [engine.clubs[k] for k in scenario.club_ids],
        "cohort_size": results["cohort_size"],
        "eligible_count": results["eligible_count"],
        "candidates": candidates,
        "comparisons": comparisons,
        "sensitivity": sensitivity,
        "limitations": LIMITATIONS,
        "assistant_narrative": narrative,
    }


def csv_report(data):
    out = StringIO(newline="")
    columns = [
        "objective",
        "dataset",
        "season",
        "run_id",
        "reference",
        "reference_spell_id",
        "candidate_competition",
        "candidate_season",
        "candidate_competitions",
        "normalisation",
        "strategy",
        "weights_json",
        "filters_json",
        "cohort_size",
        "eligible_count",
        "rank",
        "player",
        "club",
        "spell_id",
        "age",
        "minutes",
        "similarity",
        "metric_details_json",
        "sensitivity_json",
        "limitations",
        "assistant_evidence_narrative",
    ]
    writer = csv.DictWriter(out, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    comparisons = {c["peer"]["spell_id"]: c for c in data["comparisons"]}
    for row in data["candidates"] or [None]:
        member = row or {}
        details = comparisons.get(member.get("spell_id"), {})
        sensitivity = next(
            (
                r
                for r in data["sensitivity"]["rows"]
                if r["spell_id"] == member.get("spell_id")
            ),
            {},
        )
        record = {
            "objective": data["objective"],
            "dataset": data["dataset"]["competition"],
            "season": data["dataset"]["season"],
            "run_id": data["dataset"]["run_id"],
            "reference": data["reference"]["player_name"],
            "reference_spell_id": data["reference"]["spell_id"],
            "candidate_competition": member.get("competition"),
            "candidate_season": member.get("season"),
            "candidate_competitions": ", ".join(data["dataset"]["candidate_competitions"]),
            "normalisation": data["dataset"]["normalisation"],
            "strategy": data["strategy"],
            "weights_json": json.dumps(data["weights"], ensure_ascii=False),
            "filters_json": json.dumps(data["scenario"]),
            "cohort_size": data["cohort_size"],
            "eligible_count": data["eligible_count"],
            "rank": member.get("rank"),
            "player": member.get("player_name"),
            "club": member.get("team_name"),
            "spell_id": member.get("spell_id"),
            "age": member.get("age"),
            "minutes": member.get("minutes"),
            "similarity": member.get("similarity"),
            "metric_details_json": json.dumps(
                details.get("metrics", []), ensure_ascii=False
            ),
            "sensitivity_json": json.dumps(sensitivity, ensure_ascii=False),
            "limitations": " | ".join(data["limitations"]),
            "assistant_evidence_narrative": json.dumps(
                data["assistant_narrative"], ensure_ascii=False
            )
            if data["assistant_narrative"]
            else "",
        }
        # Spreadsheet formula injection is possible even in quoted CSV fields.
        writer.writerow(
            {
                k: "'" + v
                if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@"))
                else v
                for k, v in record.items()
            }
        )
    return out.getvalue().encode("utf-8-sig")


def pdf_report(data):
    font_dir = Path(reportlab.__file__).parent / "fonts"
    pdfmetrics.registerFont(TTFont("Recruitment", str(font_dir / "Vera.ttf")))
    pdfmetrics.registerFont(TTFont("Recruitment-Bold", str(font_dir / "VeraBd.ttf")))
    styles = getSampleStyleSheet()
    body = ParagraphStyle(
        "ReportBody",
        parent=styles["BodyText"],
        fontName="Recruitment",
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#20343d"),
    )
    heading = ParagraphStyle(
        "Section",
        parent=body,
        fontName="Recruitment-Bold",
        fontSize=13,
        spaceBefore=12,
        spaceAfter=7,
    )
    title = ParagraphStyle(
        "ReportTitle",
        parent=heading,
        fontSize=22,
        leading=27,
        textColor=colors.HexColor("#087f72"),
    )
    story = []

    def p(value, style=body):
        story.append(Paragraph(escape(str(value)), style))

    def table(headers, rows, widths):
        cells = [
            [Paragraph(escape(str(v)), body) for v in header]
            for header in [headers, *rows]
        ]
        t = Table(
            cells, colWidths=[w * mm for w in widths], repeatRows=1, hAlign="LEFT"
        )
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dbece8")),
                    (
                        "ROWBACKGROUNDS",
                        (0, 1),
                        (-1, -1),
                        [colors.white, colors.HexColor("#f0f5f4")],
                    ),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(t)

    p("Football Recruitment Intelligence", title)
    p("Historical scouting report | Deterministic analytical evidence")
    p(data["objective"], heading)
    dataset, scenario, reference = data["dataset"], data["scenario"], data["reference"]
    p(f"{dataset['competition']} {dataset['season']} | Run {dataset['run_id']}")
    p("Candidate competitions: " + ", ".join(dataset["candidate_competitions"]))
    p("Percentile normalisation: " + ("Pooled cohorts" if dataset["normalisation"] == "pooled" else "Within each competition-season"))
    p(
        f"Reference: {reference['player_name']} | {reference['team_name']} | {reference['position_group']} | {reference['minutes']} min"
    )
    p(
        f"Cohort: {data['cohort_size']} spells, minimum {scenario['cohort_minimum']} min. Eligible: {data['eligible_count']}. Age {scenario['min_age']}–{scenario['max_age']}; candidate minimum {scenario['min_minutes']} min; score >= {scenario['min_score']}; clubs: {', '.join(data['clubs']) or 'All'}; reference club excluded: {scenario['exclude_reference_club']}."
    )
    p("Active weighting strategy", heading)
    p(
        data["strategy"]
        + " | "
        + ", ".join(f"{FEATURES[f]} {w:.1%}" for f, w in data["weights"].items())
    )
    p("Candidate shortlist", heading)
    if data["candidates"]:
        table(
            ["Rank", "Player / club", "Age", "Minutes", "Similarity"],
            [
                [
                    r["rank"],
                    f"{r['player_name']} / {r['team_name']} / {r['competition']} {r['season']}",
                    r["age"],
                    r["minutes"],
                    f"{r['similarity']:.2f}",
                ]
                for r in data["candidates"]
            ],
            [15, 91, 16, 24, 30],
        )
    else:
        p("No eligible candidates under the active restrictions.")
    for comparison in data["comparisons"]:
        p(f"{comparison['peer']['player_name']}: metric differences", heading)
        table(
            [
                "Metric",
                "Reference",
                "Candidate",
                "Ref pct",
                "Cand pct",
                "Weight",
                "Distance",
            ],
            [
                [
                    m["label"],
                    f"{m['reference_value']:.2f}",
                    f"{m['peer_value']:.2f}",
                    f"{m['reference_percentile']:.1f}",
                    f"{m['peer_percentile']:.1f}",
                    f"{m['weight']:.0%}",
                    f"{m['contribution']:.2f}",
                ]
                for m in comparison["metrics"]
            ],
            [48, 24, 24, 20, 20, 18, 22],
        )
    sensitivity = data["sensitivity"]
    p("Strategy sensitivity", heading)
    p(
        sensitivity["label"]
        + f"; {sensitivity['entered']} entered, {sensitivity['left']} left the displayed shortlist."
    )

    def n(value):
        return "—" if value is None else str(value)

    def score(value):
        return "—" if value is None else f"{value:.2f}"

    table(
        [
            "Player / club",
            "Before rank",
            "After rank",
            "Before score",
            "After score",
            "Status",
        ],
        [
            [
                f"{r['player_name']} / {r['team_name']}",
                n(r["before_rank"]),
                n(r["after_rank"]),
                score(r["before_score"]),
                score(r["after_score"]),
                r["status"],
            ]
            for r in sensitivity["rows"][:20]
        ],
        [62, 23, 23, 24, 24, 20],
    )
    p("Limitations and source", heading)
    for line in data["limitations"]:
        p(line)
    p(dataset["source"] + " | https://doi.org/10.6084/m9.figshare.c.4415000.v5")
    if data["assistant_narrative"]:
        narrative = data["assistant_narrative"]
        p("Assistant evidence commentary", heading)
        p(
            "Provider: "
            + narrative["provider"]
            + ". Tool-selected evidence rendered by a deterministic template for this scenario."
        )
        for line in narrative["text"].split("\n\n"):
            p(line)
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=(210 * mm, 297 * mm),
        leftMargin=17 * mm,
        rightMargin=17 * mm,
        topMargin=17 * mm,
        bottomMargin=15 * mm,
        title="Football Recruitment Intelligence — Historical scouting report",
        author="Football Recruitment Intelligence",
        invariant=1,
    )
    doc.build(story)
    return buffer.getvalue()
