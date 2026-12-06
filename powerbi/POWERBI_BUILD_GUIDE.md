# Power BI build guide

## Open or regenerate the report
The PBIP report is in `Ecommerce_Analytics/Ecommerce_Analytics.pbip`. Open it in Power BI Desktop. It includes four report pages, the semantic model, DAX measures, and a `Data` folder containing the three processed CSVs and four generated report-summary CSVs.

On first open, select **Refresh** in Power BI Desktop to load the local CSVs. After running `python python/analysis.py`, regenerate the project copies with `python powerbi/build_powerbi_project.py`, then refresh again. If you move the project, update the `DataFolder` parameter in the semantic model's `definition/expressions.tmdl`.

The builder writes the report in PBIR format under `Ecommerce_Analytics/Ecommerce_Analytics.Report/definition`, retains page and visual IDs when possible, and registers the Frontier theme.

The core model has a one-to-many relationship from `orders_clean[order_id]` to `order_items_clean[order_id]` and a one-to-one relationship to `order_reviews_clean[order_id]` (the included review keys are unique). Filtering flows from orders to child tables. The delivery/review chart uses a separate order-review merge with one row per reviewed order; never join reviews onto item-level rows.

## Measures
```DAX
Product Revenue = SUM(order_items_clean[price])
Freight Value = SUM(order_items_clean[freight_value])
Orders = DISTINCTCOUNT(orders_clean[order_id])
Customers = DISTINCTCOUNT(orders_clean[customer_id])
AOV = DIVIDE([Product Revenue], [Orders])
Average Review = AVERAGE(order_reviews_clean[review_score])
Delivered Orders =
    CALCULATE([Orders], orders_clean[order_status] = "delivered")
Eligible Delivered Orders =
    CALCULATE(
        [Orders],
        FILTER(
            orders_clean,
            orders_clean[order_status] = "delivered"
                && NOT ISBLANK(orders_clean[order_delivered_customer_date])
                && NOT ISBLANK(orders_clean[order_estimated_delivery_date])
        )
    )
Late Delivered Orders =
    CALCULATE(
        [Orders],
        FILTER(
            orders_clean,
            orders_clean[order_status] = "delivered"
                && NOT ISBLANK(orders_clean[order_delivered_customer_date])
                && NOT ISBLANK(orders_clean[order_estimated_delivery_date])
                && orders_clean[order_delivered_customer_date] > orders_clean[order_estimated_delivery_date]
        )
    )
Late Delivery % = DIVIDE([Late Delivered Orders], [Eligible Delivered Orders])
```

## Four report pages
1. **Executive Dashboard:** aligned KPI cards for Product Revenue, Orders, Average Order Value, Customers, and Late Delivery %; monthly revenue trend, order-status mix, category revenue, review-score distribution, and delivery days by review score.
2. **Product Performance:** category revenue, item-line counts, and freight value by category. The supplied orders schema has no state field, so no geographic visual is shown.
3. **Customer Analytics:** repeat and one-time customer cards, customer-type donut, order-frequency distribution, and monthly active customers.
4. **Delivery & Satisfaction:** average delivery days, late-delivery %, and average-review cards; review-score distribution; average delivery days by review score.

The included CSVs are synthetic demo data. The report uses the generated summary CSVs for monthly, category, and customer-frequency visuals; these are disconnected from the order-level model to avoid misleading cross-filtering. Regenerate them with the Python pipeline before refreshing after source-data changes.

## Design
Use a consistent 16:9 canvas, restrained 2–3 colour palette, clear titles, consistent currency formatting, and slicers aligned across pages. Add a small footer: data source, refresh date, and metric definitions. Do not use map visuals if the dataset does not contain a reliable geographic field.
