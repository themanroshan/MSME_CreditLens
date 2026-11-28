-- =============================================================
-- MSME CreditLens — 04 Create Views
-- =============================================================
USE msme_creditlens;

-- Current CGTMSE state snapshot joined with state dimension
CREATE OR REPLACE VIEW v_cgtmse_state_current AS
SELECT
    s.state_code,
    s.state_name,
    s.state_type,
    s.region,
    f.data_as_of,
    f.guarantees_count,
    f.amount_approved_cr,
    CASE WHEN f.guarantees_count > 0
         THEN ROUND(f.amount_approved_cr * 1.0 / f.guarantees_count, 4)
         ELSE NULL END                                   AS avg_amount_per_case_cr,
    ROUND(100.0 * f.amount_approved_cr /
          SUM(f.amount_approved_cr) OVER (PARTITION BY f.data_as_of), 2) AS pct_share_amount,
    ROUND(100.0 * f.guarantees_count /
          SUM(f.guarantees_count)    OVER (PARTITION BY f.data_as_of), 2) AS pct_share_count
FROM fact_cgtmse_state_cumulative f
JOIN dim_state s ON s.state_code = f.state_code
WHERE f.data_as_of = (SELECT MAX(data_as_of) FROM fact_cgtmse_state_cumulative);

-- ECLGS scheme view with MSME share
CREATE OR REPLACE VIEW v_eclgs_summary AS
SELECT
    sc.scheme_code,
    sc.scheme_name,
    sc.operator,
    f.data_as_of,
    f.total_guarantees_issued,
    f.total_amount_cr,
    f.msme_guarantees_issued,
    f.msme_amount_cr,
    CASE WHEN f.total_guarantees_issued > 0 AND f.msme_guarantees_issued IS NOT NULL
         THEN ROUND(100.0 * f.msme_guarantees_issued / f.total_guarantees_issued, 2) END
                                                         AS msme_share_count_pct,
    CASE WHEN f.total_amount_cr > 0 AND f.msme_amount_cr IS NOT NULL
         THEN ROUND(100.0 * f.msme_amount_cr / f.total_amount_cr, 2) END
                                                         AS msme_share_amount_pct
FROM fact_eclgs_scheme_snapshot f
JOIN dim_scheme sc ON sc.scheme_id = f.scheme_id;

-- CGTMSE India timeline ordered
CREATE OR REPLACE VIEW v_cgtmse_india_timeline AS
SELECT data_as_of, fy_code,
       cumulative_guarantees, cumulative_amount_cr,
       period_amount_cr,
       LAG(cumulative_amount_cr)   OVER (ORDER BY data_as_of) AS prev_cum_amount_cr,
       cumulative_amount_cr
         - LAG(cumulative_amount_cr) OVER (ORDER BY data_as_of) AS period_delta_amount_cr
FROM fact_cgtmse_india_timeline
ORDER BY data_as_of;

SELECT 'Views created' AS status;
