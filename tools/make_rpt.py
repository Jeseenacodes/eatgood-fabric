"""Generates the PBIR files for rpt_eatgood_sales (layout from report_mockup.png, scaled 2048x1152 -> 1280x720).
Edit this script, not the files in reports/: it deletes and rewrites that folder on every run.

Run from the project folder:
    python tools/make_rpt.py .
    fab import fabriclab_jes.Workspace/rpt_eatgood_sales.Report -i reports/rpt_eatgood_sales.Report -f
"""
import json, os, shutil, sys

ROOT = os.path.join(sys.argv[1], "reports", "rpt_eatgood_sales.Report")
MODEL_ID = "462a880c-bf04-45aa-a076-e286256b97e7"
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition"
BLUE, GREY, DARK, GREEN, RED, PAGE = "#2B7BE0", "#A6A6A6", "#252423", "#1E7B34", "#C62828", "#EEF0F3"
F = "fact_sales"

# ---------- small helpers for PBIR expressions ----------
def lit(v):
    if isinstance(v, bool):
        v = "true" if v else "false"
    elif isinstance(v, (int, float)):
        v = f"{v}D"
    else:
        v = f"'{v}'"
    return {"expr": {"Literal": {"Value": v}}}

def color(hex_):
    return {"solid": {"color": lit(hex_)}}

def measure(name, entity=F):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": name}}

def column(entity, name):
    return {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": name}}

def proj(field, display=None):
    kind = "Measure" if "Measure" in field else "Column"
    p = {"field": field, "queryRef": f'{field[kind]["Expression"]["SourceRef"]["Entity"]}.{field[kind]["Property"]}'}
    if display:
        p["displayName"] = display
    return p

def up_down(base):
    """Green when up, red when down: font colour from the model's '<base> % color' measure ("field value")."""
    return {"solid": {"color": {"expr": measure(f"{base} % color")}}}

def up_down_rule(pct):
    """Green >= 0, red < 0 as a rule on the % measure: the form a classic card colours correctly."""
    def case(kind, hex_):
        return {"Condition": {"Comparison": {"ComparisonKind": kind, "Left": measure(pct),
                                             "Right": {"Literal": {"Value": "0D"}}}},
                "Value": {"Literal": {"Value": f"'{hex_}'"}}}
    return {"solid": {"color": {"expr": {"Conditional": {"Cases": [case(2, GREEN), case(3, RED)],
                                                         "DefaultValue": {"Literal": {"Value": f"'{GREY}'"}}}}}}}

# Applies a field-value colour to every row/value, not once per column
EVERY_ROW = {"dataViewWildcard": {"matchingOption": 1}}

def props(**kw):
    return [{"properties": kw}]

FONT = "Segoe UI"

def container(title=None, background=True, pad=(6, 6)):
    """White tile with rounded corners (mockup); background=False for a visual laid on top of a tile."""
    o = {"background": props(show=lit(background), color=color("#FFFFFF"), transparency=lit(0)),
         "border": props(show=lit(background), color=color("#FFFFFF"), radius=lit(8)),
         "dropShadow": props(show=lit(False)),
         "padding": props(top=lit(pad[0]), bottom=lit(pad[1]), left=lit(10), right=lit(10))}
    o["title"] = props(show=lit(True), text=lit(title), fontSize=lit(13), fontColor=color(DARK), bold=lit(False),
                       fontFamily=lit("Segoe UI Semibold")) if title else props(show=lit(False))
    return o

def text_line(name, x, y, w, h, field, size, font_color, title=None, background=False, pad=(0, 0)):
    """One left-aligned line of measure text: a multi-row card without label, bar or outline."""
    add(name, x, y, w, h, {
        "visualType": "multiRowCard",
        "query": {"queryState": {"Values": {"projections": [proj(field)]}}},
        "objects": {"dataLabels": [{"properties": {"fontSize": lit(size), "fontFamily": lit(FONT)}},
                                   {"properties": {"color": font_color}, "selector": {"data": [EVERY_ROW]}}],
                    "categoryLabels": props(show=lit(False)),
                    "cardTitle": props(show=lit(False)),
                    "card": props(barShow=lit(False), outline=lit("None"), cardPadding=lit(0),
                                  cardBackground=color("#FFFFFF"), transparency=lit(100))},
        "visualContainerObjects": container(title, background=background, pad=pad)})

def not_blank(entity, col):
    """Visual filter: hide Direct Lake's empty 'unknown' row."""
    return {"filters": [{"name": f"nb_{col}", "field": column(entity, col), "type": "Advanced",
                         "filter": {"Version": 2, "From": [{"Name": "t", "Entity": entity, "Type": 0}],
                                    "Where": [{"Condition": {"Not": {"Expression": {"Comparison": {
                                        "ComparisonKind": 0,
                                        "Left": {"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": col}},
                                        "Right": {"Literal": {"Value": "null"}}}}}}}]}}]}

