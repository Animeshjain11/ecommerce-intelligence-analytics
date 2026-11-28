
import csv
from pathlib import Path
from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.utils import get_column_letter

BASE = Path(__file__).resolve().parent
DATA = BASE / "exports"
OUTPUT = BASE / "Ecommerce_Intelligence_Excel_Analytics.xlsx"

FILES = {
    "Executive KPIs": "executive_kpis.csv",
    "Monthly Sales": "monthly_sales.csv",
    "Customer Retention": "customer_retention.csv",
    "Customer RFM": "customer_rfm.csv",
    "Customer Segments": "customer_segments.csv",
    "Seller Performance": "seller_performance.csv",
    "Delivery Analysis": "delivery_performance.csv",
    "Product Performance": "product_performance.csv",
    "Category Analysis": "category_performance.csv",
    "Payment Analysis": "payment_performance.csv",
}

wb = Workbook()
dashboard = wb.active
dashboard.title = "Executive Dashboard"

# Theme
navy = "17365D"
white = "FFFFFF"
green = "E2F0D9"


def convert_value(value):
    """Convert CSV text into proper Excel dates and numbers."""
    if value is None or value == "":
        return None

    # Convert ISO dates
    try:
        if len(value) == 10 and value[4] == "-" and value[7] == "-":
            return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        pass

    # Convert numeric values
    try:
        number = float(value)
        if number.is_integer():
            return int(number)
        return number
    except ValueError:
        return value


def read_csv(filename):
    path = DATA / filename

    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.reader(f))


def style_sheet(ws):
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions

    for cell in ws[1]:
        cell.fill = PatternFill("solid", fgColor=navy)
        cell.font = Font(color=white, bold=True)
        cell.alignment = Alignment(
            horizontal="center",
            vertical="center"
        )

    ws.row_dimensions[1].height = 25

    for column in ws.columns:
        letter = get_column_letter(column[0].column)

        max_length = max(
            (len(str(c.value or "")) for c in column[:200]),
            default=10
        )

        ws.column_dimensions[letter].width = min(
            max(max_length + 3, 13), 28
        )


def add_data_sheet(title, filename):
    rows = read_csv(filename)
    ws = wb.create_sheet(title)

    for row in rows:
        ws.append([convert_value(value) for value in row])

    style_sheet(ws)
    return ws


# Import datasets
sheets = {}

for title, filename in FILES.items():
    sheets[title] = add_data_sheet(title, filename)


# Dashboard title
dashboard.merge_cells("A1:H2")
dashboard["A1"] = "E-COMMERCE INTELLIGENCE PLATFORM"
dashboard["A1"].font = Font(size=20, bold=True, color=white)
dashboard["A1"].fill = PatternFill("solid", fgColor=navy)
dashboard["A1"].alignment = Alignment(
    horizontal="center",
    vertical="center"
)

dashboard["A4"] = "EXECUTIVE KPI SUMMARY"
dashboard["A4"].font = Font(size=14, bold=True, color=navy)


# Executive KPIs
kpi_rows = read_csv(FILES["Executive KPIs"])
headers = kpi_rows[0]
values = kpi_rows[1]

kpis = {
    "Total Orders": "total_orders",
    "Delivered Orders": "delivered_orders",
    "Product Revenue": "total_product_revenue",
    "Average Order Value": "average_order_value",
    "Total Customers": "total_customers",
    "Total Sellers": "total_sellers",
    "On-Time Delivery %": "on_time_delivery_percentage",
    "Average Review Score": "average_review_score",
}

