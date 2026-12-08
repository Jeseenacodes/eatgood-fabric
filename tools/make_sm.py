"""Generates the TMDL files for sm_eatgood_sales into semantic_models/. Edit this script, not the .tmdl files.

Run from the project folder:
    python tools/make_sm.py .
    fab import fabriclab_jes.Workspace/sm_eatgood_sales.SemanticModel -i semantic_models/sm_eatgood_sales.SemanticModel -f
Then refresh (frame) the model. If only the capitalisation of a value changed, run a "clearValues" refresh first.
"""
import os, sys, json

root = os.path.join(sys.argv[1], "semantic_models", "sm_eatgood_sales.SemanticModel")
WS, LH = "956d7849-aa4d-459d-bf9c-90fafd236d80", "bfc19cf8-3a4f-41ba-a9d8-09caabb8e2b8"
SRC = "'DirectLake - lh_gold'"
T = "\t"


def col(name, dtype, hidden=False, fmt=None, summarize="none", key=False, sort=None):
    lines = [f"{T}column {name}", f"{T*2}dataType: {dtype}"]
    if key:
        lines.append(f"{T*2}isKey")
    if hidden:
        lines.append(f"{T*2}isHidden")
    if fmt:
        lines.append(f"{T*2}formatString: {fmt}")
    lines.append(f"{T*2}summarizeBy: {summarize}")
    lines.append(f"{T*2}sourceColumn: {name}")
    if sort:
        lines.append(f"{T*2}sortByColumn: {sort}")
    return "\n".join(lines) + "\n"


def partition(table):
    return (f"{T}partition {table} = entity\n{T*2}mode: directLake\n{T*2}source\n"
            f"{T*3}entityName: {table}\n{T*3}expressionSource: {SRC}\n")


def table(name, desc, body, extra=""):
    return f"/// {desc}\ntable {name}\n{extra}\n" + "\n".join(body) + "\n" + partition(name)


def measure(name, dax, fmt, desc):
    if "\n" in dax:
        dax = "\n" + "\n".join(T * 3 + l for l in dax.strip().splitlines())
    else:
        dax = " " + dax
    return f"{T}/// {desc}\n{T}measure '{name}' ={dax}\n{T*2}formatString: {fmt}\n"


def pct_vs_pm(base):
    # Anchor = last date in view; dim_date stops at the last sale, so the current month is month-to-date
    return f"""
VAR _end = MAX ( 'dim_date'[date] )
VAR _start = DATE ( YEAR ( _end ), MONTH ( _end ), 1 )
VAR _prevStart = EDATE ( _start, -1 )
VAR _prevEnd = IF ( _end = EOMONTH ( _end, 0 ), EOMONTH ( _prevStart, 0 ), EDATE ( _end, -1 ) )
VAR _current = CALCULATE ( [{base}], DATESBETWEEN ( 'dim_date'[date], _start, _end ) )
VAR _previous = CALCULATE ( [{base}], DATESBETWEEN ( 'dim_date'[date], _prevStart, _prevEnd ) )
RETURN
    IF ( NOT ISBLANK ( _end ), DIVIDE ( _current - _previous, _previous ) )
"""


PM_DESC = ("% change vs previous month. A finished month is compared with the whole previous month; "
           "the month of the last sale compares day 1 to the last sale with day 1 to the same day of the previous month.")
measures = [
    measure("Revenue", "SUM ( 'fact_sales'[revenue_rupees] )", "#,0.00",
            "Food sales in rupees: line amounts of delivered orders, before discount."),
    measure("Delivered orders", "DISTINCTCOUNT ( 'fact_sales'[order_id] )", "#,0",
            "Number of delivered orders that have at least one good line."),
    measure("Avg order value", "DIVIDE ( [Revenue], [Delivered orders] )", "₹#,0",
            "Revenue per delivered order, in rupees."),
    measure("Items per order", "DIVIDE ( SUM ( 'fact_sales'[quantity] ), [Delivered orders] )", "0.00",
            "Items (quantity) per delivered order."),
] + [measure(f"{b} % vs PM", pct_vs_pm(b), "+0.0%;-0.0%;0.0%", PM_DESC)
     for b in ["Revenue", "Delivered orders", "Avg order value", "Items per order"]] + [
    # Card line "▲ 10.2%  vs previous month": the arrow and the words need text, a format string can't do both
    measure(f"{b} vs PM label", f"""
VAR _p = [{b} % vs PM]
RETURN
    IF ( NOT ISBLANK ( _p ), IF ( _p >= 0, "▲ ", "▼ " ) & FORMAT ( ABS ( _p ), "0.0%" ) & "  vs previous month" )
""", "General", f"KPI card line: arrow and {b} % vs PM, with 'vs previous month'.")
     for b in ["Revenue", "Delivered orders", "Avg order value", "Items per order"]] + [
    # Font colour for "vs prior" and the KPI line: green up (or flat), red down
    measure(f"{b} % color", f"""
VAR _p = [{b} % vs PM]
RETURN
    IF ( NOT ISBLANK ( _p ), IF ( _p >= 0, "#1E7B34", "#C62828" ) )
""", "General", f"Report colour for {b} % vs PM: green when up, red when down.")
     for b in ["Revenue", "Delivered orders", "Avg order value", "Items per order"]] + [
    measure("Revenue (₹ crore)", "DIVIDE ( [Revenue], 1e7 )", r"₹#,0.00 \C\r", "Revenue in crore (1 crore = 1,00,00,000 rupees)."),
    measure("Revenue (₹ lakh)", "DIVIDE ( [Revenue], 1e5 )", r"₹#,0.0 \L", "Revenue in lakh (1 lakh = 1,00,000 rupees)."),
    measure("Revenue 7-day avg (₹ lakh)", """
VAR _day = MAX ( 'dim_date'[date] )
RETURN
    DIVIDE ( AVERAGEX ( DATESINPERIOD ( 'dim_date'[date], _day, -7, DAY ), [Revenue] ), 1e5 )
""", r"₹#,0.0 \L", "Average daily revenue over the 7 days ending on the day shown, in lakh."),
    measure("Period text", """
VAR _end = MAX ( 'dim_date'[date] )
VAR _start = DATE ( YEAR ( _end ), MONTH ( _end ), 1 )
VAR _isFull = _end = EOMONTH ( _end, 0 )
VAR _prevStart = EDATE ( _start, -1 )
VAR _lastSale = CALCULATE ( MAX ( 'dim_date'[date] ), REMOVEFILTERS ( 'dim_date' ) )
VAR _shown =
    FORMAT ( _start, "MMMM yyyy" )
        & IF ( NOT _isFull, " (1–" & DAY ( _end ) & " " & FORMAT ( _end, "MMM" ) & ")" )
VAR _compared =
    IF (
        _isFull,
        FORMAT ( _prevStart, "MMMM yyyy" ),
        "1–" & DAY ( EDATE ( _end, -1 ) ) & " " & FORMAT ( _prevStart, "MMM yyyy" )
    )
RETURN
    IF (
        NOT ISBLANK ( _end ),
        "Showing " & _shown & " · compared with " & _compared & " · data through " & FORMAT ( _lastSale, "d MMM yyyy" )
    )
""", "General", "Header line: the month shown, what it is compared with, and the last date in the data."),
]