visuals = []          # (page, visual) pairs
page = "sales"        # page the next add() goes on

def add(name, x, y, w, h, visual, filters=None, z=None):
    v = {"$schema": f"{SCHEMA}/visualContainer/2.0.0/schema.json", "name": name,
         "position": {"x": x, "y": y, "z": z if z is not None else len(visuals) * 100, "width": w, "height": h,
                      "tabOrder": len(visuals) * 100},
         "visual": visual}
    if filters:
        v["filterConfig"] = filters
    visuals.append((page, v))

def sort_desc(field):
    return {"sort": [{"field": field, "direction": "Descending"}]}

# ---------- header ----------
add("hdrTitle", 12, 12, 838, 64, {
    "visualType": "textbox",
    "objects": {"general": [{"properties": {"paragraphs": [{"textRuns": [{
        "value": "Eat Good · Sales performance",
        "textStyle": {"fontSize": "16pt", "fontFamily": "Segoe UI Semibold", "color": DARK}}]}]}}]},
    "visualContainerObjects": container()})
# Left-aligned under the title (a classic card would centre it)
text_line("hdrPeriod", 14, 46, 834, 26, measure("Period text"), 11, color("#605E5C"))

def slicer(name, x, entity, col, title, selected=None):
    objects = {"data": props(mode=lit("Dropdown")),
               "header": props(show=lit(True), text=lit(title), fontColor=color(DARK), textSize=lit(12),
                               fontFamily=lit("Segoe UI Semibold")),
               "items": props(fontColor=color("#605E5C"), textSize=lit(11), fontFamily=lit(FONT)),
               "selection": props(strictSingleSelect=lit(True)) if selected else props(selectAllCheckboxEnabled=lit(True))}
    if selected:
        objects["general"] = [{"properties": {"filter": {"filter": {
            "Version": 2, "From": [{"Name": "t", "Entity": entity, "Type": 0}],
            "Where": [{"Condition": {"In": {
                "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": col}}],
                "Values": [[{"Literal": {"Value": f"'{selected}'"}}]]}}}]}}}}]
    add(name, x, 12, 196, 64, {
        "visualType": "slicer",
        "query": {"queryState": {"Values": {"projections": [proj(column(entity, col))]}}},
        "objects": objects,
        "visualContainerObjects": container()}, filters=not_blank(entity, col))

slicer("slMonth", 862, "dim_date", "month_label", "Month", selected="Latest month")
slicer("slCity", 1070, "dim_kitchen", "city", "City")

# ---------- KPI tiles: the tile is the title + "▲ 10.2%  vs previous month" line; the big value sits on top ----------
kpis = [("Revenue", "Revenue (₹ crore)"), ("Delivered orders", "Delivered orders"),
        ("Avg order value", "Avg order value"), ("Items per order", "Items per order")]
