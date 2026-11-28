
import csv
import re
from pathlib import Path
from datetime import datetime
from collections import Counter

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.chart import BarChart, LineChart, PieChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.formatting.rule import ColorScaleRule, DataBarRule
from openpyxl.utils import get_column_letter


BASE = Path(__file__).resolve().parent
DATA = BASE / "exports"
OUTPUT = BASE / "Ecommerce_Intelligence_Excel_Analytics_v4.xlsx"

FILES = {
    "Executive KPIs": "executive_kpis_corrected.csv",
    "Monthly Sales": "monthly_sales.csv",
    "Customer Retention": "customer_retention.csv",
    "Customer RFM": "customer_rfm.csv",
    "Customer Segments": "customer_segments.csv",
    "Seller Performance": "seller_performance.csv",
    "Delivery Analysis": "delivery_performance_corrected.csv",
    "Product Performance": "product_performance.csv",
    "Category Analysis": "category_performance.csv",
    "Payment Analysis": "payment_performance.csv",
}

# Professional theme
NAVY = "17365D"
BLUE = "2874A6"
LIGHT_BLUE = "D9EAF7"
GREEN = "70AD47"
LIGHT_GREEN = "E2F0D9"
WHITE = "FFFFFF"
DARK = "263238"
GREY = "F2F2F2"

wb = Workbook()
dashboard = wb.active
dashboard.title = "Executive Dashboard"


def convert_value(value):
    if value is None or value == "":
        return None

    value = value.strip()

    if value.lower() in ("true", "false"):
        return value.lower() == "true"

    try:
        if "T" in value and "-" in value:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        pass

    try:
        if len(value) == 10 and value[4] == "-" and value[7] == "-":
            return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        pass

    try:
        number = float(value)
        return int(number) if number.is_integer() else number
    except ValueError:
        return value


def read_csv(filename):
    path = DATA / filename

    if not path.exists():
        raise FileNotFoundError(f"Missing CSV file: {path}")

    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.reader(f))


def safe_table_name(name):
    name = re.sub(r"[^A-Za-z0-9_]", "", name.replace(" ", "_"))
    return "Table_" + name


def apply_number_formats(ws, headers):
    for col_idx, header in enumerate(headers, 1):
        key = str(header).lower()

        if any(x in key for x in ("revenue", "freight", "monetary",
                                  "price", "payment_value",
                                  "average_order_value")):
            fmt = '"R$" #,##0.00'

        elif "percentage" in key or "rate" in key:
            fmt = '0.00"%"'

        elif "score" in key and "review" in key:
            fmt = '0.00'

        elif "date" in key or "timestamp" in key or "month" in key:
            fmt = "dd-mmm-yyyy"

        else:
            fmt = None

        if fmt:
            for row in range(2, ws.max_row + 1):
                ws.cell(row, col_idx).number_format = fmt


def style_data_sheet(ws):
    ws.freeze_panes = "A2"
    ws.sheet_view.showGridLines = False

    headers = [cell.value for cell in ws[1]]

    for cell in ws[1]:
        cell.fill = PatternFill("solid", fgColor=NAVY)
        cell.font = Font(color=WHITE, bold=True)
        cell.alignment = Alignment(horizontal="center", vertical="center")

    ws.row_dimensions[1].height = 28

    for col_idx, column in enumerate(ws.columns, 1):
        sample = [
            len(str(c.value or ""))
            for c in list(column)[:100]
        ]
        width = min(max(max(sample, default=12) + 3, 13), 30)
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    apply_number_formats(ws, headers)

    if ws.max_row >= 2 and ws.max_column >= 1:
        table = Table(
            displayName=safe_table_name(ws.title),
            ref=ws.dimensions
        )

        style = TableStyleInfo(
            name="TableStyleMedium2",
            showFirstColumn=False,
            showLastColumn=False,
            showRowStripes=True,
            showColumnStripes=False
        )

        table.tableStyleInfo = style
        ws.add_table(table)


