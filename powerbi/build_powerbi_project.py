import csv
import json
import shutil
import uuid
from pathlib import Path


POWERBI_DIR = Path(__file__).resolve().parent
ROOT = POWERBI_DIR.parent
PROJECT = POWERBI_DIR / "Ecommerce_Analytics"
MODEL = PROJECT / "Ecommerce_Analytics.SemanticModel"
REPORT = PROJECT / "Ecommerce_Analytics.Report"
DATA = PROJECT / "Data"

TABLES = {
    "orders_clean": {
        "source": ROOT / "data" / "processed" / "orders_clean.csv",
        "columns": [
            ("order_id", "string", "text"),
            ("customer_id", "string", "text"),
            ("order_purchase_timestamp", "dateTime", "datetime"),
            ("order_approved_at", "dateTime", "datetime"),
            ("order_delivered_customer_date", "dateTime", "datetime"),
            ("order_estimated_delivery_date", "dateTime", "datetime"),
            ("order_status", "string", "text"),
            ("delivery_days", "double", "number"),
            ("is_late", "double", "number"),
            ("purchase_month", "string", "text"),
        ],
    },
    "order_items_clean": {
        "source": ROOT / "data" / "processed" / "order_items_clean.csv",
        "columns": [
            ("order_id", "string", "text"),
            ("product_category", "string", "text"),
            ("price", "decimal", "currency"),
            ("freight_value", "decimal", "currency"),
            ("seller_id", "int64", "int64"),
        ],
    },
    "order_reviews_clean": {
        "source": ROOT / "data" / "processed" / "order_reviews_clean.csv",
        "columns": [
            ("order_id", "string", "text"),
            ("review_score", "int64", "int64"),
        ],
    },
    "category_performance": {
        "source": ROOT / "reports" / "category_performance.csv",
        "columns": [
            ("product_category", "string", "text"),
            ("product_revenue", "decimal", "currency"),
            ("units", "int64", "int64"),
        ],
    },
    "customer_frequency": {
        "source": ROOT / "reports" / "customer_frequency.csv",
        "columns": [
            ("customer_id", "string", "text"),
            ("order_count", "int64", "int64"),
            ("first_order", "dateTime", "datetime"),
            ("last_order", "dateTime", "datetime"),
            ("customer_type", "string", "text"),
        ],
    },
    "delivery_summary": {
        "source": ROOT / "reports" / "delivery_summary.csv",
        "columns": [
            ("eligible_delivered_orders", "int64", "int64"),
            ("average_delivery_days", "double", "number"),
            ("late_delivery_count", "int64", "int64"),
            ("late_delivery_pct", "double", "number"),
        ],
    },
    "monthly_kpis": {
        "source": ROOT / "reports" / "monthly_kpis.csv",
        "columns": [
            ("month", "string", "text"),
            ("orders", "int64", "int64"),
            ("product_revenue", "decimal", "currency"),
        ],
    },
}