for i, (title, value) in enumerate(kpis):
    x, w = 12 + i * 315, 302
    # Tile: white box with the title (a multi-row card can't be coloured, so the line is a classic card below)
    add(f"kpiTile{i}", x, 88, w, 108, {
        "visualType": "textbox",
        "objects": {"general": [{"properties": {"paragraphs": [{"textRuns": [{
            "value": title, "textStyle": {"fontSize": "13pt", "fontFamily": "Segoe UI Semibold", "color": DARK}}]}]}}]},
        "visualContainerObjects": container(pad=(6, 6))})
    # Narrow, so the centred text of a classic card sits on the left like the mockup
    add(f"kpiLine{i}", x + 4, 114, 196, 24, {
        "visualType": "card",
        "query": {"queryState": {"Values": {"projections": [proj(measure(f"{title} vs PM label"))]}}},
        "objects": {"labels": props(fontSize=lit(11), fontFamily=lit(FONT), color=up_down_rule(f"{title} % vs PM")),
                    "categoryLabels": props(show=lit(False))},
        "visualContainerObjects": container(background=False, pad=(0, 0))})
    add(f"kpiVal{i}", x, 140, w, 54, {
        "visualType": "card",
        "query": {"queryState": {"Values": {"projections": [proj(measure(value))]}}},
        "objects": {"labels": props(fontSize=lit(30), color=color(DARK), labelDisplayUnits=lit(1),
                                    fontFamily=lit(FONT)),
                    "categoryLabels": props(show=lit(False))},
        "visualContainerObjects": container(background=False, pad=(0, 0))})

# ---------- daily revenue + 7-day average ----------
daily, avg7 = measure("Revenue (₹ lakh)"), measure("Revenue 7-day avg (₹ lakh)")
add("chDaily", 12, 208, 756, 252, {
    "visualType": "lineChart",
    "query": {"queryState": {
        "Category": {"projections": [proj(column("dim_date", "day"))]},   # "day 1 … day 29" (format on the column)
        "Y": {"projections": [proj(daily, "Daily revenue"), proj(avg7, "7-day average")]}}},
    "objects": {
        "dataPoint": [{"properties": {"fill": color(GREY)}, "selector": {"metadata": f"{F}.Revenue (₹ lakh)"}},
                      {"properties": {"fill": color(BLUE)}, "selector": {"metadata": f"{F}.Revenue 7-day avg (₹ lakh)"}}],
        "lineStyles": [{"properties": {"strokeWidth": lit(2)}, "selector": {"metadata": f"{F}.Revenue (₹ lakh)"}},
                       {"properties": {"strokeWidth": lit(3)}, "selector": {"metadata": f"{F}.Revenue 7-day avg (₹ lakh)"}}],
        "legend": props(show=lit(True), position=lit("TopLeft"), showTitle=lit(False), fontSize=lit(10),
                        labelColor=color("#605E5C"), fontFamily=lit(FONT), legendMarkerRendering=lit("markerOnly")),
        "categoryAxis": props(showAxisTitle=lit(False), gridlineShow=lit(False), axisType=lit("Scalar"),
                              labelColor=color("#605E5C"), fontFamily=lit(FONT), fontSize=lit(10)),
        "valueAxis": props(showAxisTitle=lit(False), gridlineStyle=lit("dotted"), labelPrecision=lit(0),
                           labelColor=color("#605E5C"), fontFamily=lit(FONT), fontSize=lit(10))},
    "visualContainerObjects": container("Daily revenue and 7-day average (₹ lakh)")})

