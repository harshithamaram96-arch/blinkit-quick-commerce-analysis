-- A3: loaded row counts and order sums
SELECT COUNT(*) AS clusters FROM clusters;
SELECT COUNT(*) AS dark_stores FROM dark_stores;
SELECT COUNT(*) AS categories FROM categories;
SELECT COUNT(*) AS orders FROM orders;
SELECT SUM(delivery_minutes) AS sum_delivery_minutes,
       SUM(order_value_inr) AS sum_order_value_inr
FROM orders;

-- A4a: orders without a matching store
SELECT COUNT(*) AS orphan_orders
FROM orders
LEFT JOIN dark_stores ON orders.store_id = dark_stores.store_id
WHERE dark_stores.store_id IS NULL;

-- A4b: count matched orders for every store
SELECT dark_stores.store_id, dark_stores.store_name,
       COUNT(orders.order_id) AS orders
FROM dark_stores
LEFT JOIN orders ON dark_stores.store_id = orders.store_id
GROUP BY dark_stores.store_id, dark_stores.store_name
ORDER BY orders ASC, dark_stores.store_id ASC;

-- A4c: count joined rows for every store
SELECT dark_stores.store_id, dark_stores.store_name,
       COUNT(*) AS joined_rows
FROM dark_stores
LEFT JOIN orders ON dark_stores.store_id = orders.store_id
GROUP BY dark_stores.store_id, dark_stores.store_name
ORDER BY joined_rows ASC, dark_stores.store_id ASC;

-- A5: transaction and rollback demonstration
START TRANSACTION;
SELECT COUNT(*) AS store_16_week_8_orders
FROM orders
WHERE store_id = 16 AND order_week = 8;
DELETE FROM orders
WHERE store_id = 16 AND order_week = 8;
SELECT COUNT(*) AS orders_after_delete FROM orders;
ROLLBACK;
SELECT COUNT(*) AS orders_after_rollback FROM orders;

-- C1: city
SELECT clusters.city,
       COUNT(*) AS orders,
       ROUND(100.0 * SUM(orders.within_10_min) / COUNT(*), 1) AS compliance_pct,
       ROUND(AVG(orders.delivery_minutes), 2) AS avg_delivery_minutes
FROM orders
JOIN dark_stores ON orders.store_id = dark_stores.store_id
JOIN clusters ON dark_stores.cluster_id = clusters.cluster_id
GROUP BY clusters.city
ORDER BY clusters.city;

-- C2: hour
SELECT orders.order_hour,
       COUNT(*) AS orders,
       ROUND(100.0 * SUM(orders.within_10_min) / COUNT(*), 1) AS compliance_pct,
       ROUND(AVG(orders.delivery_minutes), 2) AS avg_delivery_minutes
FROM orders
GROUP BY orders.order_hour
ORDER BY orders.order_hour;

-- C3: cluster
SELECT clusters.cluster_name, clusters.city,
       COUNT(*) AS orders,
       ROUND(100.0 * SUM(orders.within_10_min) / COUNT(*), 1) AS compliance_pct,
       ROUND(AVG(orders.delivery_minutes), 2) AS avg_delivery_minutes
FROM orders
JOIN dark_stores ON orders.store_id = dark_stores.store_id
JOIN clusters ON dark_stores.cluster_id = clusters.cluster_id
GROUP BY clusters.cluster_name, clusters.city
ORDER BY compliance_pct ASC, clusters.cluster_name ASC;

-- C4: category
SELECT categories.category_name,
       COUNT(*) AS orders,
       ROUND(100.0 * SUM(orders.within_10_min) / COUNT(*), 1) AS compliance_pct,
       ROUND(AVG(orders.delivery_minutes), 2) AS avg_delivery_minutes
FROM orders
JOIN categories ON orders.category_id = categories.category_id
GROUP BY categories.category_name
ORDER BY compliance_pct ASC, categories.category_name ASC;

-- C5: three qualifying bottleneck cells
WITH cell_stats AS (
    SELECT clusters.cluster_name, orders.day_part,
           COUNT(*) AS orders,
           ROUND(100.0 * SUM(orders.within_10_min) / COUNT(*), 1) AS compliance_pct
    FROM orders
    JOIN dark_stores ON orders.store_id = dark_stores.store_id
    JOIN clusters ON dark_stores.cluster_id = clusters.cluster_id
    GROUP BY clusters.cluster_name, orders.day_part
    HAVING COUNT(*) >= 100
),
ranked_cells AS (
    SELECT cell_stats.*,
           RANK() OVER (ORDER BY compliance_pct ASC) AS rnk
    FROM cell_stats
)
SELECT cluster_name, day_part, orders, compliance_pct, rnk
FROM ranked_cells
WHERE rnk <= 3
ORDER BY rnk, cluster_name, day_part;

