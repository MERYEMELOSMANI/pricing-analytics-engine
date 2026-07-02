-- Customer Cohort Retention
-- Groups customers by their first purchase month (cohort)
-- Then tracks what % return each subsequent month
-- Classic SaaS-style retention analysis applied to e-commerce

WITH first_purchase AS (
    -- Each customer's acquisition month
    SELECT
        "Customer ID",
        DATE_TRUNC('month', MIN(InvoiceDate))::DATE AS cohort_month
    FROM transactions
    WHERE IsReturn = 0
      AND "Customer ID" IS NOT NULL
    GROUP BY "Customer ID"
),
customer_activity AS (
    -- Every month a customer was active, with offset from their cohort month
    SELECT
        t."Customer ID",
        fp.cohort_month,
        DATE_TRUNC('month', t.InvoiceDate)::DATE                               AS activity_month,
        DATEDIFF('month', fp.cohort_month,
                 DATE_TRUNC('month', t.InvoiceDate)::DATE)                     AS months_since_first
    FROM transactions t
    JOIN first_purchase fp ON t."Customer ID" = fp."Customer ID"
    WHERE t.IsReturn = 0 AND t."Customer ID" IS NOT NULL
),
cohort_size AS (
    SELECT cohort_month, COUNT(DISTINCT "Customer ID") AS cohort_customers
    FROM first_purchase
    GROUP BY cohort_month
),
retention AS (
    SELECT
        cohort_month,
        months_since_first,
        COUNT(DISTINCT "Customer ID") AS active_customers
    FROM customer_activity
    GROUP BY cohort_month, months_since_first
)
SELECT
    r.cohort_month,
    r.months_since_first,
    r.active_customers,
    cs.cohort_customers,
    ROUND(100.0 * r.active_customers / cs.cohort_customers, 1) AS retention_rate
FROM retention r
JOIN cohort_size cs ON r.cohort_month = cs.cohort_month
WHERE r.months_since_first <= 12
  AND cs.cohort_customers >= 10
ORDER BY r.cohort_month, r.months_since_first;
