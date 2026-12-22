USE blinkit_ops;

-- A1/A2: Base table row counts and order-table sums for load validation.
SELECT COUNT(*) AS clusters_rows FROM clusters;
SELECT COUNT(*) AS dark_stores_rows FROM dark_stores;
SELECT COUNT(*) AS categories_rows FROM categories;
SELECT COUNT(*) AS orders_rows FROM orders;
SELECT SUM(delivery_minutes) AS total_delivery_minutes,
       SUM(order_value_inr) AS total_order_value_inr
FROM orders;

-- A4a: Count orders whose store does not exist.
SELECT COUNT(*) AS missing_store_orders
FROM orders AS o
LEFT JOIN dark_stores AS ds ON o.store_id = ds.store_id
WHERE ds.store_id IS NULL;

-- A4b: Correct order count per store; COUNT(order_id) ignores unmatched NULL rows.
SELECT ds.store_id, ds.store_name, COUNT(o.order_id) AS order_count
FROM dark_stores AS ds
LEFT JOIN orders AS o ON ds.store_id = o.store_id
GROUP BY ds.store_id, ds.store_name
ORDER BY order_count ASC, ds.store_id;

-- A4c: Deliberately compare COUNT(*) with COUNT(order_id).
SELECT ds.store_id, ds.store_name, COUNT(*) AS row_count
FROM dark_stores AS ds
LEFT JOIN orders AS o ON ds.store_id = o.store_id
GROUP BY ds.store_id, ds.store_name
ORDER BY row_count ASC, ds.store_id;

-- A5: Execute these statements in order in one MySQL session.
START TRANSACTION;
SELECT COUNT(*) AS store16_week8_orders
FROM orders
WHERE store_id = 16 AND order_week = 8;
DELETE FROM orders
WHERE store_id = 16 AND order_week = 8;
SELECT COUNT(*) AS orders_after_delete FROM orders;
ROLLBACK;
SELECT COUNT(*) AS orders_after_rollback FROM orders;

-- C1: City-level performance.
SELECT c.city,
       COUNT(*) AS orders,
       ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct,
       ROUND(AVG(o.delivery_minutes), 2) AS avg_delivery_minutes
FROM orders AS o
JOIN dark_stores AS ds ON o.store_id = ds.store_id
JOIN clusters AS c ON ds.cluster_id = c.cluster_id
GROUP BY c.city
ORDER BY c.city;

-- C2: Hour-level performance.
SELECT o.order_hour,
       COUNT(*) AS orders,
       ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct,
       ROUND(AVG(o.delivery_minutes), 2) AS avg_delivery_minutes
FROM orders AS o
GROUP BY o.order_hour
ORDER BY o.order_hour;

-- C3: Cluster-level performance.
SELECT c.cluster_name, c.city,
       COUNT(*) AS orders,
       ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct,
       ROUND(AVG(o.delivery_minutes), 2) AS avg_delivery_minutes
FROM orders AS o
JOIN dark_stores AS ds ON o.store_id = ds.store_id
JOIN clusters AS c ON ds.cluster_id = c.cluster_id
GROUP BY c.cluster_id, c.cluster_name, c.city
ORDER BY compliance_pct ASC;

-- C4: Category-level performance.
SELECT cat.category_name,
       COUNT(*) AS orders,
       ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct,
       ROUND(AVG(o.delivery_minutes), 2) AS avg_delivery_minutes
FROM orders AS o
JOIN categories AS cat ON o.category_id = cat.category_id
GROUP BY cat.category_id, cat.category_name
ORDER BY compliance_pct ASC;

-- C5: Qualifying cluster/day-part cells ranked by lowest compliance.
WITH cell_stats AS (
    SELECT c.cluster_name, o.day_part,
           COUNT(*) AS orders,
           ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct
    FROM orders AS o
    JOIN dark_stores AS ds ON o.store_id = ds.store_id
    JOIN clusters AS c ON ds.cluster_id = c.cluster_id
    GROUP BY c.cluster_id, c.cluster_name, o.day_part
    HAVING COUNT(*) >= 100
), ranked_cells AS (
    SELECT cluster_name, day_part, orders, compliance_pct,
           RANK() OVER (ORDER BY compliance_pct ASC) AS rnk
    FROM cell_stats
)
SELECT cluster_name, day_part, orders, compliance_pct, rnk
FROM ranked_cells
WHERE rnk <= 3
ORDER BY rnk;

