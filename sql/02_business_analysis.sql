-- 1. Monthly revenue and order volume
SELECT DATE_TRUNC('month', o.order_purchase_timestamp)::date AS month,
       COUNT(DISTINCT o.order_id) AS orders,
       ROUND(SUM(oi.price), 2) AS product_revenue
FROM orders o
JOIN order_items oi USING (order_id)
GROUP BY 1
ORDER BY 1;

-- 2. Category performance
SELECT product_category,
       COUNT(*) AS item_count,
       ROUND(SUM(price), 2) AS product_revenue,
       ROUND(AVG(price), 2) AS average_item_price
FROM order_items
GROUP BY product_category
ORDER BY product_revenue DESC;

-- 3. Customers who placed more than one order
WITH customer_frequency AS (
    SELECT customer_id, COUNT(DISTINCT order_id) AS order_count
    FROM orders
    GROUP BY customer_id
)
SELECT customer_id, order_count,
       DENSE_RANK() OVER (ORDER BY order_count DESC) AS frequency_rank
FROM customer_frequency
WHERE order_count > 1
ORDER BY order_count DESC;

-- 4. Customers who never placed an order (if a customers table is loaded)
-- SELECT c.customer_id
-- FROM customers c
-- LEFT JOIN orders o ON o.customer_id = c.customer_id
-- WHERE o.order_id IS NULL;

-- 5. Delivery performance: exclude orders without valid delivery dates
SELECT COUNT(*) AS eligible_delivered_orders,
       ROUND(AVG(EXTRACT(EPOCH FROM
           (order_delivered_customer_date - order_purchase_timestamp))/86400.0), 2)
           AS avg_delivery_days,
       ROUND(100.0 * COUNT(*) FILTER (
           WHERE order_delivered_customer_date > order_estimated_delivery_date
       ) / NULLIF(COUNT(*), 0), 2) AS late_delivery_pct
FROM orders
WHERE order_status = 'delivered'
  AND order_delivered_customer_date IS NOT NULL
  AND order_estimated_delivery_date IS NOT NULL;

-- 6. Second-highest distinct order value (window function practice)
WITH order_values AS (
    SELECT order_id, SUM(price) AS order_value
    FROM order_items
    GROUP BY order_id
),
ranked AS (
    SELECT *, DENSE_RANK() OVER (ORDER BY order_value DESC) AS rnk
    FROM order_values
)
SELECT order_id, order_value
FROM ranked
WHERE rnk = 2;