def add_data_sheet(title, filename):
    rows = read_csv(filename)
    ws = wb.create_sheet(title)

    for row in rows:
        ws.append([convert_value(value) for value in row])

    style_data_sheet(ws)
    return ws


def create_summary_sheet(title, headers, rows):
    ws = wb.create_sheet(title)
    ws.append(headers)

    for row in rows:
        ws.append(row)

    style_data_sheet(ws)
    return ws


# --------------------------------------------------
# 1. IMPORT ALL ANALYTICAL DATA
# --------------------------------------------------

sheets = {}

for title, filename in FILES.items():
    sheets[title] = add_data_sheet(title, filename)


# --------------------------------------------------
# 2. EXECUTIVE KPI DATA
# --------------------------------------------------

kpi_rows = read_csv(FILES["Executive KPIs"])
kpi_headers = kpi_rows[0]
kpi_values = kpi_rows[1]

kpi_data = dict(zip(kpi_headers, kpi_values))

kpis = [
    ("Total Orders", "total_orders", "number"),
    ("Delivered Orders", "delivered_orders", "number"),
    ("Product Revenue", "total_product_revenue", "currency"),
    ("Average Order Value", "average_order_value", "currency"),
    ("Total Customers", "total_customers", "number"),
    ("Total Sellers", "total_sellers", "number"),
    ("On-Time Delivery", "on_time_delivery_percentage", "percent"),
    ("Average Review Score", "average_review_score", "score"),
]


# --------------------------------------------------
# 3. CUSTOMER SEGMENT SUMMARY
# --------------------------------------------------

segments = sheets["Customer Segments"]
segment_headers = [c.value for c in segments[1]]
segment_col = segment_headers.index("customer_segment")

segment_counts = Counter(
    row[segment_col]
    for row in segments.iter_rows(min_row=2, values_only=True)
    if row[segment_col]
)

segment_summary = create_summary_sheet(
    "Segment Summary",
    ["Customer Segment", "Customer Count"],
    sorted(segment_counts.items(), key=lambda x: x[1], reverse=True)
)


# --------------------------------------------------
# 4. TOP 10 PRODUCT CATEGORIES
# --------------------------------------------------

category_rows = read_csv(FILES["Category Analysis"])
category_headers = category_rows[0]

category_data = [
    dict(zip(category_headers, row))
    for row in category_rows[1:]
]

category_data.sort(
    key=lambda x: float(x["product_revenue"] or 0),
    reverse=True
)

top_categories = create_summary_sheet(
    "Top Categories",
    ["Product Category", "Product Revenue"],
    [
        (r["product_category"], float(r["product_revenue"]))
        for r in category_data[:10]
    ]
)


# --------------------------------------------------
# 5. TOP 10 SELLERS
# --------------------------------------------------

seller_rows = read_csv(FILES["Seller Performance"])
seller_headers = seller_rows[0]

seller_data = [
    dict(zip(seller_headers, row))
    for row in seller_rows[1:]
]

seller_data.sort(
    key=lambda x: float(x["total_product_revenue"] or 0),
    reverse=True
)

top_sellers = create_summary_sheet(
    "Top Sellers",
    ["Seller ID", "City", "State", "Product Revenue"],
    [
        (
            r["seller_id"],
            r["seller_city"],
            r["seller_state"],
            float(r["total_product_revenue"])
        )
        for r in seller_data[:10]
    ]
)


# --------------------------------------------------
# 6. DELIVERY STATUS SUMMARY
# --------------------------------------------------

delivery = sheets["Delivery Analysis"]
delivery_headers = [c.value for c in delivery[1]]
status_col = delivery_headers.index("delivery_status")

delivery_counts = Counter(
    str(row[status_col])
    for row in delivery.iter_rows(min_row=2, values_only=True)
    if row[status_col]
)

delivery_summary = create_summary_sheet(
    "Delivery Summary",
    ["Delivery Status", "Order Count"],
    sorted(delivery_counts.items(), key=lambda x: x[1], reverse=True)
)


# --------------------------------------------------
# 7. BUSINESS INSIGHTS
# --------------------------------------------------

