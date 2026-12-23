"""Generate a source-controlled native Power BI project from the pipeline contract."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import tomllib
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from football_recruitment.dynamic import verify

PROJECT = ROOT / "dashboards/powerbi/Recruitment"
NAME = "Recruitment"
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/"
REPORT_SCHEMA = SCHEMA + "item/report/definition/"
INK, MUTED, GREEN, BG = "#172D35", "#627780", "#087F72", "#EDF3F2"
TABLES = {
    "Profiles": "player_season_stats", "MatchStats": "player_match_stats",
    "Players": "players", "Clubs": "teams", "Matches": "matches",
    "Comparisons": "comparisons", "Contributions": "contributions",
    "AnalysisRun": "analysis_run", "Sensitivity": "sensitivity_summary",
    "RankChanges": "sensitivity_ranks", "Quality": "quality", "ExposureIssues": "exposure_issues",
}
TEXT = set("spell_id player_name team_name name position_group preferred_foot nationality run_id competition season benchmark_spell_id benchmark_name benchmark_team methodology_version exclusion_reasons feature scenario status weights_json metric reason detail".split())
FEATURE_LABELS = {"progressive_completed_passes_90":"Progression proxy /90", "chance_creating_actions_90":"Chance creation /90", "shots_90":"Shots /90", "interception_tags_90":"Interception tags /90", "ground_duel_win_pct":"Ground duel win %"}
FEATURE_SHORT_LABELS = {"progressive_completed_passes_90":"Progression", "chance_creating_actions_90":"Creation", "shots_90":"Shots", "interception_tags_90":"Interceptions", "ground_duel_win_pct":"Ground duels"}


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+"\n" if isinstance(value, dict) else value, encoding="utf-8")


def label(name):
    return {"player_name":"Player", "team_name":"Club", "position_group":"Position", "spell_id":"Spell ID"}.get(name, name.replace("_90", " /90").replace("_pct", " %").replace("_", " ").capitalize())


def dtype(table, column):
    if column in ("eligible", "benchmark"):
        return "boolean", "type logical", None
    if column in ("birth_date", "reference_date"):
        return "dateTime", "type date", "yyyy-MM-dd"
    if column == "match_date_utc":
        return "dateTime", "type datetime", "yyyy-MM-dd HH:mm"
    if column in TEXT or (table == "Quality" and column == "value"):
        return "string", "type text", None
    if column.endswith(("_90", "_pct")) or column in ("similarity","value","benchmark_value","percentile","benchmark_percentile","percentile_gap","weight","squared_distance_contribution"):
        return "double", "type number", "0.00"
    return "int64", "Int64.Type", "0" if column.endswith("_id") else "#,0"


def quote(name):
    return "'"+name.replace("'", "''")+"'"


def b(table, column):
    return f"'{table}'[{label(column)}]"


def model_measures():
    c, r, p, f = "Comparisons", "AnalysisRun", "Profiles", "Contributions"
    result = {table: {} for table in TABLES}
    def add(table, name, expr, fmt=None):
        result[table][name] = (expr,fmt)
    for name,col in (("Reference cohort","cohort_size"),("Run candidates","candidate_count"),("Minimum exposure","minimum_minutes")):
        add(r,name,f"MAX({b(r,col)})","#,0")
    add(r,"Reference player",f"SELECTEDVALUE({b(r,'benchmark_name')}) & \" · \" & SELECTEDVALUE({b(r,'benchmark_team')})")
    add(r,"Competition season",f"SELECTEDVALUE({b(r,'competition')}) & \" · \" & SELECTEDVALUE({b(r,'season')})")
    add(c,"Visible candidates",f"COALESCE(CALCULATE(COUNTROWS('{c}'), {b(c,'eligible')} = TRUE()), 0)","#,0")
    add(c,"Visible profiles",f"COALESCE(COUNTROWS('{c}'), 0)","#,0")
    add(c,"Similarity score",f"SELECTEDVALUE({b(c,'similarity')})","0.00")
    add(c,"Fixed rank",f"SELECTEDVALUE({b(c,'rank')})","0")
    add(c,"Selected spell",f"VAR chosen = SELECTEDVALUE({b(c,'spell_id')}) VAR best = TOPN(1, FILTER(ALLSELECTED('{c}'), {b(c,'eligible')} = TRUE()), {b(c,'rank')}, ASC, {b(c,'spell_id')}, ASC) RETURN COALESCE(chosen, MINX(best, {b(c,'spell_id')}))")
    for name,col,fmt in (("Focus player","player_name",None),("Focus club","team_name",None),("Focus age","age","0"),("Focus minutes","minutes","#,0"),("Focus similarity","similarity","0.00"),("Focus position","position_group",None)):
        add(c,name,f"VAR _spell = [Selected spell] RETURN CALCULATE(SELECTEDVALUE({b(c,col)}), KEEPFILTERS({b(c,'spell_id')} = _spell))",fmt)
    for name, fmt in (("Focus minutes", "#,0"), ("Focus similarity", "0.00")):
        add(c, name + " display", f'FORMAT([{name}], "{fmt}", "en-US")')
    for name,col in (("Candidate percentile","percentile"),("Reference percentile","benchmark_percentile"),("Candidate value","value"),("Reference value","benchmark_value"),("Percentile difference","percentile_gap"),("Feature contribution","squared_distance_contribution")):
        add(f,name,f"VAR _spell = [Selected spell] RETURN CALCULATE(SELECTEDVALUE({b(f,col)}), KEEPFILTERS({b(f,'spell_id')} = _spell))","0.00")
    add(f,"Feature weight",f"SELECTEDVALUE({b(f,'weight')})","0%")
    add(p,"Profile count",f"COALESCE(COUNTROWS('{p}'), 0)","#,0")
    add(p,"Nominal minutes",f"SUM({b(p,'minutes')})","#,0")
    add(p,"Minutes display",'FORMAT([Nominal minutes], "#,0", "en-US")')
    add("MatchStats","Valid appearance minutes",f"SUM({b('MatchStats','minutes')})","#,0")
    for name,col in (("Progression /90","progressive_completed_passes"),("Chance creation /90","chance_creating_actions"),("Pooled shots /90","shots"),("Pooled goals /90","goals"),("Pooled assists /90","assists")):
        add(p,name,f"DIVIDE(90 * SUM({b(p,col)}), [Nominal minutes])","0.00")
    for name in ("Progression /90", "Chance creation /90"):
        add(p, name + " display", f'FORMAT([{name}], "0.00", "en-US")')
    add(p,"Pass accuracy",f"DIVIDE(SUM({b(p,'completed_passes')}), SUM({b(p,'passes_known_outcome')}))","0.0%")
    for name,key in (("Source matches","matches"),("Source events","events"),("Valid team matches","team_matches_valid"),("Quarantined team matches","team_matches_quarantined"),("Unattributed events","events_without_player_id"),("Valid minutes","valid_nominal_minutes")):
        add("Quality",name,f'IFERROR(VALUE(CALCULATE(SELECTEDVALUE(Quality[Value]), Quality[Metric] = "{key}")), BLANK())',"#,0")
    add("Quality","Events display",'FORMAT([Source events], "#,0", "en-US")')
    add("Quality","Unattributed display",'FORMAT([Unattributed events], "#,0", "en-US")')
    for name,col in (("Top-k overlap","top_k_overlap"),("Baseline top-k","baseline_top_k_count"),("Largest rank shift","max_absolute_rank_shift")):
        add("Sensitivity",name,f"SELECTEDVALUE({b('Sensitivity',col)})","0")
    return result


def generate_model(data, project=PROJECT, tables=None, custom_measures=None, custom_relationships=None, column_type=dtype, plain_labels=False):
    tables = TABLES if tables is None else tables
    folder = project / f"{NAME}.SemanticModel"
    definition = folder / "definition"
    save(folder/"definition.pbism",{"$schema":SCHEMA+"item/semanticModel/definitionProperties/1.0.0/schema.json","version":"4.2","settings":{}})
    save(definition/"database.tmdl", "database\n\tcompatibilityLevel: 1600\n")
    save(definition/"model.tmdl", "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: en-US\n\tdiscourageImplicitMeasures\n\n"+"\n".join("ref table "+table for table in tables)+"\n")
    configure_data_folder(data, project)
    measures = model_measures() if custom_measures is None else custom_measures
    for table, filename in tables.items():
        with (data/f"{filename}.csv").open(encoding="utf-8-sig",newline="") as handle:
            columns=next(csv.reader(handle))
        lines=[f"table {table}"]
        for field in columns:
            kind,_,fmt=column_type(table,field)
            lines += ["",f"\tcolumn {quote(label(field))}",f"\t\tdataType: {kind}","\t\tsummarizeBy: none",f"\t\tsourceColumn: {field}"]
            if fmt: lines.append(f"\t\tformatString: {fmt}")
            if field.endswith("_id") or field in ("spell_id","weights_json"): lines.append("\t\tisHidden")
        extra = []
        if table == "Profiles" and plain_labels:
            extra.append(("Player spell", 'each let n=[player_name], c=[team_name] in n & " | " & c & (if Table.RowCount(Table.SelectRows(Typed, each [player_name]=n and [team_name]=c)) > 1 then " [" & Text.From([player_id]) & "]" else "")'))
            extra.append(("Chart label", 'each let n=[player_name] in if Table.RowCount(Table.SelectRows(Typed, each [player_name]=n))=1 then n else [Player spell]'))
        elif table in ("Profiles","Comparisons"):
            extra.append(("Player spell",'each [player_name] & " · " & [team_name] & " [" & Text.From([player_id]) & "]"'))
            extra.append(("Chart label",'each let n=[player_name] in if Table.RowCount(Table.SelectRows(Typed, each [player_name]=n))=1 then n else n & " · " & [team_name] & " [" & Text.From([player_id]) & "]"'))
        if table == "Contributions":
            mapping="["+", ".join(f'{key}="{value}"' for key,value in FEATURE_LABELS.items())+"]"
            extra.append(("Feature label",f'each Record.FieldOrDefault({mapping}, [feature], Text.Replace([feature], "_", " "))'))
            short_mapping="["+", ".join(f'{key}="{value}"' for key,value in FEATURE_SHORT_LABELS.items())+"]"
            extra.append(("Short feature label",f'each Record.FieldOrDefault({short_mapping}, [feature], Text.Replace([feature], "_", " "))'))
        if table == "Sensitivity":
            mapping='[equal_weights="Equal weights", omit_progressive_completed_passes_90="Omit progression", omit_chance_creating_actions_90="Omit creation", omit_shots_90="Omit shots", omit_interception_tags_90="Omit interceptions", omit_ground_duel_win_pct="Omit ground duels"]'
            extra.append(("Scenario label",f'each if Text.StartsWith([scenario], "minimum_") then Text.AfterDelimiter([scenario], "_") & " min threshold" else Record.FieldOrDefault({mapping}, [scenario], Text.Replace([scenario], "_", " "))'))
            short_mapping='[equal_weights="Equal weights", omit_progressive_completed_passes_90="Omit prog.", omit_chance_creating_actions_90="Omit creation", omit_shots_90="Omit shots", omit_interception_tags_90="Omit intercept.", omit_ground_duel_win_pct="Omit duels"]'
            extra.append(("Short scenario label",f'each if Text.StartsWith([scenario], "minimum_") then Text.AfterDelimiter([scenario], "_") & " min" else Record.FieldOrDefault({short_mapping}, [scenario], Text.Replace([scenario], "_", " "))'))
        for name,_ in extra:
            lines += ["",f"\tcolumn {quote(name)}","\t\tdataType: string","\t\tsummarizeBy: none",f"\t\tsourceColumn: {name}"]
        for name,(expression,fmt) in measures[table].items():
            lines += ["",f"\tmeasure {quote(name)} = {expression}"]
            if fmt: lines.append(f"\t\tformatString: {fmt}")
        types=", ".join('{"'+field+'", '+column_type(table,field)[1]+'}' for field in columns)
        lines += ["",f"\tpartition {table} = m","\t\tmode: import","\t\tsource =", "\t\t\t\tlet",
            f'\t\t\t\t\tSource = Csv.Document(File.Contents(DataFolder & "\\{filename}.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
            '\t\t\t\t\tHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),',
            f'\t\t\t\t\tTyped = Table.TransformColumnTypes(Headers, {{{types}}}, "en-US")'+("," if extra else "")]
        step="Typed"
        for i,(name,expr) in enumerate(extra):
            new=f"Added{i+1}"
            lines.append(f'\t\t\t\t\t{new} = Table.AddColumn({step}, "{name}", {expr}, type text)'+("," if i+1<len(extra) else ""));step=new
        lines += ["\t\t\t\tin",f"\t\t\t\t\t{step}",""]
        save(definition/"tables"/f"{table}.tmdl","\n".join(lines))
    relationships=[("Profiles","player_id","Players","player_id"),("Profiles","team_id","Clubs","team_id"),("MatchStats","spell_id","Profiles","spell_id"),("MatchStats","match_id","Matches","match_id"),("Comparisons","spell_id","Profiles","spell_id"),("Contributions","spell_id","Comparisons","spell_id"),("RankChanges","spell_id","Profiles","spell_id")]
    if custom_relationships is not None:
        relationships = custom_relationships
    lines=[]
    for i,(a,k,z,j) in enumerate(relationships):
        lines += [f"relationship {uuid.uuid5(uuid.NAMESPACE_URL, f'recruitment/{a}/{k}/{z}/{j}')}",f"\tfromColumn: {a}.{quote(label(k))}",f"\ttoColumn: {z}.{quote(label(j))}",""]
    save(definition/"relationships.tmdl","\n".join(lines))


def literal(value):
    if isinstance(value,bool): value=str(value).lower()
    elif isinstance(value,(int,float)): value=f"{value}D"
    else: value="'"+value.replace("'","''")+"'"
    return {"expr":{"Literal":{"Value":value}}}


def props(**kwargs): return {"properties":{k:literal(v) for k,v in kwargs.items()}}


def projection(table, name, measure=False, raw=True, display=None):
    if raw: name=label(name)
    return {"field":{"Measure" if measure else "Column":{"Expression":{"SourceRef":{"Entity":table}},"Property":name}},"queryRef":f"{table}.{name}","nativeQueryRef":display or name}


def col(table, field, display=None): return projection(table,field,display=display)
def measure(table, field, display=None): return projection(table,field,True,False,display)
def special(table, field): return projection(table,field,False,False)


def filter_values(table, field, values):
    name=label(field)
    return {"filters":[{"name":"Filter"+hashlib.sha1((table+field).encode()).hexdigest()[:20],"field":col(table,field)["field"],"type":"Categorical","howCreated":"User","filter":{"Version":2,"From":[{"Name":"c","Entity":table,"Type":0}],"Where":[{"Condition":{"In":{"Expressions":[{"Column":{"Expression":{"SourceRef":{"Source":"c"}},"Property":name}}],"Values":[[literal(v)["expr"]] for v in values]}}}]}}]}


def range_filter(table, field, lower, upper):
    name=label(field)
    expression={"Column":{"Expression":{"SourceRef":{"Source":"c"}},"Property":name}}
    return {"name":"Filter"+hashlib.sha1((table+field).encode()).hexdigest()[:20],"field":col(table,field)["field"],"type":"Advanced","howCreated":"User","filter":{"Version":2,"From":[{"Name":"c","Entity":table,"Type":0}],"Where":[{"Condition":{"Between":{"Expression":expression,"LowerBound":literal(lower)["expr"],"UpperBound":literal(upper)["expr"]}}}]}}


class Page:
    def __init__(self, base, name, heading, subtitle, page_filter=None):
        self.path=base/name;self.name=name;self.index=0
        obj={"$schema":REPORT_SCHEMA+"page/2.0.0/schema.json","name":name,"displayName":heading,"displayOption":"FitToPage","height":810,"width":1440,
             "objects":{"background":[{"properties":{"color":{"solid":{"color":literal(BG)}},"transparency":literal(0)}}]}}
        if page_filter: obj["filterConfig"]=page_filter
        save(self.path/"page.json",obj)
        self.text(24,16,1392,48,heading,32,INK,True)
        self.text(24,66,1392,32,subtitle,15,MUTED)
        self.text(24,782,1392,22,"Independent recruitment research  •  Wyscout / Pappalardo et al. (2019), Figshare v5, CC BY 4.0  •  Historical data",12,MUTED)

    def visual(self, kind, x,y,w,h, roles=None,title=None,objects=None,container=None,sort=None,filter_config=None,sync_group=None,hidden=False):
        self.index+=1;vid=hashlib.sha1(f"{self.name}-{self.index}".encode()).hexdigest()[:20]
        v={"visualType":kind}
        if roles:
            v["query"]={"queryState":{k:{"projections":p} for k,p in roles.items()}}
            if sort: v["query"]["sortDefinition"]={"sort":[{"field":sort[0]["field"],"direction":sort[1]}],"isDefaultSort":True}
        if objects:v["objects"]=objects
        if sync_group:
            v["syncGroup"]={"groupName":sync_group,"fieldChanges":True,"filterChanges":True}
        vco={"background":[props(show=True,transparency=0)],"padding":[props(top=8,bottom=8,left=8,right=8)],"border":[props(show=False)]}
        if title:
            vco["title"]=[props(show=True,text=title,fontSize=13,bold=True)]
            vco["title"][0]["properties"]["fontColor"]={"solid":{"color":literal(INK)}}
        if container:vco.update(container)
        v["visualContainerObjects"]=vco
        obj={"$schema":REPORT_SCHEMA+"visualContainer/2.4.0/schema.json","name":vid,"position":{"x":x,"y":y,"z":self.index*100,"width":w,"height":h,"tabOrder":self.index*100},"visual":v}
        if filter_config:obj["filterConfig"]=filter_config
        if hidden:obj["isHidden"]=True
        save(self.path/"visuals"/vid/"visual.json",obj)

    def text(self,x,y,w,h,text,size=16,color=INK,bold=False):
        paragraphs=[{"textRuns":[{"value":line,"textStyle":{"fontFamily":"Segoe UI Semibold" if bold else "Segoe UI","fontSize":f"{size}px","color":color}}],"horizontalTextAlignment":"left"} for line in text.split("\n")]
        self.visual("textbox",x,y,w,h,objects={"general":[{"properties":{"paragraphs":paragraphs}}]},container={"background":[props(show=False)],"padding":[props(top=0,bottom=0,left=0,right=0)]})

    def cards(self,x,y,w,h,*fields):
        gap=10
        size=(w-gap*(len(fields)-1))/len(fields)
        for i,field in enumerate(fields):
            font=16 if field["nativeQueryRef"]=="Reference player" and size<270 else 23
            self.visual("card",x+i*(size+gap),y,size,h,{"Fields":[field]},field["nativeQueryRef"],objects={"labels":[props(fontSize=font,displayUnits=0)],"categoryLabels":[props(show=False)]})

    def slicer(self,x,y,w,h,field,title,mode="Dropdown",single=False):
        self.visual("slicer",x,y,w,h,{"Values":[field]},objects={"data":[props(mode=mode)],"header":[props(show=True,text=title)],"selection":[props(singleSelect=single)]})

    def table(self,x,y,w,h,title,fields,sort=None):
        self.visual("tableEx",x,y,w,h,{"Values":fields},title,{"columnHeaders":[props(autoSizeColumnWidth=True,columnAdjustment="growToFit",fontSize=11)],"values":[props(fontSize=11)],"total":[props(totals=False)]},sort=sort)

    def bar(self,x,y,w,h,title,category,values,sort=None,percentile=False,filter_config=None,compact=False):
        objects={"categoryAxis":[props(maxSize=55,fontSize=9 if compact else 11)]}
        if percentile:objects["valueAxis"]=[props(start=0,end=100)]
        self.visual("clusteredBarChart",x,y,w,h,{"Category":[category],"Y":values},title,objects=objects,sort=sort,filter_config=filter_config)


def generate_report_shell(project=PROJECT):
    report=project/f"{NAME}.Report"; definition=report/"definition";pages=definition/"pages"
    save(project/f"{NAME}.pbip",{"$schema":SCHEMA+"pbip/pbipProperties/1.0.0/schema.json","version":"1.0","artifacts":[{"report":{"path":f"{NAME}.Report"}}],"settings":{"enableAutoRecovery":True}})
    save(report/"definition.pbir",{"$schema":SCHEMA+"item/report/definitionProperties/2.0.0/schema.json","version":"4.0","datasetReference":{"byPath":{"path":f"../{NAME}.SemanticModel"}}})
    save(definition/"version.json",{"$schema":REPORT_SCHEMA+"versionMetadata/1.0.0/schema.json","version":"2.0.0"})
    theme="RecruitmentTheme.json"
    save(report/"StaticResources/RegisteredResources"/theme,{"name":"Recruitment | Field Notes","dataColors":[GREEN,"#577A9A","#D9A441","#82938D","#B06D59"],"background":"#FFFFFF","foreground":INK,"tableAccent":GREEN,"textClasses":{"title":{"fontFace":"Segoe UI Semibold","fontSize":13,"color":INK},"label":{"fontFace":"Segoe UI","fontSize":11,"color":INK}}})
    save(definition/"report.json",{"$schema":REPORT_SCHEMA+"report/3.0.0/schema.json","themeCollection":{"customTheme":{"name":theme,"reportVersionAtImport":{"visual":"2.4.0","page":"2.0.0","report":"3.0.0"},"type":"RegisteredResources"}},"resourcePackages":[{"name":"RegisteredResources","type":"RegisteredResources","items":[{"name":theme,"path":theme,"type":"CustomTheme"}]}]})
    order=["overview","profile","comparison","talent","methodology"]
    save(pages/"pages.json",{"$schema":REPORT_SCHEMA+"pagesMetadata/1.0.0/schema.json","pageOrder":order,"activePageName":order[0]})
    return pages


def generate_report():
    pages = generate_report_shell()
    c,r,p,f,s,q="Comparisons","AnalysisRun","Profiles","Contributions","Sensitivity","Quality"
    pg=Page(pages,"overview","Recruitment overview","Explore eligible historical profiles. Filters change the view; edit the Python configuration to recalculate scores.",filter_values(c,"eligible",[True]))
    pg.cards(24,108,1392,104,measure(r,"Competition season"),measure(r,"Reference player"),measure(r,"Reference cohort"),measure(c,"Visible candidates"))
    pg.slicer(24,224,460,80,col(c,"team_name"),"Club")
    pg.slicer(496,224,450,80,col(c,"age"),"Historical age","Between")
    pg.slicer(958,224,458,80,col(c,"minutes"),"Nominal minutes","Between")
    rank=col(c,"rank");score=col(c,"similarity")
    pg.table(24,318,790,446,"Eligible candidates · fixed run rank",[rank,col(c,"player_name"),col(c,"team_name"),col(c,"age"),col(c,"minutes"),score],(rank,"Ascending"))
    pg.bar(826,318,590,446,"Top 10 candidates · fixed similarity",special(c,"Chart label"),[measure(c,"Similarity score")],(measure(c,"Similarity score"),"Descending"),True,filter_values(c,"rank",list(range(1,11))))
    pg=Page(pages,"profile","Player profile","Explore measured strengths and gaps within the frozen nominal-position cohort. Choose one player spell.")
    pg.slicer(24,108,650,80,special(c,"Player spell"),"Select player / club",single=True)
    pg.cards(686,108,730,108,measure(c,"Focus age"),measure(c,"Focus minutes display","Focus minutes"),measure(c,"Focus position"),measure(c,"Focus similarity display","Focus similarity"))
    pg.cards(24,200,650,100,measure(c,"Focus player"),measure(c,"Focus club"))
    pg.bar(24,314,690,440,"Feature percentiles · higher means more measured activity or success",special(f,"Feature label"),[measure(f,"Candidate percentile")],percentile=True)
    pg.table(726,234,690,370,"Measured profile · raw rates and cohort placement",[special(f,"Feature label"),measure(f,"Candidate value"),measure(f,"Candidate percentile"),measure(f,"Percentile difference")])
    pg.text(738,620,660,132,"Percentile gaps are relative to the reference profile. High values are not automatically desirable. The default focus is the best-ranked eligible spell; select any cohort player to inspect their profile.",17,MUTED)
    pg=Page(pages,"comparison","Player comparison","Understand why a player ranks close to the fixed historical benchmark. Select a candidate to examine feature-level gaps.")
    pg.slicer(24,108,550,80,special(c,"Player spell"),"Select comparison player",single=True)
    pg.cards(586,108,830,104,measure(r,"Reference player"),measure(c,"Focus player"),measure(c,"Focus similarity display","Focus similarity"),measure(c,"Focus minutes display","Focus minutes"))
    pg.bar(24,226,690,290,"Percentiles · candidate vs reference",special(f,"Feature label"),[measure(f,"Candidate percentile"),measure(f,"Reference percentile")],percentile=True)
    pg.bar(24,528,690,236,"Weighted squared distance · larger means less similar",special(f,"Feature label"),[measure(f,"Feature contribution")])
    pg.table(726,226,690,350,"Feature-level comparison",[special(f,"Feature label"),measure(f,"Candidate value"),measure(f,"Reference value"),measure(f,"Percentile difference"),measure(f,"Feature weight")])
    pg.text(738,598,660,160,"Similarity = 100 − weighted root-mean-square percentile gap.\nUse the raw values and distance contributions to understand ranking differences. Statistical similarity does not measure transfer feasibility, player quality or future performance.",17,MUTED)
    pg=Page(pages,"talent","Talent identification","Default: age 16–23 and at least 900 nominal minutes. Change page filters to broaden the historical view.",{"filters":[range_filter(p,"age",16,23),range_filter(p,"minutes",900,10000)]})
    pg.slicer(24,108,340,80,col(p,"age"),"Historical age","Between")
    pg.slicer(376,108,340,80,col(p,"minutes"),"Nominal minutes","Between")
    pg.slicer(728,108,340,80,col(p,"position_group"),"Nominal position")
    pg.slicer(1080,108,336,80,col(p,"team_name"),"Historical club")
    pg.cards(24,200,1392,90,measure(p,"Profile count"),measure(p,"Minutes display","Nominal minutes"),measure(p,"Progression /90 display","Progression /90"),measure(p,"Chance creation /90 display","Chance creation /90"))
    pg.visual("scatterChart",24,302,520,462,{"Category":[special(p,"Chart label")],"X":[measure(p,"Progression /90")],"Y":[measure(p,"Chance creation /90")],"Tooltips":[measure(p,"Nominal minutes"),measure(c,"Similarity score")]},"Progression vs chance creation")
    pg.table(556,302,860,462,"Historical player profiles",[special(p,"Chart label"),col(p,"team_name"),col(p,"age"),col(p,"minutes"),measure(p,"Progression /90","Prog /90"),measure(p,"Chance creation /90","Creation /90"),measure(c,"Similarity score","Similarity")],(col(p,"age"),"Ascending"))
    pg=Page(pages,"methodology","Methodology & data quality","Audit the source coverage, exposure rules and model sensitivity before interpreting a historical screening result.")
    pg.cards(24,108,1392,100,measure(q,"Source matches"),measure(q,"Events display","Source events"),measure(q,"Valid team matches"),measure(q,"Quarantined team matches"))
    pg.bar(24,222,436,266,"Sensitivity · baseline top-k overlap",special(s,"Short scenario label"),[measure(s,"Top-k overlap")],compact=True)
    pg.table(472,222,536,266,"Rank stability by scenario",[special(s,"Scenario label"),col(s,"candidate_count","Candidates"),measure(s,"Top-k overlap","Overlap"),measure(s,"Largest rank shift","Max shift")])
    pg.bar(1020,222,396,266,"Feature weights",special(f,"Short feature label"),[measure(f,"Feature weight")],compact=True)
    pg.cards(24,500,500,86,measure(r,"Minimum exposure"),measure(q,"Unattributed display","Unattributed events"))
    pg.table(24,598,500,166,"Quarantined source team-matches",[col("ExposureIssues","match_id"),col("ExposureIssues","team_id"),col("ExposureIssues","detail")])
    pg.text(548,502,868,262,"Exposure: nominal regulation minutes from lineups, substitutions and dismissals; missing or inconsistent team-matches are quarantined.\nMetrics: counts per 90; pass and duel ratios use known outcomes. Progression is a completed-pass +10 pitch-unit proxy.\nSimilarity: weighted distance between fixed-cohort percentile profiles. Sensitivity shows how removing features or changing minimum minutes changes the shortlist.\nLimitations: nominal positions can conceal tactical role differences; team context and transfer constraints are unavailable. Historical ages and clubs only.\nSource: Pappalardo & Massucco (2019), doi.org/10.6084/m9.figshare.c.4415000.v5; CC BY 4.0. Scientific Data 6:236 and PlayeRank.",16,INK)


def configure_data_folder(data, project=PROJECT):
    definition = project / f"{NAME}.SemanticModel" / "definition"
    # Keep the one machine-specific expression outside version control.
    value = str(data.absolute()).replace('"', '""')
    save(definition / "expressions.tmdl",
         f'expression DataFolder = "{value}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n')


def verify_exports(data):
    verify(data)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config",type=Path,default=ROOT/"config/wyscout-spain.toml")
    parser.add_argument("--configure-only", action="store_true", help="Validate exports and update only the local DataFolder parameter")
    args=parser.parse_args()
    with args.config.open("rb") as stream:config=tomllib.load(stream)
    data=Path(config["paths"]["exports"])
    if not data.is_absolute():data=ROOT/data
    verify_exports(data)
    if args.configure_only:
        configure_data_folder(data)
    else:
        generate_model(data);generate_report()
    print(PROJECT/f"{NAME}.pbip")


if __name__ == "__main__": main()
