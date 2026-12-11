"""Generates the Power BI project (PBIP: TMDL model + PBIR report) for the Student Wallet survey.
Re-run after editing to regenerate; open StudentWallet.pbip in Power BI Desktop, then Refresh."""
import json, shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
CSV = (HERE.parent / "cleaned_Student Wallet & Budgeting Survey.csv").resolve()
assert CSV.exists(), CSV
SM, RP = HERE / "StudentWallet.SemanticModel", HERE / "StudentWallet.Report"
for d in (SM, RP):
    shutil.rmtree(d, ignore_errors=True)

def w(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text if isinstance(text, str) else json.dumps(text, indent=2, ensure_ascii=False), encoding="utf-8")

# ---------------- semantic model (TMDL) ----------------
EXPENSES = ["food_expense", "transport_expense", "lifestyle_expenses", "education_expenses", "other_expenses", "housing_rent"]
NUM = ["received_amount", *EXPENSES, "monthly_budget", "savings"]

# (model name, source column, type, extra lines)
SURVEY_COLS = [
    ("Respondent ID", "respondent_id", "int64", []),
    ("Academic Year", "academic_year", "string", []),
    ("Accommodation", "accommodation", "string", []),
    ("Payment Mode", "payment_mode", "string", []),
    ("Stays Under Budget", "under_budget", "string", ["sortByColumn: 'Under Budget Order'"]),
    ("Under Budget Order", "under_budget_order", "int64", ["isHidden"]),
    ("Exceeds Budget", "budget_exceed", "string", ["sortByColumn: 'Exceed Order'"]),
    ("Exceed Order", "budget_exceed_order", "int64", ["isHidden"]),
    *[(c.replace("_", " ").title(), c, "double", ["formatString: ₹#,0"]) for c in NUM],
    ("Total Expense", "total_expense", "double", ["formatString: ₹#,0"]),
]
SURVEY_MEASURES = [
    ("Respondents", "COUNTROWS ( Survey )", "#,0"),
    ("Median Monthly Budget", "MEDIAN ( Survey[Monthly Budget] )", "₹#,0"),
    ("Median Monthly Spend", "MEDIAN ( Survey[Total Expense] )", "₹#,0"),
    ("Median Money Received", "MEDIAN ( Survey[Received Amount] )", "₹#,0"),
    ("Median Savings", "MEDIAN ( Survey[Savings] )", "₹#,0"),
    ("% Saving Something", "DIVIDE ( CALCULATE ( [Respondents], Survey[Savings] > 0 ), [Respondents] )", "0.0%"),
    ("% Often Over Budget", "DIVIDE ( CALCULATE ( [Respondents], Survey[Exceeds Budget] = \"Often\" ), [Respondents] )", "0.0%"),
]
EB_COLS = [("Respondent ID", "respondent_id", "int64", ["isHidden"]),
           ("Category", "Category", "string", []),
           ("Amount", "Amount", "double", ["formatString: ₹#,0"])]
EB_MEASURES = [("Median Spend", "MEDIAN ( ExpenseBreakdown[Amount] )", "₹#,0"),
               ("Total Spend", "SUM ( ExpenseBreakdown[Amount] )", "₹#,0")]

def m_block(lines):
    return "\n".join("\t\t\t\t" + l for l in lines)

csv_path = str(CSV).replace('"', '""')
survey_m = [
    "let",
    f'    Source = Csv.Document(File.Contents("{csv_path}"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),',
    "    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),",
    '    // one row has "inf" as received_amount: treat as missing',
    '    NoInf = Table.ReplaceValue(Promoted, "inf", null, Replacer.ReplaceValue, {"received_amount"}),',
    "    Typed = Table.TransformColumnTypes(NoInf, {" + ", ".join(f'{{"{c}", type number}}' for c in NUM) + '}, "en-US"),',
    '    Clean = Table.ReplaceErrorValues(Typed, {' + ", ".join(f'{{"{c}", null}}' for c in NUM) + "}),",
    '    WithId = Table.AddIndexColumn(Clean, "respondent_id", 1, 1, Int64.Type),',
    '    WithTotal = Table.AddColumn(WithId, "total_expense", each List.Sum({' + ", ".join(f"[{c}]" for c in EXPENSES) + "}), type number),",
    '    UnderOrder = Table.AddColumn(WithTotal, "under_budget_order", each List.PositionOf({"Always", "Usually", "Sometimes", "Rarely", "I do not set a budget"}, [under_budget]) + 1, Int64.Type),',
    '    ExceedOrder = Table.AddColumn(UnderOrder, "budget_exceed_order", each List.PositionOf({"Never", "Rarely", "Sometimes", "Often"}, [budget_exceed]) + 1, Int64.Type),',
    "    // shorter labels so chart axes don't truncate",
    '    ShortPG = Table.ReplaceValue(ExceedOrder, "PG / rented accommodation", "PG / Rented", Replacer.ReplaceValue, {"accommodation"}),',
    '    ShortNoBudget = Table.ReplaceValue(ShortPG, "I do not set a budget", "No budget set", Replacer.ReplaceValue, {"under_budget"})',
    "in",
    "    ShortNoBudget",
]
labels = {"food_expense": "Food", "transport_expense": "Transport", "lifestyle_expenses": "Lifestyle",
          "education_expenses": "Education", "other_expenses": "Other", "housing_rent": "Housing / Rent"}