MEASURES = {
    "orders_clean": [
        ("Orders", "DISTINCTCOUNT(orders_clean[order_id])", "#,0"),
        ("Customers", "DISTINCTCOUNT(orders_clean[customer_id])", "#,0"),
        (
            "Average Order Value",
            "DIVIDE([Product Revenue], [Orders])",
            '"$"#,0.00',
        ),
        (
            "Repeat Customers",
            "COUNTROWS(FILTER(VALUES(orders_clean[customer_id]), "
            "CALCULATE(DISTINCTCOUNT(orders_clean[order_id])) > 1))",
            "#,0",
        ),
        (
            "Repeat Customer %",
            "DIVIDE([Repeat Customers], [Customers])",
            "0.0%",
        ),
        (
            "One-Time Customers",
            "[Customers] - [Repeat Customers]",
            "#,0",
        ),
        (
            "Average Delivery Days",
            "AVERAGEX(FILTER(orders_clean, "
            'orders_clean[order_status] = "delivered" && '
            "NOT(ISBLANK(orders_clean[order_delivered_customer_date])) && "
            "NOT(ISBLANK(orders_clean[order_estimated_delivery_date]))), "
            "orders_clean[delivery_days])",
            "0.0",
        ),
        (
            "Eligible Delivered Orders",
            "COUNTROWS(FILTER(orders_clean, "
            'orders_clean[order_status] = "delivered" && '
            "NOT(ISBLANK(orders_clean[order_delivered_customer_date])) && "
            "NOT(ISBLANK(orders_clean[order_estimated_delivery_date]))))",
            "#,0",
        ),
        (
            "Late Delivered Orders",
            "COUNTROWS(FILTER(orders_clean, "
            'orders_clean[order_status] = "delivered" && '
            "NOT(ISBLANK(orders_clean[order_delivered_customer_date])) && "
            "NOT(ISBLANK(orders_clean[order_estimated_delivery_date])) && "
            "orders_clean[order_delivered_customer_date] > "
            "orders_clean[order_estimated_delivery_date]))",
            "#,0",
        ),
        (
            "Late Delivery %",
            "DIVIDE([Late Delivered Orders], [Eligible Delivered Orders])",
            "0.0%",
        ),
    ],
    "order_items_clean": [
        ("Product Revenue", "SUM(order_items_clean[price])", '"$"#,0.00'),
        ("Freight Value", "SUM(order_items_clean[freight_value])", '"$"#,0.00'),
        ("Item Lines", "COUNTROWS(order_items_clean)", "#,0"),
    ],
    "customer_frequency": [
        (
            "Customer Count",
            "DISTINCTCOUNT(customer_frequency[customer_id])",
            "#,0",
        ),
    ],
    "monthly_kpis": [
        (
            "Monthly Revenue",
            "SUM(monthly_kpis[product_revenue])",
            '"$"#,0.00',
        ),
        ("Monthly Orders", "SUM(monthly_kpis[orders])", "#,0"),
    ],
    "category_performance": [
        (
            "Category Revenue",
            "SUM(category_performance[product_revenue])",
            '"$"#,0.00',
        ),
        (
            "Category Item Lines",
            "SUM(category_performance[units])",
            "#,0",
        ),
    ],
    "order_reviews_clean": [
        ("Average Review", "AVERAGE(order_reviews_clean[review_score])", "0.0"),
        ("Review Count", "COUNTROWS(order_reviews_clean)", "#,0"),
    ],
    "delivery_reviews": [
        (
            "Delivery Days by Review",
            "AVERAGE(delivery_reviews[delivery_days])",
            "0.0",
        ),
    ],
}


