-- =====================================================================================
-- eda_queries.sql — SQL-first part of the Place Laurier EDA (schema laurier_raw)
-- Written in PostgreSQL syntax (Neon). The notebook runs the same file either on Neon
-- (if DATABASE_URL is set) or on an in-memory DuckDB copy of the CSVs (same SQL dialect
-- for everything used here). Each query starts with a line "-- name: <id>".
-- =====================================================================================

-- name: q01_status_mix
-- Status mix on the raw table (duplicates included on purpose: this is what the export shows)
SELECT order_status,
       COUNT(*)                                             AS orders,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)   AS pct
FROM laurier_raw.orders
GROUP BY 1
ORDER BY 2 DESC;

-- name: q02_defect_counts
-- One row per defect type, counted directly in the database
SELECT 'orders: exact duplicate rows' AS defect,
       (SELECT COUNT(*) FROM laurier_raw.orders) - (SELECT COUNT(*) FROM (SELECT DISTINCT * FROM laurier_raw.orders) d) AS n_rows
UNION ALL
SELECT 'order_items: exact duplicate rows',
       (SELECT COUNT(*) FROM laurier_raw.order_items) - (SELECT COUNT(*) FROM (SELECT DISTINCT * FROM laurier_raw.order_items) d)
UNION ALL
SELECT 'order_items: unit_price = 99999 placeholder', (SELECT COUNT(*) FROM laurier_raw.order_items WHERE unit_price >= 99999)
UNION ALL
SELECT 'order_items: quantity = 0', (SELECT COUNT(*) FROM laurier_raw.order_items WHERE quantity = 0)
UNION ALL
SELECT 'order_items: negative freight', (SELECT COUNT(*) FROM laurier_raw.order_items WHERE freight_value < 0)
UNION ALL
SELECT 'orders: delivered before shipped',
       (SELECT COUNT(*) FROM (SELECT DISTINCT * FROM laurier_raw.orders) o WHERE o.delivered_ts < o.shipped_ts)
UNION ALL
SELECT 'orders: no payment row',
       (SELECT COUNT(DISTINCT o.order_id) FROM laurier_raw.orders o
        LEFT JOIN laurier_raw.payments p ON p.order_id = o.order_id WHERE p.order_id IS NULL)
UNION ALL
SELECT 'reviews: on canceled orders',
       (SELECT COUNT(*) FROM laurier_raw.reviews r
        JOIN (SELECT DISTINCT order_id, order_status FROM laurier_raw.orders) o ON o.order_id = r.order_id
        WHERE o.order_status = 'canceled')
UNION ALL
SELECT 'customers: postal_fsa missing', (SELECT COUNT(*) FROM laurier_raw.customers WHERE postal_fsa IS NULL);

-- name: q03_monthly_gmv
-- Monthly GMV and orders on cleaned rows: de-duplicated orders and lines, placeholder price
-- replaced by the catalogue price, quantity-0 lines dropped, freight sign removed.
WITH o AS (SELECT DISTINCT * FROM laurier_raw.orders
           WHERE order_status NOT IN ('canceled', 'unavailable')),
     i AS (SELECT DISTINCT ON (order_id, item_seq) *
           FROM laurier_raw.order_items
           ORDER BY order_id, item_seq, (unit_price >= 99999)),
     ic AS (SELECT i.order_id,
                   i.quantity * CASE WHEN i.unit_price >= 99999 THEN p.list_price ELSE i.unit_price END
                   + ABS(i.freight_value) AS line_value
            FROM i JOIN laurier_raw.products p ON p.product_id = i.product_id
            WHERE i.quantity > 0)
SELECT CAST(date_trunc('month', o.order_purchase_ts) AS DATE) AS month,
       COUNT(DISTINCT o.order_id)                               AS orders,
       ROUND(CAST(SUM(ic.line_value) AS NUMERIC), 2)            AS gmv
FROM o JOIN ic ON ic.order_id = o.order_id
GROUP BY 1
ORDER BY 1;

-- name: q04_late_by_region
-- On-time performance by customer region (delivered orders with consistent timestamps)
SELECT c.region,
       COUNT(*)                                                                   AS delivered,
       ROUND(CAST(AVG(CAST(CAST(o.delivered_ts AS DATE) > o.estimated_delivery_date AS INT)) AS NUMERIC), 3) AS late_rate,
       ROUND(CAST(AVG(EXTRACT(EPOCH FROM (o.delivered_ts - o.order_purchase_ts)) / 86400.0) AS NUMERIC), 2) AS mean_days
FROM (SELECT DISTINCT * FROM laurier_raw.orders) o
JOIN laurier_raw.customers c ON c.customer_id = o.customer_id
WHERE o.delivered_ts IS NOT NULL AND o.delivered_ts >= o.shipped_ts
GROUP BY 1
ORDER BY 3 DESC;

-- name: q05_reviews_late_vs_ontime
-- Review score for on-time vs late deliveries (reviews on canceled orders excluded by the join filter)
SELECT CAST(o.delivered_ts AS DATE) > o.estimated_delivery_date              AS late,
       COUNT(*)                                                               AS reviews,
       ROUND(CAST(AVG(r.review_score) AS NUMERIC), 2)                         AS mean_score,
       ROUND(CAST(AVG(CAST(r.review_score <= 2 AS INT)) AS NUMERIC), 3)       AS share_1_2_stars