insight_rows = [
    ["Revenue", "Analyze monthly revenue to identify seasonality."],
    ["Customers", "Monitor repeat customer rate and retention."],
    ["Segmentation", "Use RFM segments to prioritize customer engagement."],
    ["Sellers", "Compare seller revenue and order performance."],
    ["Delivery", "Investigate delayed deliveries and delivery patterns."],
    ["Products", "Identify high-revenue products and categories."],
    ["Payments", "Compare payment methods by value and order count."],
    ["Forecasting", "Treat forecasts cautiously because monthly history is limited."]
]

insights = create_summary_sheet(
    "Business Insights",
    ["Business Area", "Business Insight"],
    insight_rows
)


# --------------------------------------------------
# 8. EXECUTIVE DASHBOARD DESIGN
# --------------------------------------------------

dashboard.sheet_view.showGridLines = False
dashboard.freeze_panes = "A5"

for col in range(1, 19):
    dashboard.column_dimensions[get_column_letter(col)].width = 13

dashboard.merge_cells("A1:R2")
dashboard["A1"] = "E-COMMERCE INTELLIGENCE PLATFORM"
dashboard["A1"].font = Font(size=22, bold=True, color=WHITE)
dashboard["A1"].fill = PatternFill("solid", fgColor=NAVY)
dashboard["A1"].alignment = Alignment(horizontal="center", vertical="center")

dashboard.row_dimensions[1].height = 30
dashboard.row_dimensions[2].height = 25

dashboard.merge_cells("A3:R3")
dashboard["A3"] = "EXECUTIVE BUSINESS PERFORMANCE OVERVIEW"
dashboard["A3"].font = Font(size=11, bold=True, color=BLUE)
dashboard["A3"].alignment = Alignment(horizontal="center")


# KPI CARDS: 4 cards per row, 2 rows

card_columns = [1, 5, 9, 13]

for i, (label, key, kind) in enumerate(kpis):
    row_group = i // 4
    col = card_columns[i % 4]
    row = 5 + row_group * 4

    dashboard.merge_cells(
        start_row=row, start_column=col,
        end_row=row, end_column=col + 2
    )

    dashboard.merge_cells(
        start_row=row + 1, start_column=col,
        end_row=row + 2, end_column=col + 2
    )

    label_cell = dashboard.cell(row, col, label)
    label_cell.font = Font(bold=True, color=WHITE, size=10)
    label_cell.fill = PatternFill("solid", fgColor=BLUE)
    label_cell.alignment = Alignment(horizontal="center", vertical="center")

    raw_value = kpi_data[key]
    value = float(raw_value) if raw_value else 0

    value_cell = dashboard.cell(row + 1, col, value)
    value_cell.font = Font(size=17, bold=True, color=NAVY)
    value_cell.fill = PatternFill("solid", fgColor=LIGHT_BLUE)
    value_cell.alignment = Alignment(horizontal="center", vertical="center")

    if kind == "currency":
        value_cell.number_format = '"R$" #,##0.00'
    elif kind == "percent":
        value_cell.number_format = '0.00"%"'
    elif kind == "score":
        value_cell.number_format = '0.00" / 5"'
    else:
        value_cell.number_format = '#,##0'


# --------------------------------------------------
# 9. CHART HELPER
# --------------------------------------------------

def add_chart(chart, ws, data_col, category_col, anchor,
              title, chart_type="bar", width=15, height=8):

    data = Reference(
        ws,
        min_col=data_col,
        min_row=1,
        max_row=ws.max_row
    )

    categories = Reference(
        ws,
        min_col=category_col,
        min_row=2,
        max_row=ws.max_row
    )

    chart.add_data(data, titles_from_data=True)
    chart.set_categories(categories)
    chart.title = title
    chart.style = 13
    chart.width = width
    chart.height = height
    chart.legend = None

    ws_dashboard = dashboard
    ws_dashboard.add_chart(chart, anchor)


# --------------------------------------------------
# 10. MONTHLY REVENUE CHART
# --------------------------------------------------

monthly = sheets["Monthly Sales"]
monthly_headers = [c.value for c in monthly[1]]