for i, (label, key) in enumerate(kpis.items()):
    col = (i % 4) * 2 + 1
    row = 6 + (i // 4) * 4

    dashboard.cell(row, col, label)
    dashboard.cell(row, col).font = Font(bold=True, color=navy)

    idx = headers.index(key)
    raw = values[idx]
    value = float(raw) if raw else 0

    dashboard.cell(row + 1, col, value)
    dashboard.cell(row + 1, col).font = Font(
        size=15, bold=True, color="008000"
    )
    dashboard.cell(row + 1, col).fill = PatternFill(
        "solid", fgColor=green
    )

    if key in ("total_product_revenue", "average_order_value"):
        dashboard.cell(row + 1, col).number_format = '"R$" #,##0.00'

    elif key == "on_time_delivery_percentage":
        dashboard.cell(row + 1, col).number_format = '0.00"%"'

    elif key == "average_review_score":
        dashboard.cell(row + 1, col).number_format = '0.00" / 5"'

    else:
        dashboard.cell(row + 1, col).number_format = '#,##0'


# Monthly Sales Chart
monthly = sheets["Monthly Sales"]

chart = LineChart()
chart.title = "Monthly Product Revenue"
chart.y_axis.title = "Revenue (R$)"
chart.x_axis.title = "Month"
chart.style = 13
chart.height = 9
chart.width = 18

monthly_headers = [cell.value for cell in monthly[1]]
revenue_col = monthly_headers.index("total_product_revenue") + 1

data = Reference(
    monthly,
    min_col=revenue_col,
    min_row=1,
    max_row=monthly.max_row
)

categories = Reference(
    monthly,
    min_col=1,
    min_row=2,
    max_row=monthly.max_row
)

chart.add_data(data, titles_from_data=True, from_rows=False)
chart.set_categories(categories)

# Show one revenue series, not individual months
chart.legend.position = "b"

dashboard.add_chart(chart, "A15")


# Category Revenue Chart
category = sheets["Category Analysis"]

bar = BarChart()
bar.type = "bar"
bar.style = 10
bar.title = "Revenue by Product Category"
bar.x_axis.title = "Revenue (R$)"
bar.y_axis.title = "Category"
bar.height = 9
bar.width = 18

category_headers = [cell.value for cell in category[1]]
revenue_index = category_headers.index("product_revenue") + 1

data = Reference(
    category,
    min_col=revenue_index,
    min_row=1,
    max_row=category.max_row
)

categories = Reference(
    category,
    min_col=1,
    min_row=2,
    max_row=category.max_row
)

bar.add_data(data, titles_from_data=True, from_rows=False)
bar.set_categories(categories)
bar.legend = None

dashboard.add_chart(bar, "J15")


# Customer Segment Analysis
segments = sheets["Customer Segments"]

segment_headers = [cell.value for cell in segments[1]]
segment_col = segment_headers.index("customer_segment") + 1

segment_counts = {}

for row in segments.iter_rows(min_row=2, values_only=True):
    name = row[segment_col - 1]

    if name:
        segment_counts[name] = segment_counts.get(name, 0) + 1

segment_start = segments.max_row + 3

segments.cell(segment_start, 1, "Customer Segment")
segments.cell(segment_start, 2, "Customer Count")

for i, (name, count) in enumerate(
    segment_counts.items(), segment_start + 1
):
    segments.cell(i, 1, name)
    segments.cell(i, 2, count)


# Business Insights
insights = wb.create_sheet("Business Insights")
insights.append(["Area", "Business Insight"])

insight_rows = [
    ["Revenue", "Use monthly sales trends to identify growth and seasonality."],
    ["Customers", "Compare one-time and repeat customers to understand retention."],
    ["Segmentation", "Use RFM segments to prioritize customer engagement."],
    ["Sellers", "Compare seller revenue, order volume and delivery performance."],
    ["Delivery", "Investigate delayed orders and delivery time patterns."],
    ["Products", "Identify high-revenue products and categories."],
    ["Payments", "Compare payment methods by order count and payment value."],
    ["Forecasting", "Treat exploratory forecasts cautiously due to limited monthly history."],
]

for row in insight_rows:
    insights.append(row)

style_sheet(insights)


# Format all data sheets
for ws in wb.worksheets:
    if ws.title != "Executive Dashboard":
        style_sheet(ws)


# Dashboard column widths
dashboard.column_dimensions["A"].width = 25
dashboard.column_dimensions["C"].width = 22
dashboard.column_dimensions["E"].width = 22
dashboard.column_dimensions["G"].width = 22


# Save workbook
wb.save(OUTPUT)

print(f"Workbook created: {OUTPUT}")
print(f"Sheets created: {len(wb.sheetnames)}")
print("Sheets:", ", ".join(wb.sheetnames))