files = {
    "definition.pbism": json.dumps({"version": "4.0", "settings": {}}, indent=2) + "\n",
    "definition/database.tmdl": "database sm_eatgood_sales\n\tcompatibilityLevel: 1604\n",
    "definition/model.tmdl": ("model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n"
                              "\tdiscourageImplicitMeasures\n\n"
                              + "".join(f"ref table {t}\n" for t in
                                        ["fact_sales", "dim_kitchen", "dim_channel", "dim_menu_item", "dim_date"])),
    "definition/expressions.tmdl": (f"expression {SRC} =\n\t\tlet\n"
                                    f"\t\t    Source = AzureStorage.DataLake(\"https://onelake.dfs.fabric.microsoft.com/{WS}/{LH}\", [HierarchicalNavigation=true])\n"
                                    "\t\tin\n\t\t    Source\n"),
    "definition/tables/fact_sales.tmdl": table("fact_sales", "Sales: one row per line of a delivered order.",
        measures + [
            col("order_id", "int64", hidden=True),
            col("business_date", "dateTime", hidden=True, fmt="yyyy-mm-dd"),
            col("kitchen_id", "int64", hidden=True),
            col("channel_id", "int64", hidden=True),
            col("item_id", "int64", hidden=True),
            col("quantity", "int64", hidden=True, fmt="#,0", summarize="sum"),
            col("revenue_rupees", "decimal", hidden=True, fmt="#,0.00", summarize="sum"),
            col("_loaded_at", "dateTime", hidden=True),
        ]),
    "definition/tables/dim_kitchen.tmdl": table("dim_kitchen", "One row per kitchen, with its city (one of the four).", [
        col("kitchen_id", "int64", hidden=True),
        col("city", "string"),
        col("city_id", "int64", hidden=True),
        col("region", "string"),
        col("location_type", "string"),
        col("capacity_tier", "string"),
        col("opened_date", "dateTime", fmt="yyyy-mm-dd"),
        col("serves_fresh", "int64"),
    ]),
    "definition/tables/dim_channel.tmdl": table("dim_channel", "One row per sales channel.", [
        col("channel_id", "int64", hidden=True),
        col("channel_name", "string"),
    ]),
    "definition/tables/dim_menu_item.tmdl": table("dim_menu_item",
        "One row per menu item; item_id -1 is 'Unknown item' (sold, no longer on the menu).", [
        col("item_id", "int64", hidden=True),
        col("item_name", "string"),
        col("menu_line", "string"),
        col("category", "string"),
        col("price_rupees", "decimal", fmt="#,0.00"),
        col("is_veg", "int64"),
    ]),
    "definition/tables/dim_date.tmdl": table("dim_date", "One row per date, from the first to the last sale.", [
        col("date", "dateTime", key=True, fmt="yyyy-mm-dd"),
        col("year", "int64", fmt="0"),
        col("month", "int64", fmt="0"),
        col("month_name", "string", sort="month"),
        col("day", "int64", fmt=r"\d\a\y 0"),
        col("day_name", "string"),
        col("is_weekend", "boolean"),
        col("month_key", "int64", hidden=True, fmt="0"),
        col("month_label", "string", sort="month_key"),
        col("month_name_year", "string", sort="month_key"),
    ], extra="\tdataCategory: Time\n"),
    "definition/relationships.tmdl": "".join(
        f"relationship 'fact_sales to {d}'\n\tfromColumn: fact_sales.{fc}\n\ttoColumn: {d}.{tc}\n\n"
        for fc, d, tc in [("business_date", "dim_date", "date"), ("kitchen_id", "dim_kitchen", "kitchen_id"),
                          ("channel_id", "dim_channel", "channel_id"), ("item_id", "dim_menu_item", "item_id")]),
}

for rel, text in files.items():
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("wrote", rel)
