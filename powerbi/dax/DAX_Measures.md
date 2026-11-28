# E-Commerce Intelligence Platform
## Refined Power BI DAX Measures

Use exact table names shown below.

### 1. Executive Overview

Total Orders =
SUM(Monthly_Orders[total_orders])

Product Sales =
SUM(Monthly_Sales[product_sales])

Freight Revenue =
SUM(Monthly_Sales[freight_revenue])

Sales Including Freight =
SUM(Monthly_Sales[sales_plus_freight])

Total Payment Value =
SUM(Payment_Analysis[total_payment_brl])

Delivered Orders =
MAX(Delivery_Summary[delivered_orders])

### 2. Sales Analysis

Sales Orders =
SUM(Monthly_Sales[total_orders])

Monthly Product Sales =
SUM(Monthly_Sales[product_sales])

Monthly Freight Revenue =
SUM(Monthly_Sales[freight_revenue])

### 3. Customer Intelligence

RFM Customers =
SUM(Customer_RFM[total_customers])

ML Customers =
SUM(Customer_ML[total_customers])

RFM Segment Percentage =
SUM(Customer_RFM[customer_percentage])

ML Segment Percentage =
SUM(Customer_ML[customer_percentage])

### 4. Seller Performance

Total Sellers =
DISTINCTCOUNT(Seller_Performance[seller_id])

Seller Revenue =
SUM(Seller_Performance[total_revenue])

Average Seller On-Time Delivery % =
AVERAGE(Seller_Performance[on_time_delivery_pct])

Average Seller Delivery Days =
AVERAGE(Seller_Performance[avg_delivery_days])

### 5. Delivery Analysis

On-Time Orders =
MAX(Delivery_Summary[on_time_orders])

Late Orders =
MAX(Delivery_Summary[late_orders])

On-Time Delivery Percentage =
DIVIDE([On-Time Orders], [Delivered Orders], 0)

Average Delivery Days =
MAX(Delivery_Summary[avg_delivery_days])

Average Freight Per Order =
MAX(Delivery_Summary[avg_freight_per_order])

### 6. Geographic and Category Analysis

State Revenue =
SUM(State_Sales[total_revenue_brl])

Top 10 Category Sales =
SUM(Top_Categories[product_sales])

## Important Modeling Notes

- Keep aggregated summary tables disconnected initially.
- Do not add Product Sales and Payment Value.
- Total Orders and Sales Orders have different definitions.
- Customer counts in state-level data should not be summed as globally unique customers.
- Top 10 Category Sales represents only the exported top 10 categories.
- Format monetary measures in BRL.
- Format delivery percentages as Percentage.