FROM laurier_raw.reviews r
JOIN (SELECT DISTINCT * FROM laurier_raw.orders) o ON o.order_id = r.order_id
WHERE o.order_status = 'delivered' AND o.delivered_ts >= o.shipped_ts
GROUP BY 1
ORDER BY 1;

-- name: q06_cancel_by_approval
-- Cancellation rate by approval-delay bucket (orders still 'processing' excluded: outcome unknown)
WITH o AS (SELECT DISTINCT * FROM laurier_raw.orders
           WHERE order_status <> 'processing' AND order_approved_ts IS NOT NULL),
     b AS (SELECT CASE WHEN EXTRACT(EPOCH FROM (order_approved_ts - order_purchase_ts)) / 3600.0 <= 6  THEN '1: <= 6 h'
                       WHEN EXTRACT(EPOCH FROM (order_approved_ts - order_purchase_ts)) / 3600.0 <= 24 THEN '2: 6-24 h'
                       WHEN EXTRACT(EPOCH FROM (order_approved_ts - order_purchase_ts)) / 3600.0 <= 48 THEN '3: 24-48 h'
                       ELSE '4: > 48 h' END AS approval_bucket,
                  order_status
           FROM o)
SELECT approval_bucket,
       COUNT(*)                                                                       AS orders,
       ROUND(CAST(AVG(CAST(order_status = 'canceled' AS INT)) AS NUMERIC), 4)         AS cancel_rate
FROM b
GROUP BY 1
ORDER BY 1;

-- name: q07_top_sellers
-- Seller concentration: top 10 sellers by GMV (non-cancelled orders, cleaned lines)
WITH o AS (SELECT DISTINCT order_id FROM laurier_raw.orders WHERE order_status NOT IN ('canceled', 'unavailable')),
     i AS (SELECT DISTINCT ON (order_id, item_seq) * FROM laurier_raw.order_items
           ORDER BY order_id, item_seq, (unit_price >= 99999)),
     s AS (SELECT i.seller_id,
                  SUM(i.quantity * CASE WHEN i.unit_price >= 99999 THEN p.list_price ELSE i.unit_price END
                      + ABS(i.freight_value)) AS gmv
           FROM i JOIN o ON o.order_id = i.order_id
           JOIN laurier_raw.products p ON p.product_id = i.product_id
           WHERE i.quantity > 0
           GROUP BY 1)
SELECT seller_id,
       ROUND(CAST(gmv AS NUMERIC), 0)                                   AS gmv,
       ROUND(CAST(100.0 * gmv / SUM(gmv) OVER () AS NUMERIC), 2)        AS pct_of_gmv
FROM s
ORDER BY gmv DESC
LIMIT 10;

-- name: q08_category_labels
-- Category label variants (the same category spelled several ways)
SELECT category, COUNT(*) AS products
FROM laurier_raw.products
GROUP BY 1
ORDER BY 1;

-- name: q09_fact_orders
-- The order fact table, one row per order (core columns). On Neon, persist it with:
--   CREATE TABLE laurier.fact_orders AS <this query>;
-- The notebook reconciles its row count and GMV with the pandas fact table.
WITH o AS (SELECT DISTINCT * FROM laurier_raw.orders),
     i AS (SELECT DISTINCT ON (order_id, item_seq) * FROM laurier_raw.order_items
           ORDER BY order_id, item_seq, (unit_price >= 99999)),
     ic AS (SELECT i.order_id, i.quantity,
                   CASE WHEN i.unit_price >= 99999 THEN p.list_price ELSE i.unit_price END AS unit_price,
                   ABS(i.freight_value) AS freight_value
            FROM i JOIN laurier_raw.products p ON p.product_id = i.product_id
            WHERE i.quantity > 0),
     agg AS (SELECT order_id, COUNT(*) AS n_lines,
                    SUM(unit_price * quantity) AS items_value, SUM(freight_value) AS freight
             FROM ic GROUP BY 1),
     pay AS (SELECT order_id, SUM(payment_value) AS payment_value,
                    MAX(CAST(payment_type = 'paiement_en_4' AS INT)) AS is_bnpl
             FROM laurier_raw.payments GROUP BY 1)
SELECT o.order_id, o.customer_id, c.region, o.order_status, o.channel, o.fulfillment,
       o.order_purchase_ts, o.promo_code,
       o.order_status NOT IN ('canceled', 'unavailable')                         AS is_sale,
       agg.n_lines, agg.items_value, agg.freight, agg.items_value + agg.freight  AS order_value,
       EXTRACT(EPOCH FROM (o.order_approved_ts - o.order_purchase_ts)) / 3600.0  AS approval_h,
       CASE WHEN o.delivered_ts >= o.shipped_ts
            THEN EXTRACT(EPOCH FROM (o.delivered_ts - o.order_purchase_ts)) / 86400.0 END AS delivery_days,
       CASE WHEN o.delivered_ts >= o.shipped_ts
            THEN CAST(o.delivered_ts AS DATE) > o.estimated_delivery_date END     AS is_late,
       r.review_score,
       pay.payment_value, COALESCE(pay.is_bnpl, 0) AS is_bnpl, pay.payment_value IS NOT NULL AS has_payment
FROM o
JOIN laurier_raw.customers c ON c.customer_id = o.customer_id
LEFT JOIN agg ON agg.order_id = o.order_id
LEFT JOIN pay ON pay.order_id = o.order_id
LEFT JOIN laurier_raw.reviews r ON r.order_id = o.order_id;