-- C6: Lowest-compliance cluster within each city.
WITH cluster_stats AS (
    SELECT c.city, c.cluster_name,
           COUNT(*) AS orders,
           ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct
    FROM orders AS o
    JOIN dark_stores AS ds ON o.store_id = ds.store_id
    JOIN clusters AS c ON ds.cluster_id = c.cluster_id
    GROUP BY c.city, c.cluster_id, c.cluster_name
), ranked AS (
    SELECT cluster_stats.*,
           RANK() OVER (PARTITION BY city ORDER BY compliance_pct ASC) AS rnk
    FROM cluster_stats
)
SELECT city, cluster_name, orders, compliance_pct
FROM ranked
WHERE rnk = 1
ORDER BY city;

-- C7: Stores more than 20 percentage points below network compliance.
WITH store_stats AS (
    SELECT ds.store_id, ds.store_name,
           COUNT(*) AS orders,
           ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct
    FROM orders AS o
    JOIN dark_stores AS ds ON o.store_id = ds.store_id
    GROUP BY ds.store_id, ds.store_name
)
SELECT *
FROM store_stats
WHERE compliance_pct < (
    SELECT 100.0 * SUM(within_10_min) / COUNT(*) FROM orders
) - 20
ORDER BY compliance_pct ASC;

-- C8: Weekly compliance by city.
SELECT c.city, o.order_week,
       COUNT(*) AS orders,
       ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct
FROM orders AS o
JOIN dark_stores AS ds ON o.store_id = ds.store_id
JOIN clusters AS c ON ds.cluster_id = c.cluster_id
GROUP BY c.city, o.order_week
ORDER BY c.city, o.order_week;

-- C9: Top three cluster/day-part cells by late-order count.
SELECT c.cluster_name, o.day_part,
       COUNT(*) AS late_orders,
       SUM(o.order_value_inr) AS late_order_value_inr
FROM orders AS o
JOIN dark_stores AS ds ON o.store_id = ds.store_id
JOIN clusters AS c ON ds.cluster_id = c.cluster_id
WHERE o.delivery_minutes > 10
GROUP BY c.cluster_id, c.cluster_name, o.day_part
ORDER BY late_orders DESC
LIMIT 3;

-- C9b: Total late orders across the network.
SELECT COUNT(*) AS total_late_orders
FROM orders
WHERE delivery_minutes > 10;

-- C10a: Distinct counts for selectivity calculations.
SELECT COUNT(*) AS total_rows,
       COUNT(DISTINCT order_id) AS distinct_order_id,
       COUNT(DISTINCT store_id) AS distinct_store_id,
       COUNT(DISTINCT category_id) AS distinct_category_id,
       COUNT(DISTINCT order_hour) AS distinct_order_hour,
       COUNT(DISTINCT day_part) AS distinct_day_part
FROM orders;

-- C10b: Composite index and its column order.
CREATE INDEX idx_orders_store_hour ON orders (store_id, order_hour);
SHOW INDEX FROM orders WHERE Key_name = 'idx_orders_store_hour';

-- D1-H2: Compare Fresh Produce with all other categories outside the
-- Koramangala-HSR Afternoon bottleneck cell.
SELECT CASE
           WHEN cat.category_name = 'Fresh Produce' THEN 'Fresh Produce'
           ELSE 'All other categories'
       END AS category_group,
       COUNT(*) AS orders,
       ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct
FROM orders AS o
JOIN categories AS cat ON o.category_id = cat.category_id
JOIN dark_stores AS ds ON o.store_id = ds.store_id
JOIN clusters AS c ON ds.cluster_id = c.cluster_id
WHERE NOT (c.cluster_name = 'Koramangala-HSR' AND o.day_part = 'Afternoon')
GROUP BY category_group
ORDER BY category_group;
