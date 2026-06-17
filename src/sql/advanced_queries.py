"""
Advanced SQL Analysis Queries for FinRisk Analytics
====================================================
15+ production-grade SQL queries demonstrating:
- Window Functions (ROW_NUMBER, RANK, LAG, LEAD, NTILE)
- Complex CTEs (multi-level, recursive patterns)
- RFM Analysis
- Fraud Pattern Detection
- Customer Segmentation
- Time-series analysis
"""

QUERIES = {

# ─────────────────────────────────────────────────────────────
# 1. Executive KPI Dashboard
# ─────────────────────────────────────────────────────────────
"01_executive_kpis": """
WITH stats AS (
    SELECT
        COUNT(*)                                AS total_transactions,
        SUM(amount)                             AS total_volume,
        AVG(amount)                             AS avg_transaction,
        SUM(is_fraud)                           AS total_fraud_cases,
        SUM(CASE WHEN is_fraud=1 THEN amount ELSE 0 END) AS fraud_volume,
        COUNT(DISTINCT customer_id)             AS active_customers,
        COUNT(DISTINCT merchant_id)             AS active_merchants,
        MIN(timestamp)                          AS period_start,
        MAX(timestamp)                          AS period_end
    FROM transactions
),
rates AS (
    SELECT *,
        ROUND(total_fraud_cases * 100.0 / total_transactions, 3) AS fraud_rate_pct,
        ROUND(fraud_volume * 100.0 / total_volume, 3)            AS fraud_volume_pct,
        ROUND(total_volume / 1000000.0, 2)                       AS volume_millions
    FROM stats
)
SELECT * FROM rates;
""",

# ─────────────────────────────────────────────────────────────
# 2. RFM Analysis (Recency, Frequency, Monetary)
# ─────────────────────────────────────────────────────────────
"02_rfm_analysis": """
WITH rfm_raw AS (
    SELECT
        customer_id,
        JULIANDAY('2025-01-01') - JULIANDAY(MAX(timestamp)) AS recency_days,
        COUNT(*)                                              AS frequency,
        SUM(amount)                                           AS monetary
    FROM transactions
    WHERE is_fraud = 0
    GROUP BY customer_id
),
rfm_scores AS (
    SELECT *,
        NTILE(5) OVER (ORDER BY recency_days DESC)  AS r_score,
        NTILE(5) OVER (ORDER BY frequency ASC)       AS f_score,
        NTILE(5) OVER (ORDER BY monetary ASC)         AS m_score
    FROM rfm_raw
),
rfm_final AS (
    SELECT *,
        (r_score + f_score + m_score) AS rfm_total,
        CASE
            WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
            WHEN r_score >= 3 AND f_score >= 3 THEN 'Loyal Customers'
            WHEN r_score >= 4 AND f_score <= 2 THEN 'Recent Customers'
            WHEN r_score >= 3 AND f_score >= 1 AND m_score >= 3 THEN 'Potential Loyalists'
            WHEN r_score <= 2 AND f_score >= 3 AND m_score >= 3 THEN 'At Risk'
            WHEN r_score <= 2 AND f_score >= 4 AND m_score >= 4 THEN 'Cannot Lose Them'
            WHEN r_score <= 2 AND f_score <= 2 THEN 'Hibernating'
            ELSE 'Needs Attention'
        END AS rfm_segment
    FROM rfm_scores
)
SELECT
    rfm_segment,
    COUNT(*)                         AS customer_count,
    ROUND(AVG(recency_days), 1)      AS avg_recency_days,
    ROUND(AVG(frequency), 1)         AS avg_transactions,
    ROUND(AVG(monetary), 2)          AS avg_lifetime_value,
    ROUND(SUM(monetary), 2)          AS total_segment_value
FROM rfm_final
GROUP BY rfm_segment
ORDER BY total_segment_value DESC;
""",

# ─────────────────────────────────────────────────────────────
# 3. Fraud Pattern by Hour (Time-Series)
# ─────────────────────────────────────────────────────────────
"03_fraud_by_hour": """
WITH hourly AS (
    SELECT
        hour,
        COUNT(*)                AS total_tx,
        SUM(is_fraud)           AS fraud_count,
        SUM(amount)             AS total_amount,
        SUM(CASE WHEN is_fraud=1 THEN amount ELSE 0 END) AS fraud_amount
    FROM transactions
    GROUP BY hour
)
SELECT
    hour,
    total_tx,
    fraud_count,
    ROUND(fraud_count * 100.0 / total_tx, 2)    AS fraud_rate_pct,
    ROUND(total_amount, 2)                        AS total_amount,
    ROUND(fraud_amount, 2)                        AS fraud_amount,
    ROUND(fraud_amount * 100.0 / total_amount, 2) AS fraud_amount_pct,
    -- Moving average fraud rate
    ROUND(AVG(fraud_count * 100.0 / total_tx)
        OVER (ORDER BY hour ROWS BETWEEN 2 PRECEDING AND 2 FOLLOWING), 2) AS ma5_fraud_rate
FROM hourly
ORDER BY hour;
""",

# ─────────────────────────────────────────────────────────────
# 4. Top Fraud Merchants with Risk Score
# ─────────────────────────────────────────────────────────────
"04_merchant_risk_score": """
WITH merchant_stats AS (
    SELECT
        t.merchant_id,
        m.merchant_name,
        m.category,
        m.is_online,
        COUNT(*)                  AS total_tx,
        SUM(t.is_fraud)           AS fraud_count,
        SUM(t.amount)             AS total_volume,
        SUM(CASE WHEN t.is_fraud=1 THEN t.amount ELSE 0 END) AS fraud_volume,
        AVG(t.amount)             AS avg_ticket
    FROM transactions t
    JOIN merchants m ON t.merchant_id = m.merchant_id
    GROUP BY t.merchant_id, m.merchant_name, m.category, m.is_online
    HAVING total_tx >= 10
),
ranked AS (
    SELECT *,
        ROUND(fraud_count * 100.0 / total_tx, 2)          AS fraud_rate,
        ROUND(fraud_volume * 100.0 / total_volume, 2)      AS fraud_volume_pct,
        -- Composite risk score (0–100)
        ROUND(
            (fraud_count * 100.0 / total_tx) * 0.4 +
            (fraud_volume * 100.0 / total_volume) * 0.4 +
            (is_online * 20)
        , 1) AS risk_score,
        RANK() OVER (ORDER BY fraud_count * 1.0 / total_tx DESC) AS fraud_rank
    FROM merchant_stats
)
SELECT
    merchant_id, merchant_name, category,
    CASE WHEN is_online=1 THEN 'Online' ELSE 'Physical' END AS merchant_type,
    total_tx, fraud_count, fraud_rate,
    ROUND(total_volume, 2) AS total_volume,
    ROUND(fraud_volume, 2) AS fraud_volume,
    fraud_volume_pct, risk_score, fraud_rank,
    CASE
        WHEN risk_score >= 60 THEN 'CRITICAL'
        WHEN risk_score >= 40 THEN 'HIGH'
        WHEN risk_score >= 20 THEN 'MEDIUM'
        ELSE 'LOW'
    END AS risk_level
FROM ranked
WHERE fraud_count >= 3
ORDER BY risk_score DESC
LIMIT 30;
""",

# ─────────────────────────────────────────────────────────────
# 5. Customer Risk Segmentation
# ─────────────────────────────────────────────────────────────
"05_customer_risk_profile": """
WITH cust_stats AS (
    SELECT
        t.customer_id,
        c.first_name || ' ' || c.last_name AS customer_name,
        c.credit_score, c.risk_tier, c.annual_income,
        COUNT(*)                            AS total_tx,
        SUM(t.is_fraud)                     AS fraud_flag_count,
        SUM(t.amount)                       AS total_spent,
        AVG(t.amount)                       AS avg_tx_amount,
        MAX(t.amount)                       AS max_tx_amount,
        SUM(t.is_cross_border)              AS cross_border_count,
        SUM(t.is_night)                     AS night_tx_count,
        COUNT(DISTINCT t.merchant_category) AS category_diversity
    FROM transactions t
    JOIN customers c ON t.customer_id = c.customer_id
    GROUP BY t.customer_id
),
scored AS (
    SELECT *,
        -- Behavioral risk score
        ROUND(
            (fraud_flag_count * 25.0 / NULLIF(total_tx, 0)) +
            (cross_border_count * 10.0 / NULLIF(total_tx, 0)) +
            (night_tx_count * 5.0 / NULLIF(total_tx, 0)) +
            CASE WHEN credit_score < 580 THEN 20
                 WHEN credit_score < 670 THEN 10
                 ELSE 0 END
        , 2) AS behavioral_risk_score,
        NTILE(10) OVER (ORDER BY total_spent DESC) AS spending_decile
    FROM cust_stats
)
SELECT
    customer_id, customer_name, credit_score, risk_tier,
    total_tx, fraud_flag_count,
    ROUND(fraud_flag_count * 100.0 / total_tx, 2) AS fraud_rate_pct,
    ROUND(total_spent, 2) AS total_spent,
    ROUND(avg_tx_amount, 2) AS avg_tx_amount,
    cross_border_count, night_tx_count,
    behavioral_risk_score, spending_decile,
    CASE
        WHEN behavioral_risk_score >= 30 THEN 'HIGH RISK'
        WHEN behavioral_risk_score >= 15 THEN 'MEDIUM RISK'
        ELSE 'LOW RISK'
    END AS customer_risk_label
FROM scored
ORDER BY behavioral_risk_score DESC
LIMIT 50;
""",

# ─────────────────────────────────────────────────────────────
# 6. Monthly Trend Analysis with YoY Growth
# ─────────────────────────────────────────────────────────────
"06_monthly_trend": """
WITH monthly AS (
    SELECT
        strftime('%Y', timestamp) AS year,
        strftime('%m', timestamp) AS month,
        strftime('%Y-%m', timestamp) AS period,
        COUNT(*)           AS tx_count,
        SUM(amount)        AS volume,
        SUM(is_fraud)      AS fraud_count,
        AVG(amount)        AS avg_amount
    FROM transactions
    GROUP BY period
),
with_lag AS (
    SELECT *,
        LAG(tx_count, 1) OVER (ORDER BY period) AS prev_tx_count,
        LAG(volume, 1)   OVER (ORDER BY period) AS prev_volume,
        LAG(fraud_count, 1) OVER (ORDER BY period) AS prev_fraud
    FROM monthly
)
SELECT
    period, year, month,
    tx_count, ROUND(volume, 2) AS volume,
    fraud_count,
    ROUND(fraud_count * 100.0 / tx_count, 2) AS fraud_rate_pct,
    ROUND(avg_amount, 2) AS avg_amount,
    -- MoM growth
    ROUND((tx_count - prev_tx_count) * 100.0 / NULLIF(prev_tx_count, 0), 1) AS tx_mom_growth_pct,
    ROUND((volume - prev_volume) * 100.0 / NULLIF(prev_volume, 0), 1)       AS vol_mom_growth_pct,
    -- Running totals
    SUM(tx_count) OVER (PARTITION BY year ORDER BY period) AS ytd_tx_count,
    ROUND(SUM(volume) OVER (PARTITION BY year ORDER BY period), 2) AS ytd_volume
FROM with_lag
ORDER BY period;
""",

# ─────────────────────────────────────────────────────────────
# 7. Fraud Velocity Detection (Rapid-fire fraud pattern)
# ─────────────────────────────────────────────────────────────
"07_fraud_velocity": """
WITH tx_ordered AS (
    SELECT
        customer_id, transaction_id, timestamp, amount, is_fraud,
        LAG(timestamp) OVER (PARTITION BY customer_id ORDER BY timestamp) AS prev_ts,
        LAG(amount)    OVER (PARTITION BY customer_id ORDER BY timestamp) AS prev_amount,
        ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY timestamp)   AS tx_seq
    FROM transactions
),
velocity AS (
    SELECT *,
        -- Minutes since last transaction
        ROUND(
            (JULIANDAY(timestamp) - JULIANDAY(prev_ts)) * 24 * 60, 1
        ) AS minutes_since_last_tx,
        -- Flag: same customer, < 5 minutes apart
        CASE WHEN
            (JULIANDAY(timestamp) - JULIANDAY(prev_ts)) * 24 * 60 < 5
        THEN 1 ELSE 0 END AS is_rapid_tx
    FROM tx_ordered
    WHERE prev_ts IS NOT NULL
)
SELECT
    customer_id,
    COUNT(*) AS rapid_tx_count,
    SUM(is_fraud) AS fraud_in_rapid,
    ROUND(SUM(amount), 2) AS rapid_tx_volume,
    ROUND(AVG(minutes_since_last_tx), 2) AS avg_gap_minutes,
    MIN(timestamp) AS first_rapid_ts,
    MAX(timestamp) AS last_rapid_ts
FROM velocity
WHERE is_rapid_tx = 1
GROUP BY customer_id
HAVING rapid_tx_count >= 3
ORDER BY fraud_in_rapid DESC, rapid_tx_count DESC
LIMIT 20;
""",

# ─────────────────────────────────────────────────────────────
# 8. Category Fraud Heatmap
# ─────────────────────────────────────────────────────────────
"08_category_heatmap": """
SELECT
    merchant_category,
    is_online,
    COUNT(*)                  AS total_tx,
    SUM(is_fraud)             AS fraud_count,
    ROUND(SUM(is_fraud) * 100.0 / COUNT(*), 2) AS fraud_rate_pct,
    ROUND(AVG(amount), 2)     AS avg_amount,
    ROUND(SUM(amount), 2)     AS total_volume,
    ROUND(SUM(CASE WHEN is_fraud=1 THEN amount ELSE 0 END), 2) AS fraud_volume,
    -- Rank within all categories
    RANK() OVER (ORDER BY SUM(is_fraud) * 100.0 / COUNT(*) DESC) AS fraud_rate_rank
FROM transactions
GROUP BY merchant_category, is_online
ORDER BY fraud_rate_pct DESC;
""",

# ─────────────────────────────────────────────────────────────
# 9. Cross-border Risk Analysis
# ─────────────────────────────────────────────────────────────
"09_cross_border_risk": """
WITH border_stats AS (
    SELECT
        is_cross_border,
        merchant_category,
        COUNT(*)          AS tx_count,
        SUM(is_fraud)     AS fraud_count,
        SUM(amount)       AS total_amount,
        AVG(amount)       AS avg_amount
    FROM transactions
    GROUP BY is_cross_border, merchant_category
)
SELECT
    CASE is_cross_border WHEN 1 THEN 'Cross-Border' ELSE 'Domestic' END AS tx_type,
    merchant_category,
    tx_count,
    fraud_count,
    ROUND(fraud_count * 100.0 / tx_count, 2) AS fraud_rate_pct,
    ROUND(avg_amount, 2) AS avg_amount,
    ROUND(total_amount, 2) AS total_amount,
    -- Cross-border vs domestic fraud multiplier
    ROUND(
        fraud_count * 1.0 / tx_count /
        NULLIF(MIN(fraud_count * 1.0 / tx_count) OVER (
            PARTITION BY merchant_category
        ), 0)
    , 2) AS fraud_multiplier_vs_domestic
FROM border_stats
ORDER BY merchant_category, is_cross_border DESC;
""",

# ─────────────────────────────────────────────────────────────
# 10. Customer Lifetime Value + Fraud Risk Matrix
# ─────────────────────────────────────────────────────────────
"10_clv_fraud_matrix": """
WITH clv AS (
    SELECT
        t.customer_id,
        c.risk_tier,
        c.credit_score,
        COUNT(DISTINCT strftime('%Y-%m', t.timestamp)) AS active_months,
        SUM(t.amount) AS total_spend,
        SUM(t.is_fraud) AS fraud_incidents,
        COUNT(*) AS total_tx
    FROM transactions t
    JOIN customers c ON t.customer_id = c.customer_id
    GROUP BY t.customer_id, c.risk_tier, c.credit_score
),
segmented AS (
    SELECT *,
        -- CLV proxy: avg monthly spend
        ROUND(total_spend / NULLIF(active_months, 0), 2) AS monthly_clv,
        -- Fraud frequency
        ROUND(fraud_incidents * 100.0 / total_tx, 2) AS fraud_freq_pct,
        NTILE(4) OVER (ORDER BY total_spend DESC)        AS clv_quartile,
        NTILE(4) OVER (ORDER BY fraud_incidents DESC)    AS fraud_quartile
    FROM clv
)
SELECT
    risk_tier,
    clv_quartile,
    COUNT(*) AS customers,
    ROUND(AVG(monthly_clv), 2) AS avg_monthly_clv,
    ROUND(SUM(total_spend), 2) AS total_segment_value,
    SUM(fraud_incidents) AS total_fraud_incidents,
    ROUND(AVG(fraud_freq_pct), 2) AS avg_fraud_freq_pct,
    ROUND(AVG(credit_score), 0) AS avg_credit_score
FROM segmented
GROUP BY risk_tier, clv_quartile
ORDER BY risk_tier, clv_quartile;
""",

# ─────────────────────────────────────────────────────────────
# 11. Anomaly Detection: Outlier Transactions
# ─────────────────────────────────────────────────────────────
"11_outlier_transactions": """
WITH category_stats AS (
    SELECT
        merchant_category,
        AVG(amount) AS cat_avg,
        -- Approximate std using variance
        AVG(amount * amount) - AVG(amount) * AVG(amount) AS cat_variance
    FROM transactions
    WHERE is_fraud = 0
    GROUP BY merchant_category
),
zscore AS (
    SELECT
        t.*,
        cs.cat_avg,
        SQRT(ABS(cs.cat_variance)) AS cat_std,
        ROUND(
            (t.amount - cs.cat_avg) / NULLIF(SQRT(ABS(cs.cat_variance)), 0)
        , 2) AS z_score
    FROM transactions t
    JOIN category_stats cs ON t.merchant_category = cs.merchant_category
)
SELECT
    transaction_id, customer_id, merchant_id,
    merchant_category, amount,
    ROUND(cat_avg, 2) AS category_avg,
    ROUND(cat_std, 2) AS category_std,
    z_score,
    is_fraud,
    timestamp,
    CASE
        WHEN ABS(z_score) >= 4 THEN 'EXTREME OUTLIER'
        WHEN ABS(z_score) >= 3 THEN 'MAJOR OUTLIER'
        WHEN ABS(z_score) >= 2 THEN 'MINOR OUTLIER'
        ELSE 'NORMAL'
    END AS outlier_level
FROM zscore
WHERE ABS(z_score) >= 3
ORDER BY ABS(z_score) DESC
LIMIT 100;
""",

# ─────────────────────────────────────────────────────────────
# 12. Weekend vs Weekday Fraud Pattern
# ─────────────────────────────────────────────────────────────
"12_weekend_fraud_pattern": """
SELECT
    is_weekend,
    is_night,
    merchant_category,
    COUNT(*)                    AS total_tx,
    SUM(is_fraud)               AS fraud_count,
    ROUND(SUM(is_fraud) * 100.0 / COUNT(*), 2) AS fraud_rate_pct,
    ROUND(AVG(amount), 2)       AS avg_amount,
    ROUND(AVG(distance_km), 2)  AS avg_distance_km
FROM transactions
GROUP BY is_weekend, is_night, merchant_category
ORDER BY fraud_rate_pct DESC;
""",

# ─────────────────────────────────────────────────────────────
# 13. Credit Score Bucket Performance
# ─────────────────────────────────────────────────────────────
"13_credit_score_buckets": """
SELECT
    CASE
        WHEN credit_score >= 800 THEN '800-850 (Exceptional)'
        WHEN credit_score >= 740 THEN '740-799 (Very Good)'
        WHEN credit_score >= 670 THEN '670-739 (Good)'
        WHEN credit_score >= 580 THEN '580-669 (Fair)'
        WHEN credit_score >= 500 THEN '500-579 (Poor)'
        ELSE '300-499 (Very Poor)'
    END AS score_bucket,
    COUNT(*)                            AS tx_count,
    COUNT(DISTINCT customer_id)         AS unique_customers,
    SUM(is_fraud)                       AS fraud_count,
    ROUND(SUM(is_fraud)*100.0/COUNT(*), 3) AS fraud_rate_pct,
    ROUND(AVG(amount), 2)               AS avg_amount,
    ROUND(AVG(credit_utilization), 4)   AS avg_credit_util,
    ROUND(AVG(CAST(is_cross_border AS FLOAT))*100, 1) AS cross_border_pct,
    ROUND(AVG(CAST(is_night AS FLOAT))*100, 1)        AS night_tx_pct,
    MIN(credit_score)                   AS min_score,
    MAX(credit_score)                   AS max_score
FROM transactions
GROUP BY score_bucket
ORDER BY min_score DESC;
""",

# ─────────────────────────────────────────────────────────────
# 14. Sequential Fraud Pattern (Fraudsters' behavior chain)
# ─────────────────────────────────────────────────────────────
"14_fraud_customer_journey": """
WITH fraud_customers AS (
    SELECT DISTINCT customer_id
    FROM transactions
    WHERE is_fraud = 1
),
journey AS (
    SELECT
        t.customer_id,
        t.transaction_id,
        t.timestamp,
        t.amount,
        t.merchant_category,
        t.is_fraud,
        ROW_NUMBER() OVER (PARTITION BY t.customer_id ORDER BY t.timestamp) AS tx_seq,
        -- Look ahead: is any of the next 3 txns fraudulent?
        MAX(t.is_fraud) OVER (
            PARTITION BY t.customer_id
            ORDER BY t.timestamp
            ROWS BETWEEN 1 FOLLOWING AND 3 FOLLOWING
        ) AS upcoming_fraud
    FROM transactions t
    JOIN fraud_customers fc ON t.customer_id = fc.customer_id
)
SELECT
    merchant_category,
    COUNT(*)                 AS precursor_tx_count,
    AVG(amount)              AS avg_precursor_amount,
    SUM(is_fraud)            AS already_fraud,
    SUM(upcoming_fraud)      AS leads_to_fraud_count,
    ROUND(SUM(upcoming_fraud) * 100.0 / COUNT(*), 2) AS precursor_rate_pct
FROM journey
WHERE upcoming_fraud IS NOT NULL
GROUP BY merchant_category
ORDER BY precursor_rate_pct DESC;
""",

# ─────────────────────────────────────────────────────────────
# 15. Geographic Fraud Concentration
# ─────────────────────────────────────────────────────────────
"15_geographic_risk": """
SELECT
    customer_country,
    merchant_category,
    COUNT(*)              AS tx_count,
    SUM(is_fraud)         AS fraud_count,
    ROUND(SUM(is_fraud) * 100.0 / COUNT(*), 2) AS fraud_rate_pct,
    ROUND(SUM(amount), 2) AS total_volume,
    ROUND(AVG(amount), 2) AS avg_amount,
    ROUND(SUM(CASE WHEN is_fraud=1 THEN amount ELSE 0 END), 2) AS fraud_volume,
    RANK() OVER (
        PARTITION BY customer_country
        ORDER BY SUM(is_fraud) * 100.0 / COUNT(*) DESC
    ) AS country_category_rank
FROM transactions
GROUP BY customer_country, merchant_category
HAVING tx_count >= 20
ORDER BY fraud_rate_pct DESC
LIMIT 50;
""",

# ─────────────────────────────────────────────────────────────
# 16. Cohort Analysis — First Transaction Month Retention
# ─────────────────────────────────────────────────────────────
"16_cohort_retention": """
WITH first_tx AS (
    SELECT
        customer_id,
        strftime('%Y-%m', MIN(timestamp)) AS cohort_month
    FROM transactions
    GROUP BY customer_id
),
monthly_activity AS (
    SELECT
        t.customer_id,
        f.cohort_month,
        strftime('%Y-%m', t.timestamp) AS activity_month
    FROM transactions t
    JOIN first_tx f ON t.customer_id = f.customer_id
),
cohort_size AS (
    SELECT cohort_month, COUNT(DISTINCT customer_id) AS cohort_customers
    FROM first_tx GROUP BY cohort_month
),
monthly_retention AS (
    SELECT
        m.cohort_month,
        m.activity_month,
        COUNT(DISTINCT m.customer_id) AS active_customers,
        -- Month number since cohort start
        CAST(
            (JULIANDAY(m.activity_month || '-01') -
             JULIANDAY(m.cohort_month   || '-01')) / 30.44
        AS INTEGER) AS months_since_cohort
    FROM monthly_activity m
    GROUP BY m.cohort_month, m.activity_month
)
SELECT
    r.cohort_month,
    r.months_since_cohort,
    r.active_customers,
    cs.cohort_customers,
    ROUND(r.active_customers * 100.0 / cs.cohort_customers, 1) AS retention_rate_pct
FROM monthly_retention r
JOIN cohort_size cs ON r.cohort_month = cs.cohort_month
WHERE r.months_since_cohort BETWEEN 0 AND 11
ORDER BY r.cohort_month, r.months_since_cohort;
""",

# ─────────────────────────────────────────────────────────────
# 17. Churn Risk Detection (30/60/90 day inactivity)
# ─────────────────────────────────────────────────────────────
"17_churn_risk": """
WITH last_activity AS (
    SELECT
        t.customer_id,
        c.first_name || ' ' || c.last_name AS customer_name,
        c.credit_score,
        c.risk_tier,
        c.annual_income,
        MAX(t.timestamp)               AS last_tx_date,
        COUNT(*)                        AS total_tx,
        SUM(t.amount)                   AS total_spent,
        AVG(t.amount)                   AS avg_amount,
        SUM(t.is_fraud)                 AS fraud_count,
        JULIANDAY('2025-01-01') - JULIANDAY(MAX(t.timestamp)) AS days_inactive
    FROM transactions t
    JOIN customers c ON t.customer_id = c.customer_id
    GROUP BY t.customer_id
)
SELECT
    customer_id, customer_name, credit_score, risk_tier,
    ROUND(last_tx_date, 0)             AS last_transaction,
    days_inactive,
    total_tx,
    ROUND(total_spent, 2)              AS total_spent,
    ROUND(avg_amount, 2)               AS avg_amount,
    fraud_count,
    CASE
        WHEN days_inactive > 180 THEN 'CHURNED'
        WHEN days_inactive > 90  THEN 'HIGH CHURN RISK'
        WHEN days_inactive > 60  THEN 'MEDIUM CHURN RISK'
        WHEN days_inactive > 30  THEN 'LOW CHURN RISK'
        ELSE 'ACTIVE'
    END AS churn_status,
    -- Revenue at risk
    ROUND(avg_amount * 20, 2) AS estimated_lost_revenue
FROM last_activity
WHERE days_inactive > 30
ORDER BY days_inactive DESC, total_spent DESC
LIMIT 50;
""",

# ─────────────────────────────────────────────────────────────
# 18. Rolling 7-Day Fraud Trend (Sliding Window)
# ─────────────────────────────────────────────────────────────
"18_rolling_7day_fraud": """
WITH daily AS (
    SELECT
        DATE(timestamp)     AS tx_date,
        COUNT(*)            AS total_tx,
        SUM(is_fraud)       AS fraud_count,
        SUM(amount)         AS total_volume,
        SUM(CASE WHEN is_fraud=1 THEN amount ELSE 0 END) AS fraud_volume
    FROM transactions
    GROUP BY DATE(timestamp)
)
SELECT
    tx_date,
    total_tx,
    fraud_count,
    ROUND(fraud_count * 100.0 / total_tx, 2) AS daily_fraud_rate_pct,
    ROUND(total_volume, 2)  AS total_volume,
    -- 7-day rolling average
    ROUND(AVG(total_tx)    OVER (ORDER BY tx_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 0) AS rolling_7d_avg_tx,
    ROUND(AVG(fraud_count) OVER (ORDER BY tx_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 2) AS rolling_7d_avg_fraud,
    ROUND(AVG(fraud_count * 100.0 / total_tx)
                           OVER (ORDER BY tx_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 3) AS rolling_7d_fraud_rate,
    -- 7-day running total
    SUM(fraud_count)       OVER (ORDER BY tx_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) AS rolling_7d_total_fraud,
    -- Day-over-day change
    fraud_count - LAG(fraud_count, 1) OVER (ORDER BY tx_date) AS fraud_dod_change
FROM daily
ORDER BY tx_date;
""",

# ─────────────────────────────────────────────────────────────
# 19. Income Segmentation & Spending Behavior
# ─────────────────────────────────────────────────────────────
"19_income_segmentation": """
WITH customer_spending AS (
    SELECT
        c.customer_id,
        c.annual_income,
        c.credit_score,
        c.gender,
        c.age,
        CASE
            WHEN c.annual_income < 30000  THEN '1_Low (<$30K)'
            WHEN c.annual_income < 60000  THEN '2_Lower-Mid ($30K-60K)'
            WHEN c.annual_income < 100000 THEN '3_Mid ($60K-100K)'
            WHEN c.annual_income < 200000 THEN '4_Upper-Mid ($100K-200K)'
            ELSE                               '5_High (>$200K)'
        END AS income_segment,
        COUNT(t.transaction_id) AS tx_count,
        SUM(t.amount)           AS total_spent,
        AVG(t.amount)           AS avg_tx_amount,
        SUM(t.is_fraud)         AS fraud_count,
        SUM(t.is_cross_border)  AS intl_tx_count,
        COUNT(DISTINCT t.merchant_category) AS category_variety
    FROM customers c
    JOIN transactions t ON c.customer_id = t.customer_id
    GROUP BY c.customer_id
)
SELECT
    income_segment,
    COUNT(*)                             AS customer_count,
    ROUND(AVG(annual_income), 0)         AS avg_income,
    ROUND(AVG(credit_score), 0)          AS avg_credit_score,
    ROUND(AVG(tx_count), 1)              AS avg_tx_per_customer,
    ROUND(AVG(total_spent), 2)           AS avg_lifetime_spend,
    ROUND(AVG(avg_tx_amount), 2)         AS avg_tx_amount,
    ROUND(AVG(total_spent / annual_income * 100), 1) AS avg_spend_to_income_pct,
    SUM(fraud_count)                     AS total_fraud_incidents,
    ROUND(SUM(fraud_count) * 100.0 / SUM(tx_count), 2) AS fraud_rate_pct,
    ROUND(AVG(intl_tx_count), 1)         AS avg_intl_tx,
    ROUND(AVG(category_variety), 1)      AS avg_categories_used
FROM customer_spending
GROUP BY income_segment
ORDER BY income_segment;
""",

# ─────────────────────────────────────────────────────────────
# 20. Market Basket Style — Co-occurring Categories
# ─────────────────────────────────────────────────────────────
"20_category_cooccurrence": """
WITH customer_cats AS (
    SELECT DISTINCT customer_id, merchant_category
    FROM transactions
    WHERE is_fraud = 0
),
pairs AS (
    SELECT
        a.customer_id,
        a.merchant_category AS cat_a,
        b.merchant_category AS cat_b
    FROM customer_cats a
    JOIN customer_cats b
      ON a.customer_id = b.customer_id
     AND a.merchant_category < b.merchant_category
)
SELECT
    cat_a,
    cat_b,
    COUNT(DISTINCT customer_id)  AS shared_customers,
    -- Support: % of all customers who use BOTH categories
    ROUND(COUNT(DISTINCT customer_id) * 100.0 /
          (SELECT COUNT(DISTINCT customer_id) FROM transactions), 2) AS support_pct
FROM pairs
GROUP BY cat_a, cat_b
HAVING shared_customers >= 50
ORDER BY shared_customers DESC
LIMIT 30;
""",

# ─────────────────────────────────────────────────────────────
# 21. Top Spender Leaderboard with Percentile Rank
# ─────────────────────────────────────────────────────────────
"21_top_spender_leaderboard": """
WITH customer_totals AS (
    SELECT
        t.customer_id,
        c.first_name || ' ' || c.last_name AS customer_name,
        c.risk_tier,
        c.credit_score,
        c.country,
        COUNT(*)           AS total_tx,
        SUM(t.amount)      AS total_spend,
        AVG(t.amount)      AS avg_tx,
        MAX(t.amount)      AS max_single_tx,
        SUM(t.is_fraud)    AS fraud_count,
        COUNT(DISTINCT t.merchant_category) AS categories_used
    FROM transactions t
    JOIN customers c ON t.customer_id = c.customer_id
    GROUP BY t.customer_id
)
SELECT
    ROW_NUMBER() OVER (ORDER BY total_spend DESC) AS rank,
    customer_id,
    customer_name,
    country,
    risk_tier,
    credit_score,
    total_tx,
    ROUND(total_spend, 2) AS total_spend,
    ROUND(avg_tx, 2)      AS avg_tx,
    ROUND(max_single_tx, 2) AS max_single_tx,
    fraud_count,
    categories_used,
    -- Percentile rank among all customers
    ROUND(PERCENT_RANK() OVER (ORDER BY total_spend) * 100, 1) AS spend_percentile,
    -- Top N label
    CASE
        WHEN ROW_NUMBER() OVER (ORDER BY total_spend DESC) <= 10   THEN '🥇 Top 10'
        WHEN ROW_NUMBER() OVER (ORDER BY total_spend DESC) <= 50   THEN '🥈 Top 50'
        WHEN ROW_NUMBER() OVER (ORDER BY total_spend DESC) <= 100  THEN '🥉 Top 100'
        ELSE 'Regular'
    END AS tier_label
FROM customer_totals
ORDER BY total_spend DESC
LIMIT 100;
""",

# ─────────────────────────────────────────────────────────────
# 22. Dormant Account Detection (High-value gone quiet)
# ─────────────────────────────────────────────────────────────
"22_dormant_high_value": """
WITH first_last AS (
    SELECT customer_id,
           MIN(timestamp) AS first_tx_date,
           MAX(timestamp) AS last_tx_date
    FROM transactions
    GROUP BY customer_id
),
customer_stats AS (
    SELECT
        t.customer_id,
        c.first_name || ' ' || c.last_name AS customer_name,
        c.credit_limit,
        c.annual_income,
        c.risk_tier,
        COUNT(*)               AS total_tx,
        SUM(t.amount)          AS total_spend,
        AVG(t.amount)          AS avg_amount,
        fl.last_tx_date,
        fl.first_tx_date,
        JULIANDAY('2025-01-01') - JULIANDAY(fl.last_tx_date) AS days_since_last_tx,
        -- Peak activity window (first 6 months)
        SUM(CASE WHEN t.timestamp <= DATE(fl.first_tx_date, '+180 days')
                 THEN t.amount ELSE 0 END) AS early_spend,
        -- Recent activity (last 6 months)
        SUM(CASE WHEN t.timestamp >= DATE('2024-07-01')
                 THEN t.amount ELSE 0 END) AS recent_spend
    FROM transactions t
    JOIN customers c ON t.customer_id = c.customer_id
    JOIN first_last fl ON t.customer_id = fl.customer_id
    GROUP BY t.customer_id
)
SELECT
    customer_id, customer_name, risk_tier,
    credit_limit,
    ROUND(annual_income, 0)         AS annual_income,
    total_tx,
    ROUND(total_spend, 2)           AS total_spend,
    ROUND(avg_amount, 2)            AS avg_amount,
    last_tx_date,
    days_since_last_tx,
    ROUND(early_spend, 2)           AS early_period_spend,
    ROUND(recent_spend, 2)          AS recent_period_spend,
    -- Activity drop indicator
    ROUND((early_spend - recent_spend) * 100.0 / NULLIF(early_spend, 0), 1) AS spend_drop_pct,
    -- Dormancy label
    CASE
        WHEN days_since_last_tx > 180 AND total_spend > 5000 THEN '🔴 High-Value Dormant'
        WHEN days_since_last_tx > 90  AND total_spend > 2000 THEN '🟡 Mid-Value Inactive'
        WHEN days_since_last_tx > 60  THEN '🔵 Cooling Off'
        ELSE '🟢 Active'
    END AS dormancy_status,
    -- Estimated monthly revenue loss
    ROUND(avg_amount * (total_tx / NULLIF(
        CAST(JULIANDAY(last_tx_date) - JULIANDAY(first_tx_date) AS REAL) / 30.0, 0
    )), 2) AS est_monthly_value_lost
FROM customer_stats
WHERE days_since_last_tx > 60 AND total_spend > 1000
ORDER BY total_spend DESC, days_since_last_tx DESC
LIMIT 50;
""",

# ─────────────────────────────────────────────────────────────
# 23. Credit Limit Utilization Deep Dive
# ─────────────────────────────────────────────────────────────
"23_credit_utilization_analysis": """
WITH util_bands AS (
    SELECT
        transaction_id,
        customer_id,
        amount,
        credit_limit,
        credit_utilization,
        is_fraud,
        risk_tier,
        merchant_category,
        CASE
            WHEN credit_utilization <= 0.10 THEN '0-10% (Very Low)'
            WHEN credit_utilization <= 0.30 THEN '10-30% (Low)'
            WHEN credit_utilization <= 0.50 THEN '30-50% (Moderate)'
            WHEN credit_utilization <= 0.70 THEN '50-70% (High)'
            WHEN credit_utilization <= 0.90 THEN '70-90% (Very High)'
            ELSE '90-100%+ (Maxed Out)'
        END AS utilization_band
    FROM transactions
),
band_stats AS (
    SELECT
        utilization_band,
        COUNT(*)                    AS tx_count,
        COUNT(DISTINCT customer_id) AS unique_customers,
        ROUND(AVG(amount), 2)       AS avg_amount,
        ROUND(AVG(credit_limit), 0) AS avg_credit_limit,
        SUM(is_fraud)               AS fraud_count,
        ROUND(AVG(credit_utilization) * 100, 1) AS avg_util_pct,
        ROUND(SUM(is_fraud) * 100.0 / COUNT(*), 3) AS fraud_rate_pct,
        -- Fraud rate by risk tier
        ROUND(SUM(CASE WHEN risk_tier='Deep-Subprime' AND is_fraud=1 THEN 1.0 ELSE 0 END)
              / NULLIF(SUM(CASE WHEN risk_tier='Deep-Subprime' THEN 1 ELSE 0 END), 0) * 100, 2)
            AS deep_subprime_fraud_rate
    FROM util_bands
    GROUP BY utilization_band
)
SELECT
    utilization_band,
    tx_count,
    unique_customers,
    avg_amount,
    avg_credit_limit,
    avg_util_pct,
    fraud_count,
    fraud_rate_pct,
    deep_subprime_fraud_rate,
    -- Risk score for this band
    ROUND(fraud_rate_pct * 2.5 + avg_util_pct * 0.3, 1) AS band_risk_score
FROM band_stats
ORDER BY avg_util_pct;
""",

}


if __name__ == '__main__':
    import sqlite3
    import json
    from pathlib import Path

    BASE_DIR = Path(__file__).parent.parent.parent
    DB_PATH  = BASE_DIR / 'data' / 'finrisk.db'

    if not DB_PATH.exists():
        print(f"❌ Database not found: {DB_PATH}")
        print("   Run: python src/etl/generate_data.py first")
        exit(1)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    print("\n📊 Running all SQL analyses...")
    print("=" * 60)

    for name, query in QUERIES.items():
        try:
            import pandas as pd
            df = pd.read_sql_query(query, conn)
            print(f"\n✅ {name}: {len(df)} rows")
            print(df.head(3).to_string())
        except Exception as e:
            print(f"\n❌ {name}: {e}")

    conn.close()