revenue_col = monthly_headers.index("total_product_revenue") + 1

monthly_chart = LineChart()
monthly_chart.y_axis.title = "Revenue (R$)"
monthly_chart.x_axis.title = "Month"

add_chart(
    monthly_chart,
    monthly,
    revenue_col,
    1,
    "A15",
    "Monthly Product Revenue"
)


# --------------------------------------------------
# 11. CATEGORY REVENUE CHART
# --------------------------------------------------

category_chart = BarChart()
category_chart.type = "bar"
category_chart.x_axis.title = "Revenue (R$)"
category_chart.y_axis.title = "Category"

add_chart(
    category_chart,
    top_categories,
    2,
    1,
    "J15",
    "Top 10 Product Categories"
)


# --------------------------------------------------
# 12. CUSTOMER SEGMENT CHART
# --------------------------------------------------

segment_chart = PieChart()
segment_chart.dataLabels = DataLabelList()
segment_chart.dataLabels.showPercent = True
segment_chart.dataLabels.showLeaderLines = True

segment_data = Reference(
    segment_summary,
    min_col=2,
    min_row=1,
    max_row=segment_summary.max_row
)

segment_labels = Reference(
    segment_summary,
    min_col=1,
    min_row=2,
    max_row=segment_summary.max_row
)

segment_chart.add_data(segment_data, titles_from_data=True)
segment_chart.set_categories(segment_labels)
segment_chart.title = "Customer Segment Distribution"
segment_chart.style = 10
segment_chart.width = 15
segment_chart.height = 8

dashboard.add_chart(segment_chart, "A32")


# --------------------------------------------------
# 13. TOP SELLER CHART
# --------------------------------------------------

seller_chart = BarChart()
seller_chart.type = "bar"
seller_chart.x_axis.title = "Revenue (R$)"

add_chart(
    seller_chart,
    top_sellers,
    4,
    1,
    "J32",
    "Top 10 Sellers by Revenue"
)


# --------------------------------------------------
# 14. DELIVERY STATUS CHART
# --------------------------------------------------

delivery_chart = BarChart()
delivery_chart.type = "bar"
delivery_chart.x_axis.title = "Number of Orders"

add_chart(
    delivery_chart,
    delivery_summary,
    2,
    1,
    "A49",
    "Delivery Status Distribution"
)


# --------------------------------------------------
# 15. CONDITIONAL FORMATTING
# --------------------------------------------------

for sheet_name in ["Monthly Sales", "Seller Performance",
                   "Category Analysis", "Product Performance"]:

    ws = sheets[sheet_name]

    headers = [c.value for c in ws[1]]

    for idx, header in enumerate(headers, 1):
        if any(x in str(header).lower()
               for x in ["revenue", "review_score"]):

            col_letter = get_column_letter(idx)

            if ws.max_row >= 2:
                ws.conditional_formatting.add(
                    f"{col_letter}2:{col_letter}{ws.max_row}",
                    ColorScaleRule(
                        start_type="min",
                        start_color="F8696B",
                        mid_type="percentile",
                        mid_value=50,
                        mid_color="FFEB84",
                        end_type="max",
                        end_color="63BE7B"
                    )
                )


# --------------------------------------------------
# 16. FINAL FORMATTING AND SAVE
# --------------------------------------------------

for ws in wb.worksheets:
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.sheet_view.zoomScale = 85

wb.calculation.fullCalcOnLoad = True
wb.calculation.forceFullCalc = True
wb.calculation.calcMode = "auto"

wb.save(OUTPUT)

# Reopen to verify generated workbook
check = load_workbook(OUTPUT, read_only=False)

print("\n====================================")
print("EXCEL DASHBOARD V2 CREATED")
print("====================================")
print("Output:", OUTPUT)
print("Total sheets:", len(check.sheetnames))
print("Sheets:", check.sheetnames)
print("Dashboard charts:", len(check["Executive Dashboard"]._charts))
print("File size:", round(OUTPUT.stat().st_size / (1024 * 1024), 2), "MB")
print("====================================")
