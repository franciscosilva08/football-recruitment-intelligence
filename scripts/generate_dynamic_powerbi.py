"""Generate the native dynamic recruitment report and semantic model."""

import argparse
import csv
import json
import hashlib
import shutil
from pathlib import Path
import sys

import generate_powerbi as base

sys.path.insert(0, str(base.ROOT / "src"))
from football_recruitment.dynamic import AUTO_PEER, AUTO_PEER_LABEL, DEFAULT_OUTPUT, ORIGINAL, POSITION_DEFAULT, verify

PROJECT = base.ROOT / "dashboards/powerbi/DynamicRecruitment"
TABLES = {k: v for k, v in base.TABLES.items() if k in
          ("Profiles", "MatchStats", "Players", "Clubs", "Matches", "AnalysisRun", "Quality", "ExposureIssues")}
TABLES.update(ReferenceSpells="spell_selectors", PeerSpells="peer_selectors", PairScores="pair_scores",
              Cohorts="cohorts", FeatureValues="feature_values", Weights="weights", Features="features",
              Strategies="strategies", Alternatives="strategies", CohortMinimum="cohort_minimum",
              AgeMinimum="age_minimum", AgeMaximum="age_maximum", CandidateMinimum="candidate_minimum",
              ScoreMinimum="score_minimum", TopCount="top_count", ClubPolicy="club_policy", CandidateClubs="teams")
RELATIONSHIPS = [("Profiles", "player_id", "Players", "player_id"), ("Profiles", "team_id", "Clubs", "team_id"),
                 ("MatchStats", "spell_id", "Profiles", "spell_id"), ("MatchStats", "match_id", "Matches", "match_id"),
                 ("PairScores", "candidate_spell_id", "Profiles", "spell_id")]
TEXT = {"scenario_key", "cohort_key", "strategy_key", "reference_spell_id", "candidate_spell_id", "selector_label",
        "feature_label", "strategy", "policy"}


def dtype(table, column):
    if column in TEXT:
        return "string", "type text", None
    if column == "weight":
        return "double", "type number", "0%"
    return base.dtype(table, column)


