-- =====================================================
-- STERIMED MEDICAL DEVICE QUALITY MONITORING SYSTEM
-- Analytical SQL Queries (SQLite)
-- =====================================================


-- 1. OVERALL QUALITY KPIs
-- Total inspected, accepted, rejected and rejection rate.

-- name: overall_kpis

SELECT
    COUNT(*) AS total_inspected,

    SUM(CASE
        WHEN status = 'Pass' THEN 1
        ELSE 0
    END) AS total_accepted,

    SUM(CASE
        WHEN status = 'Fail' THEN 1
        ELSE 0
    END) AS total_rejected,

    ROUND(
        100.0 * SUM(CASE
            WHEN status = 'Fail' THEN 1
            ELSE 0
        END) / COUNT(*), 2
    ) AS rejection_rate_pct

FROM inspections;


-- 2. QUALITY ANALYSIS BY PRODUCTION LINE

-- name: defect_rate_by_line

SELECT
    production_line,

    COUNT(*) AS inspected,

    SUM(CASE
        WHEN status = 'Fail' THEN 1
        ELSE 0
    END) AS defects,

    ROUND(
        100.0 * SUM(CASE
            WHEN status = 'Fail' THEN 1
            ELSE 0
        END) / COUNT(*), 2
    ) AS defect_rate_pct

FROM inspections

GROUP BY production_line

ORDER BY defect_rate_pct DESC;


-- 3. QUALITY ANALYSIS BY MEDICAL PRODUCT

-- name: defect_rate_by_product

SELECT
    product_model,

    COUNT(*) AS total_inspected,

    SUM(CASE
        WHEN status = 'Pass' THEN 1
        ELSE 0
    END) AS accepted,

    SUM(CASE
        WHEN status = 'Fail' THEN 1
        ELSE 0
    END) AS rejected,

    ROUND(
        100.0 * SUM(CASE
            WHEN status = 'Fail' THEN 1
            ELSE 0
        END) / COUNT(*), 2
    ) AS rejection_rate_pct

FROM inspections

GROUP BY product_model

ORDER BY rejection_rate_pct DESC;


-- 4. MONTHLY QUALITY TREND

-- name: monthly_trend

SELECT
    strftime('%Y-%m', date) AS month,

    COUNT(*) AS total_inspected,

    SUM(CASE
        WHEN status = 'Fail' THEN 1
        ELSE 0
    END) AS rejected,

    ROUND(
        100.0 * SUM(CASE
            WHEN status = 'Fail' THEN 1
            ELSE 0
        END) / COUNT(*), 2
    ) AS rejection_rate_pct

FROM inspections

GROUP BY month

ORDER BY month;


-- 5. PARETO ANALYSIS OF DEFECT TYPES

-- name: pareto_defect_types

SELECT
    defect_type,

    COUNT(*) AS defect_count,

    ROUND(
        100.0 * COUNT(*) /
        SUM(COUNT(*)) OVER (), 2
    ) AS percentage,

    ROUND(
        100.0 * SUM(COUNT(*)) OVER (
            ORDER BY COUNT(*) DESC
        ) / SUM(COUNT(*)) OVER (), 2
    ) AS cumulative_percentage

FROM inspections

WHERE status = 'Fail'

GROUP BY defect_type

ORDER BY defect_count DESC;


-- 6. DEFECT SEVERITY ANALYSIS

-- name: severity_breakdown

SELECT
    severity,

    COUNT(*) AS defect_count

FROM inspections

WHERE status = 'Fail'

GROUP BY severity

ORDER BY
    CASE severity
        WHEN 'Critical' THEN 1
        WHEN 'Major' THEN 2
        WHEN 'Minor' THEN 3
        ELSE 4
    END;


-- 7. BATCH-WISE QUALITY SUMMARY

-- name: batch_quality_summary

SELECT
    batch_id,

    product_model,

    production_line,

    MIN(date) AS manufacturing_date,

    COUNT(*) AS total_inspected,

    SUM(CASE
        WHEN status = 'Pass' THEN 1
        ELSE 0
    END) AS accepted_quantity,

    SUM(CASE
        WHEN status = 'Fail' THEN 1
        ELSE 0
    END) AS rejected_quantity,

    ROUND(
        100.0 * SUM(CASE
            WHEN status = 'Fail' THEN 1
            ELSE 0
        END) / COUNT(*), 2
    ) AS rejection_rate_pct

FROM inspections

GROUP BY
    batch_id,
    product_model,
    production_line

ORDER BY manufacturing_date DESC;


-- 8. INDIVIDUAL BATCH INSPECTION DETAILS

-- name: batch_inspection_details

SELECT
    inspection_id,

    batch_id,

    date,

    product_model,

    production_line,

    status,

    defect_type,

    severity

FROM inspections

WHERE batch_id = :batch_id

ORDER BY date;


-- 9. DEFECT ANALYSIS BY MEDICAL PRODUCT

-- name: product_defect_analysis

SELECT
    product_model,

    defect_type,

    COUNT(*) AS defect_count

FROM inspections

WHERE status = 'Fail'

GROUP BY
    product_model,
    defect_type

ORDER BY defect_count DESC;


-- 10. PRODUCTION LINE PERFORMANCE

-- name: production_line_summary

SELECT
    production_line,

    COUNT(DISTINCT batch_id) AS total_batches,

    COUNT(*) AS total_inspected,

    SUM(CASE
        WHEN status = 'Pass' THEN 1
        ELSE 0
    END) AS accepted,

    SUM(CASE
        WHEN status = 'Fail' THEN 1
        ELSE 0
    END) AS rejected,

    ROUND(
        100.0 * SUM(CASE
            WHEN status = 'Fail' THEN 1
            ELSE 0
        END) / COUNT(*), 2
    ) AS rejection_rate_pct

FROM inspections

GROUP BY production_line

ORDER BY rejection_rate_pct DESC;


-- 11. BATCH-WISE DEFECT BREAKDOWN

-- name: batch_defect_analysis

SELECT
    batch_id,

    product_model,

    defect_type,

    severity,

    COUNT(*) AS defect_count

FROM inspections

WHERE status = 'Fail'

GROUP BY
    batch_id,
    product_model,
    defect_type,
    severity

ORDER BY defect_count DESC;