# ---------- tables ----------
def table(name, x, y, w, h, title, cols, pct_field, grey_refs):
    """Mockup style: plain header with a blue line under it, grey/white bands, numbers in grey, vs prior red/green."""
    values = [{"properties": {"backColorPrimary": color("#F2F3F5"), "backColorSecondary": color("#FFFFFF"),
                              "fontColorPrimary": color(DARK), "fontColorSecondary": color(DARK),
                              "fontSize": lit(11), "fontFamily": lit(FONT), "outline": lit("None")}},
              {"properties": {"fontColor": up_down("Revenue")},
               "selector": {"data": [EVERY_ROW], "metadata": f"{F}.{pct_field['Measure']['Property']}"}}]
    values += [{"properties": {"fontColor": color("#7F7F7F")}, "selector": {"metadata": ref}} for ref in grey_refs]
    add(name, x, y, w, h, {
        "visualType": "tableEx",
        "query": {"queryState": {"Values": {"projections": cols}}, "sortDefinition": sort_desc(daily)},
        "objects": {
            "values": values,
            "total": props(totals=lit(False)),
            "columnHeaders": props(fontColor=color(DARK), backColor=color("#FFFFFF"), bold=lit(False),
                                   fontSize=lit(11), fontFamily=lit("Segoe UI Semibold"), outline=lit("BottomOnly")),
            "grid": props(gridHorizontal=lit(False), gridVertical=lit(False), outlineColor=color(BLUE),
                          outlineWeight=lit(2), rowPadding=lit(6))},
        "visualContainerObjects": container(title)})

rev_pct = measure("Revenue % vs PM")
table("tbCities", 780, 208, 488, 252, "Cities · selected month", [
    proj(column("dim_kitchen", "city"), "City"), proj(daily, "Revenue"), proj(rev_pct, "vs prior"),
    proj(measure("Delivered orders"), "Orders"), proj(measure("Avg order value"), "AOV")], rev_pct,
    [f"{F}.Revenue (₹ lakh)", f"{F}.Delivered orders", f"{F}.Avg order value"])
add("tbCitiesNote", 790, 420, 470, 30, {
    "visualType": "textbox",
    "objects": {"general": [{"properties": {"paragraphs": [{"textRuns": [{
        "value": "Sorted by revenue. vs prior = change vs the same days of the previous month",
        "textStyle": {"fontSize": "10pt", "fontFamily": FONT, "color": BLUE}}]}]}}]},
    "visualContainerObjects": container(background=False)})

add("chChannels", 12, 472, 368, 236, {
    "visualType": "clusteredBarChart",
    "query": {"queryState": {
        "Category": {"projections": [proj(column("dim_channel", "channel_name"))]},
        "Y": {"projections": [proj(daily, "Revenue")]}},
        "sortDefinition": sort_desc(daily)},
    "objects": {"dataPoint": props(fill=color(BLUE)),
                "labels": props(show=lit(True), color=color("#605E5C"), labelPrecision=lit(0),
                                fontFamily=lit(FONT), fontSize=lit(11)),
                "categoryAxis": props(showAxisTitle=lit(False), labelColor=color("#605E5C"),
                                      fontFamily=lit(FONT), fontSize=lit(11)),
                "valueAxis": props(show=lit(False), gridlineShow=lit(False))},
    "visualContainerObjects": container("Channels · selected month (₹ lakh)")})

table("tbItems", 392, 472, 876, 236, "Menu items · selected month", [
    proj(column("dim_menu_item", "item_name"), "Menu item"), proj(column("dim_menu_item", "menu_line"), "Line"),
    proj(daily, "Revenue"), proj(rev_pct, "vs prior"), proj(measure("Delivered orders"), "Orders")], rev_pct,
    [f"{F}.Revenue (₹ lakh)", f"{F}.Delivered orders"])