def model_measures():
    legacy = base.model_measures()
    result = {table: legacy.get(table, {}) for table in TABLES}
    # Use one measure home for the dynamic interaction contract.
    result["AnalysisRun"] = {"Competition season": legacy["AnalysisRun"]["Competition season"]}
    m = result["PairScores"]

    def add(name, expression, fmt=None):
        m[name] = (expression, fmt)

    add("Reference key", "IF(ISFILTERED(ReferenceSpells), SELECTEDVALUE(ReferenceSpells[Spell ID]), SELECTEDVALUE(AnalysisRun[Benchmark spell id]))")
    for name, field in (("Reference player id", "Player id"), ("Reference team id", "Team id"), ("Reference position", "Position"),
                        ("Reference name", "Player"), ("Reference club", "Club"), ("Reference minutes", "Minutes")):
        add(name, f"VAR k = [Reference key] RETURN LOOKUPVALUE(ReferenceSpells[{field}], ReferenceSpells[Spell ID], k)")
    for name, table, column, default in (("Selected cohort minimum", "CohortMinimum", "Minimum", 900),
                                         ("Selected minimum age", "AgeMinimum", "Minimum", 16),
                                         ("Selected maximum age", "AgeMaximum", "Maximum", 23),
                                         ("Selected candidate minimum", "CandidateMinimum", "Minimum", 900),
                                         ("Selected minimum score", "ScoreMinimum", "Minimum", 0),
                                         ("Selected top count", "TopCount", "Count", 10),
                                         ("Selected club policy", "ClubPolicy", "Policy", '"Exclude reference club"')):
        add(name, f"SELECTEDVALUE('{table}'[{column}], {default})")
    add("Selected strategy", f'VAR selected = SELECTEDVALUE(Strategies[Strategy], "{POSITION_DEFAULT}") RETURN IF(selected = "{POSITION_DEFAULT}", IF([Reference position] = "MID", "{ORIGINAL}", "Balanced"), selected)')
    add("Cohort identifier", '[Reference position] & "|" & FORMAT([Selected cohort minimum],"0")')
    add("Strategy identifier", '[Reference position] & "|" & [Selected strategy]')
    add("Scenario identifier", '[Cohort identifier] & "|" & [Selected strategy]')
    add("Cohort size", "VAR k = [Cohort identifier] RETURN LOOKUPVALUE(Cohorts[Cohort size], Cohorts[Cohort key], k)", "0")
    add("Incomplete profiles", "VAR k = [Cohort identifier] RETURN LOOKUPVALUE(Cohorts[Incomplete spells], Cohorts[Cohort key], k)", "0")
    add("Valid scenario", "VAR r = [Reference key] VAR s = [Scenario identifier] RETURN IF(NOT ISBLANK(r), CALCULATE(COUNTROWS(PairScores), REMOVEFILTERS(Profiles), PairScores[Reference spell id] = r, PairScores[Scenario key] = s) > 0, FALSE())")
    # All restrictions below operate on already scaled pairs. Variables are defined outside CALCULATE.
    variables = ('VAR r = [Reference key] VAR s = [Scenario identifier] VAR person = [Reference player id] '
                 'VAR club = [Reference team id] VAR lo = [Selected minimum age] VAR hi = [Selected maximum age] '
                 'VAR mins = [Selected candidate minimum] VAR threshold = [Selected minimum score] '
                 'VAR allowClub = [Selected club policy] = "Include reference club" ')
    filters = ('REMOVEFILTERS(Profiles), PairScores[Reference spell id] = r, PairScores[Scenario key] = s, '
               'PairScores[Candidate player id] <> person, PairScores[Candidate age] >= lo, PairScores[Candidate age] <= hi, '
               'PairScores[Candidate minutes] >= mins, PairScores[Similarity] >= threshold, '
               'FILTER(ALL(PairScores[Candidate team id]), allowClub || PairScores[Candidate team id] <> club), '
               'KEEPFILTERS(TREATAS(VALUES(CandidateClubs[Team id]), PairScores[Candidate team id]))')
    add("Eligible candidates", variables + f"RETURN IF(lo <= hi, COALESCE(CALCULATE(COUNTROWS(PairScores), {filters}), 0), 0)", "0")
    add("Scenario status", 'SWITCH(TRUE(), ISBLANK([Reference key]), "Select one reference spell", NOT [Valid scenario], "Unavailable reference / cohort / strategy", [Selected minimum age] > [Selected maximum age], "Invalid age range", [Eligible candidates] = 0, "No eligible candidates", "Ready")')
    add("Active reference", '[Reference name] & " | " & [Reference club]')
    add("Active scenario", '[Reference position] & " | " & [Selected strategy] & " | " & FORMAT([Selected cohort minimum],"0") & " cohort min"')
    add("Active eligibility criteria", 'FORMAT([Selected minimum age],"0") & "-" & FORMAT([Selected maximum age],"0") & " yrs | >=" & FORMAT([Selected candidate minimum],"0") & " min | >=" & FORMAT([Selected minimum score],"0") & " score | " & [Selected club policy]')
    add("Active criteria", '[Active eligibility criteria] & " | top " & FORMAT([Selected top count],"0")')
    add("Active clubs", 'VAR n = COUNTROWS(VALUES(CandidateClubs[Team id])) VAR total = COUNTROWS(ALL(CandidateClubs)) RETURN SWITCH(TRUE(), n = total, "All clubs (reference-club policy applies)", n <= 3, CONCATENATEX(VALUES(CandidateClubs[Name]), CandidateClubs[Name], ", ", CandidateClubs[Name], ASC), FORMAT(n,"0") & " clubs selected (see club selector)")')
    add("Pair score", 'VAR r = [Reference key] VAR s = [Scenario identifier] RETURN IF(HASONEVALUE(Profiles[Spell ID]), CALCULATE(SELECTEDVALUE(PairScores[Similarity]), PairScores[Reference spell id] = r, PairScores[Scenario key] = s))', "0.00")
    add("Candidate rank", variables + f'VAR k = SELECTEDVALUE(Profiles[Spell ID]) VAR ord = CALCULATE(SELECTEDVALUE(PairScores[Pair order]), {filters}, PairScores[Candidate spell id] = k) RETURN IF(NOT ISBLANK(k) && NOT ISBLANK(ord) && lo <= hi, CALCULATE(COUNTROWS(PairScores), {filters}, PairScores[Pair order] <= ord))', "0")
    add("Displayed rank", 'VAR n = [Candidate rank] RETURN IF(NOT ISBLANK(n) && n <= [Selected top count], n)', "0")
    add("Displayed score", 'IF(NOT ISBLANK([Displayed rank]), [Pair score])', "0.00")
    add("Eligible score", 'IF(NOT ISBLANK([Candidate rank]), [Pair score])', "0.00")
    add("Historical age", 'SELECTEDVALUE(Profiles[Age])', "0")
    add("Tooltip spell ID", 'SELECTEDVALUE(Profiles[Spell ID])')
    add("Show eligible", 'IF(NOT ISBLANK([Candidate rank]), 1, 0)', "0")
    add("Eligible age count", variables + f'RETURN IF(lo <= hi, CALCULATE(COUNTROWS(PairScores), {filters.replace("REMOVEFILTERS(Profiles), ", "") }))', "0")
    add("Show candidate", 'IF(NOT ISBLANK([Displayed rank]), 1, 0)', "0")
    add("Best eligible key", variables + f'VAR eligible = CALCULATETABLE(SELECTCOLUMNS(PairScores, "Spell", PairScores[Candidate spell id], "Order", PairScores[Pair order]), {filters}) RETURN IF(lo <= hi, MINX(TOPN(1, eligible, [Order], ASC), [Spell]))')
    add("Peer key", f'VAR k = IF(ISFILTERED(PeerSpells), SELECTEDVALUE(PeerSpells[Spell ID]), "{AUTO_PEER}") RETURN IF(k = "{AUTO_PEER}", [Best eligible key], k)')
    for name, field in (("Peer name", "Player"), ("Peer club", "Club"), ("Peer age", "Age"), ("Peer minutes", "Minutes"), ("Peer position", "Position")):
        add(name, f"VAR k = [Peer key] RETURN LOOKUPVALUE(PeerSpells[{field}], PeerSpells[Spell ID], k)", "0" if name in ("Peer age", "Peer minutes") else None)
    add("Peer score", 'VAR r = [Reference key] VAR s = [Scenario identifier] VAR k = [Peer key] RETURN CALCULATE(SELECTEDVALUE(PairScores[Similarity]), REMOVEFILTERS(Profiles), PairScores[Reference spell id] = r, PairScores[Scenario key] = s, PairScores[Candidate spell id] = k)', "0.00")
    add("Peer rank", variables + f'VAR k = [Peer key] VAR ord = CALCULATE(SELECTEDVALUE(PairScores[Pair order]), {filters}, PairScores[Candidate spell id] = k) RETURN IF(NOT ISBLANK(ord) && lo <= hi, CALCULATE(COUNTROWS(PairScores), {filters}, PairScores[Pair order] <= ord))', "0")
    add("Peer eligibility", 'SWITCH(TRUE(), ISBLANK([Peer key]), "Select a player spell", ISBLANK([Peer score]), "Outside active comparison cohort", ISBLANK([Peer rank]), "Comparable | fails recruitment criteria", "Eligible")')
    add("Active peer", '[Peer name] & " | " & [Peer club]')
    add("Feature weight", 'VAR s = [Strategy identifier] VAR f = SELECTEDVALUE(Features[Feature]) RETURN CALCULATE(SELECTEDVALUE(Weights[Weight]), Weights[Strategy key] = s, Weights[Feature] = f)', "0%")
    # Both spells must be in the same complete-case cohort. When the metric has
    # an active weight, membership in FeatureValues is sufficient; avoid looking
    # up the large pair fact repeatedly for every metric cell.
    add("Comparison available", 'VAR r = [Reference key] VAR k = [Peer key] VAR c = [Cohort identifier] RETURN NOT ISBLANK(r) && NOT ISBLANK(k) && CALCULATE(COUNTROWS(FeatureValues), FeatureValues[Cohort key] = c, FeatureValues[Spell ID] = r) > 0 && CALCULATE(COUNTROWS(FeatureValues), FeatureValues[Cohort key] = c, FeatureValues[Spell ID] = k) > 0')
    for player, key in (("Reference", "Reference key"), ("Peer", "Peer key")):
        for name, field in (("value", "Value"), ("percentile", "Percentile")):
            add(f"{player} {name}", f'VAR k = [{key}] VAR c = [Cohort identifier] VAR f = SELECTEDVALUE(Features[Feature]) RETURN IF(NOT ISBLANK([Feature weight]) && [Comparison available], CALCULATE(SELECTEDVALUE(FeatureValues[{field}]), FeatureValues[Cohort key] = c, FeatureValues[Spell ID] = k, FeatureValues[Feature] = f))', "0.00")
    add("Percentile gap", 'VAR peer = [Peer percentile] VAR reference = [Reference percentile] RETURN IF(NOT ISBLANK(peer) && NOT ISBLANK(reference), peer - reference)', "0.00")
    add("Distance contribution", 'VAR gap = [Percentile gap] VAR w = [Feature weight] RETURN IF(NOT ISBLANK(gap), w * gap * gap)', "0.00")
    add("Alternate score", 'VAR r = [Reference key] VAR k = [Peer key] VAR s = [Cohort identifier] & "|" & SELECTEDVALUE(Alternatives[Strategy]) RETURN CALCULATE(SELECTEDVALUE(PairScores[Similarity]), REMOVEFILTERS(Profiles), PairScores[Reference spell id] = r, PairScores[Scenario key] = s, PairScores[Candidate spell id] = k)', "0.00")
    alt_variables = variables.replace('VAR s = [Scenario identifier]', 'VAR s = [Cohort identifier] & "|" & SELECTEDVALUE(Alternatives[Strategy])')
    add("Alternate rank", alt_variables + f'VAR k = [Peer key] VAR ord = CALCULATE(SELECTEDVALUE(PairScores[Pair order]), {filters}, PairScores[Candidate spell id] = k) RETURN IF(NOT ISBLANK(ord) && lo <= hi, CALCULATE(COUNTROWS(PairScores), {filters}, PairScores[Pair order] <= ord))', "0")
    return result