eb_m = [
    "let",
    '    Source = Table.SelectColumns(Survey, {"respondent_id", ' + ", ".join(f'"{c}"' for c in EXPENSES) + "}),",
    '    Unpivoted = Table.UnpivotOtherColumns(Source, {"respondent_id"}, "Category", "Amount"),',
    "    Labeled = Table.TransformColumns(Unpivoted, {{\"Category\", each Record.FieldOrDefault("
    + "[" + ", ".join(f'{k} = "{v}"' for k, v in labels.items()) + "], _, _), type text}}),",
    '    Typed = Table.TransformColumnTypes(Labeled, {{"Amount", type number}, {"respondent_id", Int64.Type}})',
    "in",
    "    Typed",
]

def table_tmdl(name, cols, measures, m_lines):
    out = [f"table {name}", ""]
    for mn, expr, fmt in measures:
        out += [f"\tmeasure '{mn}' = {expr}", f"\t\tformatString: {fmt}", ""]
    for cn, src, typ, extra in cols:
        out += [f"\tcolumn '{cn}'", f"\t\tdataType: {typ}", "\t\tsummarizeBy: none", f"\t\tsourceColumn: {src}"]
        out += [f"\t\t{e}" for e in extra] + [""]
    out += [f"\tpartition {name} = m", "\t\tmode: import", "\t\tsource =", m_block(m_lines), ""]
    return "\n".join(out)

w(SM / "definition.pbism", {"version": "4.0", "settings": {}})
w(SM / "definition" / "database.tmdl", "database\n\tcompatibilityLevel: 1567\n")
w(SM / "definition" / "model.tmdl", "\n".join([
    "model Model", "\tculture: en-US", "\tdefaultPowerBIDataSourceVersion: powerBI_V3", "\tsourceQueryCulture: en-US",
    "\tdataAccessOptions", "\t\tlegacyRedirects", "\t\treturnErrorValuesAsNull", "",
    "ref table Survey", "ref table ExpenseBreakdown", ""]))
w(SM / "definition" / "tables" / "Survey.tmdl", table_tmdl("Survey", SURVEY_COLS, SURVEY_MEASURES, survey_m))
w(SM / "definition" / "tables" / "ExpenseBreakdown.tmdl", table_tmdl("ExpenseBreakdown", EB_COLS, EB_MEASURES, eb_m))
w(SM / "definition" / "relationships.tmdl", "\n".join([
    "relationship ExpenseBreakdown_Survey", "\tfromColumn: ExpenseBreakdown.'Respondent ID'", "\ttoColumn: Survey.'Respondent ID'", ""]))

# ---------------- report (PBIR) ----------------
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/{}/1.0.0/schema.json"
FIELDS = {("Survey", c[0]): "Column" for c in SURVEY_COLS} | {("Survey", m[0]): "Measure" for m in SURVEY_MEASURES} \
    | {("ExpenseBreakdown", c[0]): "Column" for c in EB_COLS} | {("ExpenseBreakdown", m[0]): "Measure" for m in EB_MEASURES}