# ---------- page 2: Revenue by month (no slicers, so every month shows; live after each pl_daily run) ----------
page = "months"
month_col = column("dim_date", "month_name_year")
add("tbMonths", 12, 12, 620, 260, {
    "visualType": "tableEx",
    "query": {"queryState": {"Values": {"projections": [
        proj(month_col, "Month"), proj(measure("Revenue"), "Revenue"), proj(measure("Delivered orders"), "Delivered orders")]}},
        # month_name_year sorts by month_key, so this is calendar order
        "sortDefinition": {"sort": [{"field": month_col, "direction": "Ascending"}]}},
    "objects": {
        "values": [{"properties": {"backColorPrimary": color("#F2F3F5"), "backColorSecondary": color("#FFFFFF"),
                                   "fontColorPrimary": color(DARK), "fontColorSecondary": color(DARK),
                                   "fontSize": lit(12), "fontFamily": lit(FONT), "outline": lit("None")}}],
        "total": props(totals=lit(True), fontSize=lit(12), fontFamily=lit("Segoe UI Semibold"),
                       fontColor=color(DARK), backColor=color("#FFFFFF"), outline=lit("TopOnly")),
        "columnHeaders": props(fontColor=color(DARK), backColor=color("#FFFFFF"), fontSize=lit(12),
                               fontFamily=lit("Segoe UI Semibold"), outline=lit("BottomOnly")),
        "grid": props(gridHorizontal=lit(False), gridVertical=lit(False), outlineColor=color(BLUE),
                      outlineWeight=lit(2), rowPadding=lit(8))},
    "visualContainerObjects": container("Revenue by month")}, filters=not_blank("dim_date", "month_name_year"))

# ---------- theme, report, pages ----------
theme = {
    "name": "EatGood",
    "dataColors": [BLUE, GREY, "#6E6E6E", "#C8C8C8", "#4A4A4A", "#8FB8EE"],
    "background": "#FFFFFF", "foreground": DARK, "tableAccent": BLUE,
    "good": GREEN, "bad": RED, "neutral": GREY,
    "textClasses": {"label": {"fontFace": "Segoe UI", "color": DARK}},
    "visualStyles": {
        "page": {"*": {"background": [{"color": {"solid": {"color": PAGE}}, "transparency": 0}],
                       "outspace": [{"color": {"solid": {"color": PAGE}}}]}}}}

files = {
    "definition.pbir": {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
                        "version": "4.0",
                        "datasetReference": {"byConnection": {"connectionString": f"semanticmodelid={MODEL_ID}"}}},
    "definition/version.json": {"$schema": f"{SCHEMA}/versionMetadata/1.0.0/schema.json", "version": "2.0.0"},
    "definition/report.json": {
        "$schema": f"{SCHEMA}/report/3.1.0/schema.json",
        "themeCollection": {
            "baseTheme": {"name": "CY25SU12", "reportVersionAtImport": {"visual": "2.5.0", "report": "3.1.0", "page": "2.3.0"},
                          "type": "SharedResources"},
            "customTheme": {"name": "EatGood.json", "reportVersionAtImport": {"visual": "2.5.0", "report": "3.1.0", "page": "2.3.0"},
                            "type": "RegisteredResources"}},
        "resourcePackages": [
            {"name": "SharedResources", "type": "SharedResources",
             "items": [{"name": "CY25SU12", "path": "BaseThemes/CY25SU12.json", "type": "BaseTheme"}]},
            {"name": "RegisteredResources", "type": "RegisteredResources",
             "items": [{"name": "EatGood.json", "path": "EatGood.json", "type": "CustomTheme"}]}],
        "settings": {"useStylableVisualContainerHeader": True, "defaultFilterActionIsDataFilter": True}},
    "definition/pages/pages.json": {"$schema": f"{SCHEMA}/pagesMetadata/1.0.0/schema.json",
                                    "pageOrder": ["sales", "months"], "activePageName": "sales"},
    "StaticResources/RegisteredResources/EatGood.json": theme,
}
for name, display in [("sales", "Sales performance"), ("months", "Revenue by month")]:
    files[f"definition/pages/{name}/page.json"] = {"$schema": f"{SCHEMA}/page/2.0.0/schema.json", "name": name,
                                                   "displayName": display, "displayOption": "FitToPage",
                                                   "height": 720, "width": 1280}
for pg, v in visuals:
    files[f"definition/pages/{pg}/visuals/{v['name']}/visual.json"] = v

shutil.rmtree(ROOT, ignore_errors=True)
for rel, content in files.items():
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(content, f, indent=2, ensure_ascii=False)
print(f"wrote {len(files)} files, {len(visuals)} visuals")