-- C6: worst cluster in each city
WITH cluster_stats AS (
    SELECT clusters.city, clusters.cluster_name,
           COUNT(*) AS orders,
           ROUND(100.0 * SUM(orders.within_10_min) / COUNT(*), 1) AS compliance_pct
    FROM orders
    JOIN dark_stores ON orders.store_id = dark_stores.store_id
    JOIN clusters ON dark_stores.cluster_id = clusters.cluster_id
    GROUP BY clusters.city, clusters.cluster_name
),
ranked_clusters AS (
    SELECT cluster_stats.*,
           RANK() OVER (PARTITION BY city ORDER BY compliance_pct ASC) AS rnk
    FROM cluster_stats
)
SELECT city, cluster_name, orders, compliance_pct
FROM ranked_clusters
WHERE rnk = 1
ORDER BY city;

-- C7: stores more than 20 percentage points below network compliance
WITH store_stats AS (
    SELECT dark_stores.store_id, dark_stores.store_name,
           COUNT(orders.order_id) AS orders,
           ROUND(100.0 * SUM(orders.within_10_min) / COUNT(*), 1) AS compliance_pct
    FROM dark_stores
    JOIN orders ON dark_stores.store_id = orders.store_id
    GROUP BY dark_stores.store_id, dark_stores.store_name
)
SELECT store_id, store_name, orders, compliance_pct
FROM store_stats
WHERE compliance_pct < (
    SELECT ROUND(100.0 * SUM(within_10_min) / COUNT(*), 1) - 20
    FROM orders
)
ORDER BY compliance_pct ASC, store_id;

-- C8: weekly city trend
SELECT clusters.city, orders.order_week,
       COUNT(*) AS orders,
       ROUND(100.0 * SUM(orders.within_10_min) / COUNT(*), 1) AS compliance_pct
FROM orders
JOIN dark_stores ON orders.store_id = dark_stores.store_id
JOIN clusters ON dark_stores.cluster_id = clusters.cluster_id
GROUP BY clusters.city, orders.order_week
ORDER BY clusters.city, orders.order_week;

-- C9: top three cells by late orders
SELECT clusters.cluster_name, orders.day_part,
       COUNT(*) AS late_orders,
       SUM(orders.order_value_inr) AS late_order_value_inr
FROM orders
JOIN dark_stores ON orders.store_id = dark_stores.store_id
JOIN clusters ON dark_stores.cluster_id = clusters.cluster_id
WHERE orders.delivery_minutes > 10
GROUP BY clusters.cluster_name, orders.day_part
ORDER BY late_orders DESC, clusters.cluster_name, orders.day_part
LIMIT 3;

-- C9b: all late orders
SELECT COUNT(*) AS late_orders
FROM orders
WHERE delivery_minutes > 10;

-- C10: index selection, selectivity, and left-prefix reasoning
-- C10(a): order row count and distinct values
SELECT COUNT(*) AS orders,
       COUNT(DISTINCT order_id) AS distinct_order_id,
       COUNT(DISTINCT store_id) AS distinct_store_id,
       COUNT(DISTINCT category_id) AS distinct_category_id,
       COUNT(DISTINCT order_hour) AS distinct_order_hour,
       COUNT(DISTINCT day_part) AS distinct_day_part
FROM orders;

-- C10(b): composite index for store and hour filters
CREATE INDEX idx_orders_store_hour ON orders (store_id, order_hour);
SHOW INDEX FROM orders;
-- C10(c): filter-support reasoning is documented in README.md.

-- D1-H2: Fresh Produce versus all other categories outside one cell
SELECT IF(categories.category_name = 'Fresh Produce',
          'Fresh Produce', 'All other categories') AS category_group,
       COUNT(*) AS orders,
       ROUND(100.0 * SUM(orders.within_10_min) / COUNT(*), 1) AS compliance_pct
FROM orders
JOIN categories ON orders.category_id = categories.category_id
JOIN dark_stores ON orders.store_id = dark_stores.store_id
JOIN clusters ON dark_stores.cluster_id = clusters.cluster_id
WHERE NOT (clusters.cluster_name = 'Koramangala-HSR'
           AND orders.day_part = 'Afternoon')
GROUP BY category_group
ORDER BY category_group;
