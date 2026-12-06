-- PostgreSQL starter schema. Import CSVs into these tables after creating the database.
CREATE TABLE IF NOT EXISTS orders (
    order_id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL,
    order_purchase_timestamp TIMESTAMP,
    order_approved_at TIMESTAMP,
    order_delivered_customer_date TIMESTAMP NULL,
    order_estimated_delivery_date TIMESTAMP NULL,
    order_status TEXT,
    delivery_days NUMERIC,
    is_late BOOLEAN
);

CREATE TABLE IF NOT EXISTS order_items (
    order_item_id BIGSERIAL PRIMARY KEY,
    order_id TEXT NOT NULL REFERENCES orders(order_id),
    product_category TEXT,
    price NUMERIC(12,2),
    freight_value NUMERIC(12,2),
    seller_id INTEGER
);

CREATE TABLE IF NOT EXISTS order_reviews (
    review_id BIGSERIAL PRIMARY KEY,
    order_id TEXT NOT NULL REFERENCES orders(order_id),
    review_score INTEGER CHECK (review_score BETWEEN 1 AND 5)
);

CREATE INDEX IF NOT EXISTS idx_orders_customer ON orders(customer_id);
CREATE INDEX IF NOT EXISTS idx_orders_purchase_date ON orders(order_purchase_timestamp);
CREATE INDEX IF NOT EXISTS idx_items_order ON order_items(order_id);