def field(entity, prop):
    kind = FIELDS[(entity, prop)]  # self-check: KeyError if the report references a missing field
    return {kind: {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}

def proj(entity, prop):
    return {"field": field(entity, prop), "queryRef": f"{entity}.{prop}", "nativeQueryRef": prop}

def lit(v):
    return {"expr": {"Literal": {"Value": v}}}

def title(text):
    return {"title": [{"properties": {"show": lit("true"), "text": lit(f"'{text}'")}}]}

def color(hex_):
    return {"solid": {"color": lit(f"'{hex_}'")}}

NAVY, INK, MUTED, PAGE_BG = "#1E1B4B", "#0F172A", "#64748B", "#F1F5F9"
# sidebar items sit on the navy panel: no white box, shadow or border
BARE = {"background": [{"properties": {"show": lit("false")}}], "dropShadow": [{"properties": {"show": lit("false")}}],
        "border": [{"properties": {"show": lit("false")}}],
        "padding": [{"properties": {s: lit("0D") for s in ("top", "bottom", "left", "right")}}]}

visuals = []
def visual(name, vtype, x, y, wdt, hgt, roles=None, title_text=None, objects=None, sort=None, container=None):
    v = {"visualType": vtype, "drillFilterOtherVisuals": True}
    if roles:
        v["query"] = {"queryState": {r: {"projections": [proj(*f) for f in fs]} for r, fs in roles.items()}}
        if sort:
            (ent, prop), direction = sort
            v["query"]["sortDefinition"] = {"sort": [{"field": field(ent, prop), "direction": direction}], "isDefaultSort": True}
    if objects:
        v["objects"] = objects
    vco = (title(title_text) if title_text else {}) | (container or {})
    if vco:
        v["visualContainerObjects"] = vco
    visuals.append({"$schema": SCHEMA.format("visualContainer"), "name": name,
                    "position": {"x": x, "y": y, "z": len(visuals), "width": wdt, "height": hgt, "tabOrder": len(visuals)},
                    "visual": v})

def text(name, x, y, wdt, hgt, runs, container):
    visual(name, "textbox", x, y, wdt, hgt, container=container, objects={"general": [{"properties": {"paragraphs": [
        {"textRuns": [{"value": t, "textStyle": {"fontSize": size, "color": c, **({"fontWeight": "bold"} if bold else {})}}]}
        for t, size, c, bold in runs]}}]})

# ---- left sidebar: navy panel (drawn first = lowest z), title, filters ----
SIDE_W = 240
text("sidebar", 0, 0, SIDE_W, 720, [("", "10pt", NAVY, False)],
     {"background": [{"properties": {"show": lit("true"), "color": color(NAVY), "transparency": lit("0D")}}],
      "dropShadow": [{"properties": {"show": lit("false")}}], "border": [{"properties": {"show": lit("false")}}]})
text("title", 20, 20, SIDE_W - 40, 96, [("💰 Student Wallet", "16pt", "#FFFFFF", True),
                                         ("Spending & budgeting survey of 79 college students", "9pt", "#C7D2FE", False)], BARE)
text("filters_label", 20, 128, SIDE_W - 40, 22, [("FILTERS", "8pt", "#A5B4FC", True)], BARE)
# checkbox lists, not dropdowns: one click to pick, built-in "Select all"
list_slicer = {"data": [{"properties": {"mode": lit("'Basic'")}}],
               "selection": [{"properties": {"selectAllCheckboxEnabled": lit("true"), "singleSelect": lit("false")}}],
               "header": [{"properties": {"fontColor": color(INK), "textSize": lit("10D")}}],
               "items": [{"properties": {"fontColor": color(INK), "textSize": lit("10D")}}]}
for i, (col, y, h) in enumerate([("Academic Year", 156, 168), ("Accommodation", 334, 146), ("Payment Mode", 490, 146)]):
    visual(f"slicer_{i}", "slicer", 16, y, SIDE_W - 32, h, {"Values": [("Survey", col)]}, objects=list_slicer)
text("note", 20, 640, SIDE_W - 40, 70, [("Ctrl+click to pick several. Click any bar to cross-filter. ₹ values are medians.",
                                         "8pt", "#A5B4FC", False)], BARE)

# ---- main area ----
X0, GAP = SIDE_W + 16, 12
COL = (1280 - 16 - X0 - 2 * GAP) // 4  # 4-column grid: wide charts span 2 columns
cx = lambda c: X0 + c * (COL + GAP)
WIDE = 2 * COL + GAP
card_w = (1280 - 16 - X0 - 4 * GAP) // 5
for i, m in enumerate(["Respondents", "Median Monthly Budget", "Median Monthly Spend", "Median Savings", "% Often Over Budget"]):
    visual(f"card_{i}", "card", X0 + i * (card_w + GAP), 16, card_w, 100, {"Values": [("Survey", m)]})

bar_style = {"labels": [{"properties": {"show": lit("true"), "color": color(INK)}}],
             "valueAxis": [{"properties": {"show": lit("false")}}],
             "categoryAxis": [{"properties": {"maxMarginFactor": lit("40L")}}]}  # room for "Sometimes" etc.
col_style = {"labels": [{"properties": {"show": lit("true"), "color": color(INK)}}],
             "valueAxis": [{"properties": {"gridlineShow": lit("false")}}]}
R2, R3, H2, H3 = 128, 422, 282, 282
visual("spend_by_category", "clusteredBarChart", cx(0), R2, WIDE, H2,
       {"Category": [("ExpenseBreakdown", "Category")], "Y": [("ExpenseBreakdown", "Median Spend")]},
       "Typical monthly spend by category (median ₹)", bar_style, (("ExpenseBreakdown", "Median Spend"), "Descending"))
visual("spend_by_accommodation", "clusteredColumnChart", cx(2), R2, COL, H2,
       {"Category": [("Survey", "Accommodation")], "Y": [("Survey", "Median Monthly Spend")]},
       "Spend by accommodation", col_style, (("Survey", "Median Monthly Spend"), "Descending"))
visual("payment_mode", "donutChart", cx(3), R2, COL, H2,
       {"Category": [("Survey", "Payment Mode")], "Y": [("Survey", "Respondents")]}, "Payment mode",
       {"legend": [{"properties": {"show": lit("false")}}]})  # slice labels already name each mode
visual("budget_vs_spend_year", "clusteredColumnChart", cx(0), R3, WIDE, H3,
       {"Category": [("Survey", "Academic Year")], "Y": [("Survey", "Median Monthly Budget"), ("Survey", "Median Monthly Spend")]},
       "Budget vs spend by academic year (median ₹)", col_style, (("Survey", "Academic Year"), "Ascending"))
visual("exceed_freq", "clusteredBarChart", cx(2), R3, COL, H3,
       {"Category": [("Survey", "Exceeds Budget")], "Y": [("Survey", "Respondents")]},
       "Goes over budget…", bar_style, (("Survey", "Exceeds Budget"), "Ascending"))
visual("under_freq", "clusteredBarChart", cx(3), R3, COL, H3,
       {"Category": [("Survey", "Stays Under Budget")], "Y": [("Survey", "Respondents")]},
       "Stays under budget…", bar_style, (("Survey", "Stays Under Budget"), "Ascending"))

D = RP / "definition"
w(RP / "definition.pbir", {"version": "4.0", "datasetReference": {"byPath": {"path": "../StudentWallet.SemanticModel"}}})
w(D / "version.json", {"$schema": SCHEMA.format("versionMetadata"), "version": "2.0.0"})
w(D / "report.json", {
    "$schema": SCHEMA.format("report"),
    "layoutOptimization": "None",
    "themeCollection": {"customTheme": {"name": "StudentWallet.json", "reportVersionAtImport": "5.59", "type": "RegisteredResources"}},
    "resourcePackages": [{"name": "RegisteredResources", "type": "RegisteredResources",
                          "items": [{"name": "StudentWallet.json", "path": "StudentWallet.json", "type": "CustomTheme"}]}],
})
w(RP / "StaticResources" / "RegisteredResources" / "StudentWallet.json", {
    "name": "Student Wallet",
    "dataColors": ["#6366F1", "#F59E0B", "#14B8A6", "#EC4899", "#0EA5E9", "#84CC16", "#8B5CF6", "#EF4444"],
    "background": "#FFFFFF", "foreground": INK, "tableAccent": "#6366F1",
    "visualStyles": {
        "*": {"*": {
            "title": [{"fontColor": {"solid": {"color": INK}}, "fontSize": 11, "bold": True}],
            "background": [{"show": True, "color": {"solid": {"color": "#FFFFFF"}}, "transparency": 0}],
            "border": [{"show": True, "color": {"solid": {"color": "#E2E8F0"}}, "radius": 12}],
            "dropShadow": [{"show": True}],
            "padding": [{"top": 10, "bottom": 10, "left": 12, "right": 12}],
            "categoryAxis": [{"labelColor": {"solid": {"color": MUTED}}, "fontSize": 9}],
            "valueAxis": [{"labelColor": {"solid": {"color": MUTED}}, "fontSize": 9}],
            "legend": [{"labelColor": {"solid": {"color": MUTED}}, "fontSize": 9}],
        }},
        "card": {"*": {
            "labels": [{"color": {"solid": {"color": NAVY}}, "fontSize": 26}],
            "categoryLabels": [{"color": {"solid": {"color": MUTED}}, "fontSize": 10}],
        }},
        "page": {"*": {
            "background": [{"color": {"solid": {"color": PAGE_BG}}, "transparency": 0}],
            "outspace": [{"color": {"solid": {"color": PAGE_BG}}, "transparency": 0}],
        }},
    },
})
w(D / "pages" / "pages.json", {"$schema": SCHEMA.format("pagesMetadata"), "pageOrder": ["overview"], "activePageName": "overview"})
w(D / "pages" / "overview" / "page.json", {"$schema": SCHEMA.format("page"), "name": "overview", "displayName": "Overview",
                                           "displayOption": "FitToPage", "height": 720, "width": 1280})
for v in visuals:
    w(D / "pages" / "overview" / "visuals" / v["name"] / "visual.json", v)
    assert v["position"]["x"] + v["position"]["width"] <= 1280 and v["position"]["y"] + v["position"]["height"] <= 720, v["name"]

w(HERE / "StudentWallet.pbip", {"version": "1.0", "artifacts": [{"report": {"path": "StudentWallet.Report"}}],
                                "settings": {"enableAutoRecovery": True}})
print(f"OK: {len(visuals)} visuals -> {HERE / 'StudentWallet.pbip'}")
