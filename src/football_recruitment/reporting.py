"""Generate deterministic Power BI-ready CSVs and an historical screening report."""

import csv
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile

from .similarity import analyse, spell_id

ANALYSIS_VERSION = "1.1"


def query(connection: sqlite3.Connection, sql: str) -> list[dict]:
    cursor = connection.execute(sql)
    columns = [column[0] for column in cursor.description]
    return [dict(zip(columns, row)) for row in cursor]


def write_csv(path: Path, rows: list[dict], columns: list[str] | None = None) -> None:
    if columns is None:
        columns = list(rows[0])
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def generate_outputs(database: Path, destination: Path, config: dict, metadata: dict) -> dict:
    """Export all tables only after the comparison and report have been computed."""
    with sqlite3.connect(database) as connection:
        season = query(connection, "SELECT * FROM player_season_stats ORDER BY team_id,player_id")
        team_ids = {row[0] for row in connection.execute("SELECT team_id FROM team")}
        result = analyse(season, config["analysis"], team_ids)
        player_matches = query(connection, "SELECT m.competition_id,m.season_id,s.* FROM player_match_stats s JOIN match m USING(match_id) ORDER BY match_id,team_id,player_id")
        issues = query(connection, "SELECT * FROM exposure_issue ORDER BY match_id,team_id,detail")
        # Historical age is already present in Profiles; the report needs no birth dates.
        players = query(connection, "SELECT player_id,name,position_group,preferred_foot,metadata_available FROM player ORDER BY player_id")
        teams = query(connection, "SELECT * FROM team ORDER BY team_id")
        matches = query(connection, "SELECT * FROM match ORDER BY match_id")
    identity = {"methodology_version": ANALYSIS_VERSION, "competition": config["competition"], "analysis": config["analysis"],
                "source_sha256": [file["sha256"] for file in metadata["files"]]}
    run_id = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()[:20]
    for row in season + player_matches:
        row["spell_id"] = spell_id(row)
    summary = result["summary"] | {"run_id": run_id, "config": config["analysis"],
        "competition": config["competition"], "source_sha256": identity["source_sha256"], "methodology_version": ANALYSIS_VERSION}
    for name in ("comparisons", "contributions", "shortlist", "sensitivity", "sensitivity_ranks"):
        for row in result[name]:
            row["run_id"] = run_id
    quality_rows = [{"metric": key,"value": value if isinstance(value, (int,float,str)) else json.dumps(value,ensure_ascii=False),"run_id":run_id}
        for key,value in metadata["quality"].items()]
    benchmark = next(row for row in result["comparisons"] if row["benchmark"])
    run_rows = [{"run_id": run_id, "competition": config["competition"]["name"],
        "season": config["competition"]["season"], "benchmark_spell_id": summary["benchmark_spell_id"],
        "benchmark_name": benchmark["player_name"], "benchmark_team": benchmark["team_name"],
        "cohort_size": summary["cohort_size"], "candidate_count": summary["candidate_count"],
        "minimum_minutes": summary["minimum_minutes"], "minimum_age":config["analysis"]["minimum_age"],
        "maximum_age":config["analysis"]["maximum_age"], "position_group":config["analysis"]["position_group"],
        "methodology_version": ANALYSIS_VERSION}]
    destination.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        stage = Path(temp)
        for filename, rows, columns in (
            ("player_season_stats", season, None), ("player_match_stats", player_matches, None),
            ("players", players, None), ("teams", teams, None), ("matches", matches, None),
            ("analysis_run", run_rows, None),
            ("comparisons", result["comparisons"], None), ("contributions", result["contributions"], None),
            ("shortlist", result["shortlist"], list(result["comparisons"][0])),
            ("sensitivity_summary", result["sensitivity"], None),
            ("sensitivity_ranks", result["sensitivity_ranks"], ["scenario","spell_id","baseline_rank","alternative_rank","rank_shift","run_id"]),
            ("exposure_issues", issues, ["match_id","team_id","reason","detail"]), ("quality", quality_rows, None),
        ):
            write_csv(stage / f"{filename}.csv", rows, columns)
        lines = ["# Historical recruitment screening", "",
            f"{config['competition']['name']} {config['competition']['season']} | Run `{run_id}`", "",
            f"Reference: {benchmark['player_name']} ({benchmark['team_name']}); {benchmark['minutes']} valid nominal minutes.",
            f"Reference population: {summary['cohort_size']} {config['analysis']['position_group']} player/club spells. Eligible candidates: {summary['candidate_count']}.",
            "The screening examines measured statistical resemblance for further video review. It does not evaluate current transfer availability or future potential.", "",
            "| Rank | Player | Club | Age | Minutes | Similarity |", "| ---: | --- | --- | ---: | ---: | ---: |"]
        lines += [f"| {r['rank']} | {r['player_name']} | {r['team_name']} | {r['age']} | {r['minutes']} | {r['similarity']:.2f} |" for r in result["shortlist"]]
        lines += ["", "## Method and limitations", "",
            f"Weighted Euclidean distance on cohort percentiles. Candidate age and club filters are applied after scaling. Scores describe a broad nominal position profile. The progressive pass metric is a coordinate-based proxy; team style and possession are not adjusted. {metadata['quality']['team_matches_quarantined']} team-matches were quarantined in this snapshot. Consult the quality and contribution CSVs for the actual run.", "",
            "| Feature | Normalized weight |", "| --- | ---: |"]
        lines += [f"| {feature} | {weight:.2%} |" for feature,weight in summary["weights"].items()]
        lines += ["", "## Sensitivity", "", "| Scenario | Candidate count | Top-k overlap | Max rank change |", "| --- | ---: | ---: | ---: |"]
        lines += [f"| {r['scenario']} | {r['candidate_count']} | {r['top_k_overlap']} / {r['baseline_top_k_count']} | {r['max_absolute_rank_shift']} |" for r in result["sensitivity"]]
        lines += ["", "Data: Wyscout public soccer match event dataset, Pappalardo and Massucco (2019), [Figshare collection v5](https://doi.org/10.6084/m9.figshare.c.4415000.v5), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Transformed and analysed by the project author. References: [Scientific Data](https://doi.org/10.1038/s41597-019-0247-7), [PlayeRank](https://doi.org/10.1145/3343172).", ""]
        (stage / "recruitment_report.md").write_text("\n".join(lines), encoding="utf-8")
        summary["exports_sha256"] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(stage.iterdir())}
        (stage / "analysis_manifest.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
        for path in sorted(stage.iterdir(), key=lambda p: p.name == "analysis_manifest.json"):
            path.replace(destination / path.name)
    return summary
