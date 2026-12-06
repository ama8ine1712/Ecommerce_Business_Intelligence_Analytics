# E-Commerce Business Intelligence & Customer Analytics

An end-to-end portfolio project demonstrating data cleaning, SQL analysis, Python EDA, Excel reporting, and Power BI dashboard design.

## Important data note
The included CSVs are **synthetic demo data** generated with a fixed random seed. They let you run and understand the complete workflow immediately. They are **not** the Olist dataset and must not be described in an interview as real customer/order data. For a stronger portfolio version, download the public [Olist Brazilian E-Commerce dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), map its CSVs to the schema below, and rerun the pipeline.

## Business questions
1. How are revenue, order volume, and average order value changing over time?
2. Which product categories and states contribute most to revenue?
3. What proportion of customers place repeat orders?
4. How long does delivery take, and how often are orders late?
5. How do delivery performance and review scores relate?

## Tech stack
- Excel: data inspection, PivotTables, KPI summary
- PostgreSQL: relational tables, joins, CTEs, window functions
- Python: pandas, NumPy, matplotlib
- Power BI: star-schema model, DAX measures, four report pages

## Run locally
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python python/analysis.py
```
The script reads `data/raw/*.csv`, writes cleaned tables to `data/processed/`, and exports charts and summary tables to `reports/`.

## SQL setup
Create a PostgreSQL database, then run:
1. `sql/01_schema.sql`
2. Import the processed CSVs (or raw CSVs after checking them) into the matching tables.
3. Run `sql/02_business_analysis.sql`.

## Excel
Open `excel/kpi_workbook.xlsx`. It contains a KPI overview and imported source data. Use Insert → PivotTable to explore category, month, and status. The included workbook is a starter analysis workbook, not a substitute for validating the source data.

## Power BI model and pages
Open [`powerbi/Ecommerce_Analytics/Ecommerce_Analytics.pbip`](./powerbi/Ecommerce_Analytics/Ecommerce_Analytics.pbip) in Power BI Desktop, then select **Refresh** to load the local CSVs. It contains a four-page report, semantic model, DAX measures, and copies of the processed inputs and report summary CSVs. Regenerate it after rerunning the Python pipeline with:

```bash
python powerbi/build_powerbi_project.py
```

The project loads `orders_clean.csv`, `order_items_clean.csv`, `order_reviews_clean.csv`, plus the generated report summaries. Its core relationships are:
- `orders_clean[order_id]` 1 → * `order_items_clean[order_id]`
- `orders_clean[order_id]` 1 → 0/1 `order_reviews_clean[order_id]`
Filtering flows from orders to the child tables. The delivery/review analysis combines only order- and review-level rows; it does not join reviews to item rows. The supplied data has no state field, so the Product Performance page deliberately omits a map.

Recommended pages:
1. Executive Dashboard — five KPI cards, monthly revenue, order status, category revenue, review scores, and delivery performance.
2. Product Performance — category revenue, item lines, and freight by category; geographic analysis is omitted because the source has no state field.
3. Customer Analytics — unique customers, repeat customers, orders per customer.
4. Delivery & Satisfaction — average delivery days, late-delivery %, review score distribution.

### Suggested DAX measures
```DAX
Product Revenue = SUM(order_items_clean[price])
Freight Revenue = SUM(order_items_clean[freight_value])
Orders = DISTINCTCOUNT(orders_clean[order_id])
Customers = DISTINCTCOUNT(orders_clean[customer_id])
AOV = DIVIDE([Product Revenue], [Orders])
Average Review = AVERAGE(order_reviews_clean[review_score])
Delivered Orders =
    CALCULATE([Orders], orders_clean[order_status] = "delivered")
Late Delivered Orders =
    CALCULATE(
        [Orders],
        FILTER(
            orders_clean,
            orders_clean[order_status] = "delivered"
                && NOT ISBLANK(orders_clean[order_delivered_customer_date])
                && orders_clean[order_delivered_customer_date] > orders_clean[order_estimated_delivery_date]
        )
    )
Late Delivery % = DIVIDE([Late Delivered Orders], [Delivered Orders])
```
For customer repeat rate, first create a customer-order count table or use a measure that counts customers with more than one distinct order. Clearly define whether canceled orders are included.

## Data quality decisions
- Missing delivery date is not automatically an error: canceled/shipped/in-transit orders may legitimately lack one.
- Calculate delivery metrics only for delivered orders with both actual and estimated delivery dates.
- Do not delete duplicate-looking rows without checking the business key.
- Product revenue and freight value are separate measures.
- AOV denominator should match the business definition; this starter uses all distinct orders in the filtered order table. Consider a delivered-only AOV as a separate KPI.

## Portfolio checklist
- [ ] Replace demo data with Olist or another clearly cited real dataset.
- [ ] Run the Python pipeline and inspect all generated outputs.
- [ ] Load tables into PostgreSQL and execute the SQL queries.
- [ ] Open and validate the generated PBIP report in Power BI Desktop; optionally save a `.pbix` copy.
- [ ] Add dashboard screenshots to `screenshots/`.
- [ ] Write 4–6 evidence-based business insights in `reports/business_insights.md`.
- [ ] Update this README with actual findings; never invent results.
