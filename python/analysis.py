from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
OUT.mkdir(parents=True, exist_ok=True)
REPORTS.mkdir(parents=True, exist_ok=True)

orders = pd.read_csv(RAW / "orders.csv", parse_dates=[
    "order_purchase_timestamp", "order_approved_at",
    "order_delivered_customer_date", "order_estimated_delivery_date"
])
items = pd.read_csv(RAW / "order_items.csv")
reviews = pd.read_csv(RAW / "order_reviews.csv")

# Validate keys before transformation.
assert orders["order_id"].notna().all(), "orders.order_id contains nulls"
assert items["order_id"].notna().all(), "order_items.order_id contains nulls"
assert orders["order_id"].is_unique, "orders must have one row per order_id"

# Standardize text and numeric types.
orders["order_status"] = orders["order_status"].astype("string").str.strip().str.lower()
items["product_category"] = items["product_category"].astype("string").str.strip().str.lower()
items["price"] = pd.to_numeric(items["price"], errors="coerce")
items["freight_value"] = pd.to_numeric(items["freight_value"], errors="coerce")
reviews["review_score"] = pd.to_numeric(reviews["review_score"], errors="coerce")

# Preserve legitimate missing delivery dates; derive metrics only where dates exist.
orders["delivery_days"] = (
    orders["order_delivered_customer_date"] - orders["order_purchase_timestamp"]
).dt.total_seconds() / 86400
orders["is_late"] = np.where(
    orders["order_status"].eq("delivered")
    & orders["order_delivered_customer_date"].notna()
    & orders["order_estimated_delivery_date"].notna(),
    orders["order_delivered_customer_date"] > orders["order_estimated_delivery_date"],
    np.nan
)

# Remove exact duplicate item/review rows only; retain order-level key integrity.
items = items.drop_duplicates()
reviews = reviews.drop_duplicates()

orders.to_csv(OUT / "orders_clean.csv", index=False)
items.to_csv(OUT / "order_items_clean.csv", index=False)
reviews.to_csv(OUT / "order_reviews_clean.csv", index=False)

# Build analysis tables without joining reviews onto item-level rows.
item_sales = items.groupby("order_id", as_index=False).agg(
    product_revenue=("price", "sum"),
    freight_value=("freight_value", "sum"),
    item_count=("order_id", "size")
)
order_fact = orders.merge(item_sales, on="order_id", how="left")
order_fact["product_revenue"] = order_fact["product_revenue"].fillna(0)

monthly = order_fact.assign(
    month=order_fact["order_purchase_timestamp"].dt.to_period("M").astype(str)
).groupby("month", as_index=False).agg(
    orders=("order_id", "nunique"),
    product_revenue=("product_revenue", "sum")
)
monthly.to_csv(REPORTS / "monthly_kpis.csv", index=False)

category = items.groupby("product_category", as_index=False).agg(
    product_revenue=("price", "sum"),
    units=("order_id", "size")
).sort_values("product_revenue", ascending=False)
category.to_csv(REPORTS / "category_performance.csv", index=False)

customer_orders = orders.groupby("customer_id", as_index=False).agg(
    order_count=("order_id", "nunique"),
    first_order=("order_purchase_timestamp", "min"),
    last_order=("order_purchase_timestamp", "max")
)
customer_orders["customer_type"] = np.where(customer_orders["order_count"] > 1, "Repeat", "One-time")
customer_orders.to_csv(REPORTS / "customer_frequency.csv", index=False)

delivery = orders.loc[
    orders["order_status"].eq("delivered")
    & orders["order_delivered_customer_date"].notna()
    & orders["order_estimated_delivery_date"].notna()
].copy()
delivery["late"] = delivery["order_delivered_customer_date"] > delivery["order_estimated_delivery_date"]
delivery_summary = pd.DataFrame([{
    "eligible_delivered_orders": len(delivery),
    "average_delivery_days": delivery["delivery_days"].mean(),
    "late_delivery_count": int(delivery["late"].sum()),
    "late_delivery_pct": delivery["late"].mean() * 100 if len(delivery) else np.nan
}])
delivery_summary.to_csv(REPORTS / "delivery_summary.csv", index=False)

# Compact charts for the portfolio.
if len(monthly):
    plt.figure(figsize=(10, 5))
    plt.plot(monthly["month"], monthly["product_revenue"], marker="o")
    plt.xticks(rotation=60, ha="right")
    plt.title("Monthly Product Revenue")
    plt.xlabel("Month")
    plt.ylabel("Product revenue")
    plt.tight_layout()
    plt.savefig(REPORTS / "monthly_revenue.png", dpi=160)
    plt.close()

if len(category):
    top = category.head(10).sort_values("product_revenue")
    plt.figure(figsize=(9, 5))
    plt.barh(top["product_category"], top["product_revenue"])
    plt.title("Top Product Categories by Revenue")
    plt.xlabel("Product revenue")
    plt.tight_layout()
    plt.savefig(REPORTS / "top_categories.png", dpi=160)
    plt.close()

# Summary is computed from this data run; do not present synthetic demo metrics as real findings.
summary = {
    "orders": int(orders["order_id"].nunique()),
    "customers": int(orders["customer_id"].nunique()),
    "product_revenue": round(float(items["price"].sum()), 2),
    "average_order_value_all_statuses": round(float(items.groupby("order_id")["price"].sum().mean()), 2),
    "repeat_customer_pct": round(float((customer_orders["order_count"] > 1).mean() * 100), 2),
}
(REPORTS / "run_summary.json").write_text(__import__("json").dumps(summary, indent=2), encoding="utf-8")
print("Pipeline complete. Outputs saved under reports/ and data/processed/.")
print(summary)