def m(name, display=None):
    return base.measure("PairScores", name, display)


def filter_positive(name):
    field = m(name)["field"]
    expression = {"Measure": {"Expression": {"SourceRef": {"Source": "p"}}, "Property": name}}
    return {"filters": [{"name": hashlib.sha1(name.encode()).hexdigest()[:20], "field": field,
                         "type": "Advanced", "howCreated": "User", "filter": {"Version": 2,
                         "From": [{"Name": "p", "Entity": "PairScores", "Type": 0}],
                         "Where": [{"Condition": {"Comparison": {"ComparisonKind": 1,
                             "Left": expression, "Right": base.literal(0)["expr"]}}}]}}]}


def selection_filter(table, field, value):
    expression = base.filter_values(table, field, [value])["filters"][0]["filter"]
    if type(value) is int:
        expression["Where"][0]["Condition"]["In"]["Values"] = [[{"Literal": {"Value": f"{value}L"}}]]
    return {"filter": expression}


class DynamicPage(base.Page):
    def __init__(self, path, name, heading, subtitle, defaults):
        super().__init__(path, name, heading, subtitle)
        self.defaults = defaults

    def control(self, x, y, w, table, field, title, single=True, hidden=False, search=False):
        objects = {"data": [base.props(mode="Dropdown")], "header": [base.props(show=True, text=title)],
                   "selection": [base.props(singleSelect=single)], "general": [base.props(outlineColor="#D0D9D5")]}
        if search:
            objects["general"][0]["properties"]["selfFilterEnabled"] = base.literal(True)
        if table in self.defaults and (table != "ReferenceSpells" or field == "selector_label"):
            objects["general"][0]["properties"]["filter"] = selection_filter(table, field, self.defaults[table])
        self.visual("slicer", x, y, w, 74, {"Values": [base.col(table, field)]}, objects=objects,
                    sync_group=table + field, hidden=hidden)

    def card(self, x, y, w, h, field):
        name = field["nativeQueryRef"]
        font = 14 if name in {"Recruitment criteria", "Candidate clubs"} else (15 if name in {"Reference", "Scenario", "Status", "Selected player", "Candidate", "Eligibility"} else 22)
        self.visual("card", x, y, w, h, {"Fields": [field]}, name,
                    objects={"labels": [base.props(fontSize=font, displayUnits=0)],
                             "categoryLabels": [base.props(show=False)]},
                    container={"padding": [base.props(top=4, bottom=4, left=8, right=8)]})

    def cards(self, x, y, w, h, *fields):
        width = (w - 10 * (len(fields) - 1)) / len(fields)
        for index, field in enumerate(fields):
            self.card(x + index * (width + 10), y, width, h, field)

    def controls(self, full=False, peer=False, talent=False):
        self.control(24, 106, 570, "ReferenceSpells", "selector_label", "Reference spell (search)", search=True)
        self.control(606, 106, 220, "ReferenceSpells", "position_group", "Reference position", False)
        self.control(838, 106, 320, "Strategies", "strategy", "Weighting preset")
        self.control(1170, 106, 246, "CohortMinimum", "minimum", "Cohort minimum minutes")
        controls = [("AgeMinimum", "minimum", "Min age", 120), ("AgeMaximum", "maximum", "Max age", 120),
                    ("CandidateMinimum", "minimum", "Candidate min", 170), ("ScoreMinimum", "minimum", "Min score", 130),
                    ("TopCount", "count", "Top count", 125), ("ClubPolicy", "policy", "Reference club", 245),
                    ("CandidateClubs", "name", "Candidate club(s)", 410)]
        x = 24
        for table, field, title, width in controls:
            if talent and table == "TopCount":
                self.control(x, 188, width, table, field, title, hidden=True)
                continue
            if talent and table == "CandidateClubs":
                width += 135
            self.control(x, 188, width, table, field, title, table != "CandidateClubs", not full, table == "CandidateClubs")
            x += width + 10
        if peer:
            self.control(24, 188, 670, "PeerSpells", "selector_label", "Comparison spell (search)", search=True)
        else:
            self.control(24, 188, 670, "PeerSpells", "selector_label", "Comparison spell", hidden=True)

    def candidates(self, x, y, w, h):
        rank = m("Displayed rank", "Rank")
        self.visual("tableEx", x, y, w, h, {"Values": [rank, base.special("Profiles", "Player spell"),
                    base.col("Profiles", "age"), base.col("Profiles", "minutes"), m("Displayed score", "Similarity")]},
                    "Eligible shortlist | filtered rank", {"columnHeaders": [base.props(fontSize=11, autoSizeColumnWidth=True)],
                    "values": [base.props(fontSize=12)], "total": [base.props(totals=False)]},
                    sort=(rank, "Ascending"), filter_config=filter_positive("Show candidate"))

    def criteria(self, y, talent=False):
        self.card(24, y, 920, 60, m("Active eligibility criteria" if talent else "Active criteria", "Recruitment criteria"))
        self.card(954, y, 462, 60, m("Active clubs", "Candidate clubs"))

    def context(self, y):
        x = 24
        for width, field in ((295, m("Active reference", "Reference")), (365, m("Active scenario", "Scenario")),
                             (160, m("Cohort size")), (185, m("Eligible candidates")), (347, m("Scenario status", "Status"))):
            self.card(x, y, width, 88, field)
            x += width + 10