def write_text(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8", newline="\n")


def safe_name(name):
    return "".join(char for char in name if char.isalnum())[:20]


def read_headers(path):
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return next(csv.reader(stream))


def m_type(semantic_type):
    return {
        "text": "type text",
        "datetime": "type datetime",
        "number": "type number",
        "int64": "Int64.Type",
        "currency": "Currency.Type",
    }[semantic_type]


def power_query_source(table_name, spec):
    file_name = spec["source"].name
    type_rows = []
    for column, _, query_type in spec["columns"]:
        type_rows.append(f'{{"{column}", {m_type(query_type)}}}')
        if table_name == "orders_clean" and column == "purchase_month":
            type_rows.pop()
    types = ",\n            ".join(type_rows)
    steps = [
        "let",
        f'    Source = Csv.Document(File.Contents(DataFolder & "\\{file_name}"), '
        "[Delimiter = \",\", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),",
        "    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),",
        f"    Typed = Table.TransformColumnTypes(Headers, {{{types}}}, \"en-US\")",
    ]
    if table_name == "orders_clean":
        steps[-1] += ","
        steps.extend(
            [
                '    AddedMonth = Table.AddColumn(Typed, "purchase_month", '
                'each Date.ToText(DateTime.Date([order_purchase_timestamp]), "yyyy-MM"), type text)',
                "in",
                "    AddedMonth",
            ]
        )
    else:
        steps.extend(["in", "    Typed"])
    return "\n".join(steps)


def tmdl_table(name, columns, query, measures=(), partition_name=None):
    lines = [f"table {name}", ""]
    for measure_name, expression, format_string in measures:
        lines.extend(
            [
                f"    measure '{measure_name}' = {expression}",
                f"        formatString: {format_string}",
                "",
            ]
        )
    for column_name, data_type, _ in columns:
        lines.extend(
            [
                f"    column {column_name}",
                f"        dataType: {data_type}",
                "        summarizeBy: none",
                f"        sourceColumn: {column_name}",
                "",
            ]
        )
    lines.extend(
        [
            f"    partition '{partition_name or name}' = m",
            "        mode: import",
            "        source = ```",
        ]
    )
    lines.extend(f"            {line}" for line in query.splitlines())
    lines.extend(["        ```", ""])
    return "\n".join(lines)


def field_expr(table, column=None, measure=None):
    if column is not None:
        return {
            "Column": {
                "Expression": {"SourceRef": {"Source": table}},
                "Property": column,
            }
        }
    return {
        "Measure": {
            "Expression": {"SourceRef": {"Source": table}},
            "Property": measure,
        }
    }


def make_visual(visual_type, x, y, width, height, fields):
    query_state = {}
    for role, table, column, measure in fields:
        native_name = column or measure
        query_ref = f"{table}.{native_name}"
        field_type = "Column" if column is not None else "Measure"
        projection = {
            "field": {
                field_type: {
                    "Expression": {"SourceRef": {"Entity": table}},
                    "Property": native_name,
                }
            },
            "queryRef": query_ref,
            "nativeQueryRef": native_name,
        }
        if role == "Category":
            projection["active"] = True
        query_state.setdefault(role, {}).setdefault("projections", []).append(
            projection
        )

    return {
        "$schema": (
            "https://developer.microsoft.com/json-schemas/fabric/item/report/"
            "definition/visualContainer/2.15.0/schema.json"
        ),
        "name": safe_name(uuid.uuid4().hex),
        "position": {
            "x": x,
            "y": y,
            "z": 0,
            "height": height,
            "width": width,
            "tabOrder": int(y * 10 + x),
        },
        "visual": {
            "visualType": visual_type,
            "query": {
                "queryState": query_state,
                "sortDefinition": {"isDefaultSort": True},
            },
            "drillFilterOtherVisuals": True,
        },
    }


def column(role, table, name):
    return role, table, name, None


def measure(role, table, name):
    return role, table, None, name


def card(x, title_measure, table, width=280, y=35, height=125):
    return make_visual("card", x, y, width, height, [
        measure("Values", table, title_measure),
    ])


def chart(visual_type, x, y, width, height, category, value):
    return make_visual(
        visual_type,
        x,
        y,
        width,
        height,
        [
            column("Category", category[0], category[1]),
            measure("Y", value[0], value[1]),
        ],
    )


def page(display_name, visuals):
    for index, visual in enumerate(visuals):
        visual["position"]["z"] = index * 1000
    return {
        "displayName": display_name,
        "height": 720,
        "name": safe_name(uuid.uuid4().hex),
        "visualContainers": visuals,
        "width": 1280,
    }


def visual_key(visual):
    visual_definition = visual["visual"]
    query_state = visual_definition.get("query", {}).get("queryState", {})
    fields = []
    for role, state in query_state.items():
        for projection in state.get("projections", []):
            field = projection["field"]
            field_type = "Measure" if "Measure" in field else "Column"
            field_definition = field[field_type]
            fields.append(
                (
                    role,
                    field_type,
                    field_definition["Expression"]["SourceRef"]["Entity"],
                    field_definition["Property"],
                )
            )
    return visual_definition["visualType"], tuple(fields)


def existing_page_ids():
    pages_root = REPORT / "definition" / "pages"
    pages_file = pages_root / "pages.json"
    if not pages_file.exists():
        return {}

    metadata = json.loads(pages_file.read_text(encoding="utf-8"))
    page_ids = {}
    for page_id in metadata.get("pageOrder", []):
        page_file = pages_root / page_id / "page.json"
        if page_file.exists():
            page_data = json.loads(page_file.read_text(encoding="utf-8"))
            page_ids[page_data["displayName"]] = page_id
    return page_ids


def existing_visual_ids(page_id):
    visuals_root = (
        REPORT / "definition" / "pages" / page_id / "visuals"
    )
    if not visuals_root.exists():
        return {}

    visual_ids = {}
    for visual_file in visuals_root.glob("*/visual.json"):
        visual = json.loads(visual_file.read_text(encoding="utf-8"))
        visual_ids[visual_key(visual)] = visual["name"]
    return visual_ids


def frontier_theme():
    theme_file = (
        REPORT
        / "StaticResources"
        / "SharedResources"
        / "BuiltInThemes"
        / "Frontier.json"
    )
    if theme_file.exists():
        return json.loads(theme_file.read_text(encoding="utf-8"))
    return {
        "name": "Frontier",
        "dataColors": [
            "#426871",
            "#D2B04C",
            "#A3623A",
            "#C25A3D",
            "#C39B6A",
            "#016E51",
            "#998F85",
            "#FFA500",
            "#87ACB6",
        ],
        "background": "#F9F7F2",
        "foreground": "#252423",
        "tableAccent": "#426871",
    }


def write_project():
    if not PROJECT.exists():
        PROJECT.mkdir(parents=True)

    DATA.mkdir(parents=True, exist_ok=True)
    model_data = {}
    for table_name, spec in TABLES.items():
        source = spec["source"]
        if not source.exists():
            raise FileNotFoundError(f"Required project input is missing: {source}")
        copied = DATA / source.name
        shutil.copy2(source, copied)
        model_data[table_name] = dict(spec, source=copied)
        source_headers = read_headers(copied)
        declared_columns = [column[0] for column in spec["columns"]]
        if table_name == "orders_clean":
            declared_columns.remove("purchase_month")
        if source_headers != declared_columns:
            raise ValueError(
                f"CSV schema mismatch for {source}: "
                f"expected {declared_columns}, got {source_headers}"
            )

    data_folder = str(DATA.resolve())
    expressions = (
        f'expression DataFolder = "{data_folder}" meta '
        "[IsParameterQuery=true, Type=\"Text\", IsParameterQueryRequired=true]\n"
    )

    write_text(
        MODEL / "definition.pbism",
        json.dumps(
            {
                "version": "4.0",
                "settings": {},
            },
            indent=2,
        )
        + "\n",
    )
    write_text(
        MODEL / "definition" / "database.tmdl",
        "database\n\tcompatibilityLevel: 1567\n",
    )

    refs = [
        "orders_clean",
        "order_items_clean",
        "order_reviews_clean",
        "category_performance",
        "customer_frequency",
        "delivery_summary",
        "monthly_kpis",
        "delivery_reviews",
    ]
    model_lines = [
        "model Model",
        "\tculture: en-US",
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
        "\tdiscourageImplicitMeasures",
        "\tsourceQueryCulture: en-US",
        "\tdataAccessOptions",
        "\t\tlegacyRedirects",
        "\t\treturnErrorValuesAsNull",
        "",
        "annotation __PBI_TimeIntelligenceEnabled = 0",
        "",
    ]
    model_lines.extend(f"ref table {table}" for table in refs)
    write_text(
        MODEL / "definition" / "model.tmdl",
        "\n".join(model_lines) + "\n",
    )
    write_text(MODEL / "definition" / "expressions.tmdl", expressions)

    table_queries = {}
    for table_name, spec in model_data.items():
        table_queries[table_name] = power_query_source(table_name, spec)

    delivery_reviews_columns = [
        ("order_id", "string", "text"),
        ("delivery_days", "double", "number"),
        ("review_score", "int64", "int64"),
    ]
    delivery_reviews_query = """let
    Orders = orders_clean,
    Reviews = order_reviews_clean,
    Joined = Table.NestedJoin(Orders, {"order_id"}, Reviews, {"order_id"}, "Review", JoinKind.Inner),
    Expanded = Table.ExpandTableColumn(Joined, "Review", {"review_score"}, {"review_score"}),
    Eligible = Table.SelectRows(Expanded, each [order_status] = "delivered" and [order_delivered_customer_date] <> null and [order_estimated_delivery_date] <> null),
    Selected = Table.SelectColumns(Eligible, {"order_id", "delivery_days", "review_score"})
in
    Selected"""
    table_queries["delivery_reviews"] = delivery_reviews_query
    table_specs = dict(model_data)
    table_specs["delivery_reviews"] = {"columns": delivery_reviews_columns}
    measure_tables = dict(MEASURES)
    measure_tables["delivery_reviews"] = MEASURES["delivery_reviews"]

    combined_tables_file = MODEL / "definition" / "tables" / "tables.tmdl"
    if combined_tables_file.exists():
        combined_tables_file.unlink()

    for table_name, spec in table_specs.items():
        write_text(
            MODEL / "definition" / "tables" / f"{table_name}.tmdl",
            tmdl_table(
                table_name,
                spec["columns"],
                table_queries[table_name],
                measure_tables.get(table_name, ()),
            ),
        )
    relationships = [
        "relationship 6cc38e7c-5f2e-473f-a2f7-faa5d2ec1191",
        "\tfromColumn: order_items_clean.order_id",
        "\ttoColumn: orders_clean.order_id",
        "",
        "relationship 4130844b-d8c5-4c8a-9064-4db4ad8366b9",
        "\tfromColumn: order_reviews_clean.order_id",
        "\ttoColumn: orders_clean.order_id",
        "",
    ]
    write_text(
        MODEL / "definition" / "relationships.tmdl",
        "\n".join(relationships),
    )

    report_pages = [
        page(
            "Executive Dashboard",
            [
                card(24, "Product Revenue", "order_items_clean", 234, 20, 110),
                card(272, "Orders", "orders_clean", 234, 20, 110),
                card(520, "Average Order Value", "orders_clean", 234, 20, 110),
                card(768, "Customers", "orders_clean", 234, 20, 110),
                card(1016, "Late Delivery %", "orders_clean", 234, 20, 110),
                chart(
                    "lineChart",
                    24,
                    160,
                    750,
                    260,
                    ("monthly_kpis", "month"),
                    ("monthly_kpis", "Monthly Revenue"),
                ),
                chart(
                    "donutChart",
                    798,
                    160,
                    458,
                    260,
                    ("orders_clean", "order_status"),
                    ("orders_clean", "Orders"),
                ),
                chart(
                    "clusteredBarChart",
                    24,
                    440,
                    510,
                    260,
                    ("category_performance", "product_category"),
                    ("category_performance", "Category Revenue"),
                ),
                chart(
                    "clusteredColumnChart",
                    552,
                    440,
                    340,
                    260,
                    ("order_reviews_clean", "review_score"),
                    ("order_reviews_clean", "Review Count"),
                ),
                chart(
                    "lineChart",
                    914,
                    440,
                    342,
                    260,
                    ("delivery_reviews", "review_score"),
                    ("delivery_reviews", "Delivery Days by Review"),
                ),
            ],
        ),
        page(
            "Product Performance",
            [
                chart(
                    "clusteredBarChart",
                    28,
                    40,
                    810,
                    640,
                    ("category_performance", "product_category"),
                    ("category_performance", "Category Revenue"),
                ),
                chart(
                    "clusteredColumnChart",
                    858,
                    40,
                    392,
                    300,
                    ("category_performance", "product_category"),
                    ("category_performance", "Category Item Lines"),
                ),
                chart(
                    "clusteredColumnChart",
                    858,
                    365,
                    392,
                    315,
                    ("order_items_clean", "product_category"),
                    ("order_items_clean", "Freight Value"),
                ),
            ],
        ),
        page(
            "Customer Analytics",
            [
                card(28, "Repeat Customers", "orders_clean"),
                card(334, "Repeat Customer %", "orders_clean"),
                card(640, "One-Time Customers", "orders_clean"),
                card(946, "Customers", "orders_clean"),
                chart(
                    "donutChart",
                    28,
                    190,
                    390,
                    490,
                    ("customer_frequency", "customer_type"),
                    ("customer_frequency", "Customer Count"),
                ),
                chart(
                    "clusteredColumnChart",
                    445,
                    190,
                    390,
                    490,
                    ("customer_frequency", "order_count"),
                    ("customer_frequency", "Customer Count"),
                ),
                chart(
                    "lineChart",
                    862,
                    190,
                    390,
                    490,
                    ("orders_clean", "purchase_month"),
                    ("orders_clean", "Customers"),
                ),
            ],
        ),
        page(
            "Delivery & Satisfaction",
            [
                card(28, "Average Delivery Days", "orders_clean", 380),
                card(450, "Late Delivery %", "orders_clean", 380),
                card(872, "Average Review", "order_reviews_clean", 380),
                chart(
                    "clusteredColumnChart",
                    28,
                    190,
                    600,
                    490,
                    ("order_reviews_clean", "review_score"),
                    ("order_reviews_clean", "Review Count"),
                ),
                chart(
                    "lineChart",
                    650,
                    190,
                    602,
                    490,
                    ("delivery_reviews", "review_score"),
                    ("delivery_reviews", "Delivery Days by Review"),
                ),
            ],
        ),
    ]

    report_definition = REPORT / "definition"
    pages_root = report_definition / "pages"
    existing_pages = existing_page_ids()

    static_resources = REPORT / "StaticResources" / "SharedResources"
    frontier_theme_file = static_resources / "BuiltInThemes" / "Frontier.json"
    write_text(
        frontier_theme_file,
        json.dumps(frontier_theme(), indent=2) + "\n",
    )

    base_theme_name = "Fluent2-CY26SU11"
    base_theme_file = static_resources / "BaseThemes" / f"{base_theme_name}.json"
    resource_items = []
    if base_theme_file.exists():
        resource_items.append(
            {
                "name": base_theme_name,
                "path": f"BaseThemes/{base_theme_name}.json",
                "type": "BaseTheme",
            }
        )
    resource_items.append(
        {
            "name": "Frontier",
            "path": "BuiltInThemes/Frontier.json",
            "type": "CustomTheme",
        }
    )

    report_definition_data = {
        "$schema": (
            "https://developer.microsoft.com/json-schemas/fabric/item/report/"
            "definition/report/3.4.0/schema.json"
        ),
        "themeCollection": {
            "baseTheme": {
                "name": base_theme_name,
                "reportVersionAtImport": {
                    "visual": "2.15.0",
                    "report": "3.4.0",
                    "page": "2.3.1",
                },
                "type": "SharedResources",
            },
            "customTheme": {
                "name": "Frontier",
                "reportVersionAtImport": {
                    "visual": "2.15.0",
                    "report": "3.4.0",
                    "page": "2.3.1",
                },
                "type": "SharedResources",
            },
        },
        "resourcePackages": [
            {
                "name": "SharedResources",
                "type": "SharedResources",
                "items": resource_items,
            }
        ],
        "settings": {
            "useStylableVisualContainerHeader": True,
            "defaultDrillFilterOtherVisuals": True,
            "allowChangeFilterTypes": True,
            "useEnhancedTooltips": True,
            "useDefaultAggregateDisplayName": True,
        },
        "linguisticSchemaSyncVersion": 2,
    }

    write_text(
        REPORT / "definition.pbir",
        json.dumps(
            {
                "version": "4.0",
                "datasetReference": {
                    "byPath": {
                        "path": "../Ecommerce_Analytics.SemanticModel",
                    }
                },
            },
            indent=2,
        )
        + "\n",
    )
    write_text(
        report_definition / "report.json",
        json.dumps(report_definition_data, indent=2) + "\n",
    )

    page_order = []
    for report_page in report_pages:
        page_name = report_page["displayName"]
        page_id = existing_pages.get(page_name, report_page["name"])
        report_page["name"] = page_id
        page_order.append(page_id)
        prior_visual_ids = existing_visual_ids(page_id)
        visuals_root = pages_root / page_id / "visuals"
        for visual in report_page["visualContainers"]:
            key = visual_key(visual)
            visual["name"] = prior_visual_ids.get(key, visual["name"])
            write_text(
                visuals_root / visual["name"] / "visual.json",
                json.dumps(visual, indent=2) + "\n",
            )

        page_data = {
            "$schema": (
                "https://developer.microsoft.com/json-schemas/fabric/item/"
                "report/definition/page/2.1.0/schema.json"
            ),
            "name": page_id,
            "displayName": page_name,
            "displayOption": "FitToPage",
            "height": report_page["height"],
            "width": report_page["width"],
        }
        write_text(
            pages_root / page_id / "page.json",
            json.dumps(page_data, indent=2) + "\n",
        )

    write_text(
        pages_root / "pages.json",
        json.dumps(
            {
                "$schema": (
                    "https://developer.microsoft.com/json-schemas/fabric/item/"
                    "report/definition/pagesMetadata/1.1.0/schema.json"
                ),
                "pageOrder": page_order,
                "activePageName": page_order[0],
            },
            indent=2,
        )
        + "\n",
    )
    legacy_report_file = REPORT / "report.json"
    if legacy_report_file.exists():
        legacy_report_file.unlink()
    write_text(
        REPORT / "version.json",
        json.dumps({"version": "2.0.0"}, indent=2) + "\n",
    )

    write_text(
        PROJECT / "Ecommerce_Analytics.pbip",
        json.dumps(
            {
                "$schema": (
                    "https://developer.microsoft.com/json-schemas/fabric/"
                    "pbip/pbipProperties/1.0.0/schema.json"
                ),
                "version": "1.0",
                "artifacts": [
                    {"report": {"path": "Ecommerce_Analytics.Report"}}
                ],
                "settings": {"enableAutoRecovery": True},
            },
            indent=2,
        )
        + "\n",
    )
    write_text(
        PROJECT / ".gitignore",
        "**/.pbi/localSettings.json\n**/.pbi/cache.abf\n",
    )
    print(f"Power BI project created at: {PROJECT}")
    print(f"Open this file in Power BI Desktop: {PROJECT / 'Ecommerce_Analytics.pbip'}")


if __name__ == "__main__":
    write_project()