def generate_report(project, data):
    pages = base.generate_report_shell(project)
    # Remove stale generated visuals only within the explicitly selected project.
    project_root = project.resolve()
    for name in ("overview", "profile", "comparison", "talent", "methodology"):
        folder = (pages / name / "visuals").resolve()
        if folder.is_dir():
            if not folder.is_relative_to(project_root):
                raise ValueError("Generated visual directory is outside the project")
            shutil.rmtree(folder)
    source_manifest = json.loads((data / "source_manifest.json").read_text(encoding="utf-8"))
    with (data / "spell_selectors.csv").open(encoding="utf-8", newline="") as handle:
        reference = next(row["selector_label"] for row in csv.DictReader(handle) if row["spell_id"] == source_manifest["benchmark_spell_id"])
    defaults = {"ReferenceSpells": reference, "PeerSpells": AUTO_PEER_LABEL, "Strategies": POSITION_DEFAULT,
                "CohortMinimum": 900, "AgeMinimum": 16, "AgeMaximum": 23, "CandidateMinimum": 900,
                "ScoreMinimum": 0, "TopCount": 10, "ClubPolicy": "Exclude reference club"}
    feature = base.col("Features", "feature_label", "Metric")
    pg = DynamicPage(pages, "overview", "Recruitment overview", "La Liga 2017/18 | Choose a reference spell and strategy. Candidate filters preserve cohort percentiles. Clearing a single-value control restores its default.", defaults)
    pg.controls(full=True)
    pg.context(270)
    pg.criteria(366)
    pg.candidates(24, 440, 700, 325)
    pg.visual("clusteredBarChart", 736, 440, 680, 325, {"Category": [base.special("Profiles", "Chart label")],
              "Y": [m("Displayed score", "Similarity")], "Tooltips": [m("Tooltip spell ID", "Spell ID")]},
              "Shortlist similarity / 100", objects={"categoryAxis": [base.props(maxSize=50, fontSize=11)],
                 "valueAxis": [base.props(start=0, end=100)], "labels": [base.props(show=True, labelPrecision=1)]},
              sort=(m("Displayed score"), "Descending"), filter_config=filter_positive("Show candidate"))
    pg = DynamicPage(pages, "profile", "Player profile", "La Liga 2017/18 | Inspect a spell in the active reference cohort. Choose Automatic for the best eligible candidate.", defaults)
    pg.controls(peer=True)
    pg.cards(706, 188, 710, 74, m("Peer age", "Age"), m("Peer minutes", "Minutes"), m("Peer position", "Position"))
    pg.cards(24, 270, 1392, 90, m("Active peer", "Selected player"), m("Peer score", "Similarity"), m("Peer rank", "Eligible rank"), m("Peer eligibility", "Eligibility"))
    pg.criteria(366)
    pg.bar(24, 438, 690, 325, "Cohort percentiles", feature, [m("Peer percentile", "Player")], percentile=True)
    pg.table(726, 438, 690, 260, "Active profile measures", [feature, m("Peer value", "Raw rate / %"), m("Peer percentile", "Percentile"), m("Feature weight", "Weight")])
    pg.text(738, 708, 660, 54, "Historical age and nominal position. Percentiles indicate measured activity or success within the active cohort.", 15, base.MUTED)
    pg = DynamicPage(pages, "comparison", "Player comparison", "La Liga 2017/18 | Independent player spell selection and feature-level distance explanations.", defaults)
    pg.controls(peer=True)
    pg.cards(706, 188, 710, 74, m("Reference minutes", "Reference min"), m("Peer minutes", "Candidate min"), m("Peer score", "Similarity"))
    pg.cards(24, 270, 1392, 88, m("Active reference", "Reference"), m("Active peer", "Candidate"), m("Peer eligibility", "Eligibility"))
    pg.criteria(366)
    pg.bar(24, 438, 665, 325, "Reference and candidate percentiles", feature, [m("Reference percentile", "Reference"), m("Peer percentile", "Candidate")], percentile=True)
    pg.table(701, 438, 715, 242, "Metric-level evidence", [feature, m("Reference value", "Ref value"), m("Peer value", "Cand value"), m("Percentile gap", "Gap"), m("Feature weight", "Weight"), m("Distance contribution", "Distance")])
    pg.text(713, 694, 690, 68, "Similarity = 100 - weighted RMS percentile gap. Larger distance contributions lower similarity. Tactical fit and transfer feasibility require further evidence.", 15, base.MUTED)
    pg = DynamicPage(pages, "talent", "Talent identification", "La Liga 2017/18 | Explore age distribution and playing-time exposure across all eligible spells; use Overview for the top-k ranking.", defaults)
    pg.controls(full=True, talent=True)
    pg.context(270)
    pg.criteria(366, talent=True)
    pg.visual("scatterChart", 24, 440, 850, 323, {"Category": [base.special("Profiles", "Player spell")],
              "X": [base.measure("Profiles", "Nominal minutes")], "Y": [m("Eligible score", "Similarity / 100")],
              "Tooltips": [m("Candidate rank", "Eligible rank"), m("Tooltip spell ID", "Spell ID"),
                           m("Historical age"), base.measure("Profiles", "Progression /90"),
                           base.measure("Profiles", "Chance creation /90")]},
              "Exposure vs similarity | all eligible profiles",
              objects={"valueAxis": [base.props(start=0, end=100)]}, filter_config=filter_positive("Show eligible"))
    pg.visual("clusteredColumnChart", 886, 440, 530, 323, {"Category": [base.col("Profiles", "age", "Historical age")],
              "Y": [m("Eligible age count", "Eligible spells")]}, "Eligible profile distribution by age",
              sort=(base.col("Profiles", "age"), "Ascending"), objects={"categoryAxis": [base.props(axisType="Categorical")], "labels": [base.props(show=True)]})
    pg = DynamicPage(pages, "methodology", "Methodology & data quality", "La Liga 2017/18 | Review cohort eligibility, source coverage and strategy sensitivity.", defaults)
    pg.controls(peer=True)
    pg.cards(706, 188, 710, 74, m("Cohort size"), m("Incomplete profiles"), m("Scenario status", "Status"))
    pg.cards(24, 270, 1392, 80, base.measure("Quality", "Source matches"), base.measure("Quality", "Events display", "Source events"),
             base.measure("Quality", "Valid team matches"), base.measure("Quality", "Quarantined team matches"))
    pg.criteria(354)
    pg.table(24, 422, 515, 213, "Selected candidate | strategy sensitivity", [base.col("Alternatives", "strategy"), m("Alternate score", "Score"), m("Alternate rank", "Rank")])
    pg.table(551, 422, 415, 213, "Active metric weights", [feature, m("Feature weight", "Weight")])
    pg.text(978, 428, 438, 207, "Cohorts use the recorded nominal position, selected exposure and complete event features. Candidate criteria are applied after percentile scaling. Goalkeepers lack a supported event profile. Alternative presets use the same cohort and eligibility rules.", 16, base.INK)
    pg.text(24, 644, 1392, 125, "Exposure is reconstructed from lineups, substitutions and dismissals. Inconsistent team-matches are quarantined. Rates are per 90; percentages use known outcomes. Progression is a completed-pass +10 pitch-unit proxy. The data are historical and affected by tactical context, event definitions and sample size. Similarity does not establish player quality, tactical interchangeability or transfer feasibility.\nSource: Pappalardo & Massucco (2019), Figshare v5, CC BY 4.0. doi.org/10.6084/m9.figshare.c.4415000.v5.", 16, base.INK)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--project", type=Path, default=PROJECT)
    parser.add_argument("--configure-only", action="store_true")
    args = parser.parse_args()
    manifest = verify(args.data, "dynamic_manifest.json")
    if not {v + ".csv" for v in TABLES.values()} <= manifest["exports_sha256"].keys():
        raise ValueError("Missing model tables in dynamic manifest")
    if args.configure_only:
        base.configure_data_folder(args.data, args.project)
    else:
        base.generate_model(args.data, args.project, TABLES, model_measures(), RELATIONSHIPS, dtype, plain_labels=True)
        generate_report(args.project, args.data)
    print(args.project / "Recruitment.pbip")


if __name__ == "__main__":
    main()
