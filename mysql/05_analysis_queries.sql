-- =============================================================
-- MSME CreditLens — 05 Analysis Queries
-- These are the queries demonstrated in the business report.
-- =============================================================
USE msme_creditlens;

-- Q1. Top 10 states by cumulative CGTMSE guarantee amount
SELECT state_name, guarantees_count, amount_approved_cr,
       avg_amount_per_case_cr, pct_share_amount
FROM   v_cgtmse_state_current
ORDER  BY amount_approved_cr DESC
LIMIT  10;

-- Q2. Bottom 5 states/UTs by cumulative guarantee amount (small economies)
SELECT state_name, amount_approved_cr, guarantees_count
FROM   v_cgtmse_state_current
ORDER  BY amount_approved_cr ASC
LIMIT  5;

-- Q3. Region-wise share of CGTMSE amount
SELECT region,
       SUM(guarantees_count)        AS cases,
       SUM(amount_approved_cr)      AS amount_cr,
       ROUND(100.0 * SUM(amount_approved_cr)
             / SUM(SUM(amount_approved_cr)) OVER (), 2) AS pct_share
FROM   v_cgtmse_state_current
GROUP  BY region
ORDER  BY amount_cr DESC;

-- Q4. States ranked by average amount per case (ticket size proxy)
SELECT state_name, guarantees_count, amount_approved_cr, avg_amount_per_case_cr,
       RANK() OVER (ORDER BY avg_amount_per_case_cr DESC) AS avg_ticket_rank
FROM   v_cgtmse_state_current
WHERE  guarantees_count >= 10000;    -- exclude very small UTs so ranking is meaningful

-- Q5. India-level growth timeline (period deltas on cumulative series)
SELECT data_as_of, cumulative_amount_cr, period_delta_amount_cr
FROM   v_cgtmse_india_timeline;

-- Q6. ECLGS scheme-version comparison
SELECT scheme_code, data_as_of,
       total_guarantees_issued, total_amount_cr,
       msme_guarantees_issued, msme_amount_cr,
       msme_share_count_pct,   msme_share_amount_pct
FROM   v_eclgs_summary
ORDER  BY data_as_of, scheme_code;

-- Q7. ECLGS: Which version delivered the largest guarantee amount?
SELECT scheme_code, data_as_of, total_amount_cr
FROM   v_eclgs_summary
ORDER  BY total_amount_cr DESC
LIMIT  1;

-- Q8. State-wise growth: current snapshot vs 30-Nov-2023 snapshot
-- (only rows present in both periods)
SELECT  curr.state_code,
        s.state_name,
        hist.amount_approved_cr   AS amount_2023_11_30_cr,
        curr.amount_approved_cr   AS amount_current_cr,
        ROUND(curr.amount_approved_cr - hist.amount_approved_cr, 2) AS delta_cr,
        ROUND(100.0 * (curr.amount_approved_cr - hist.amount_approved_cr)
              / NULLIF(hist.amount_approved_cr,0), 2) AS pct_growth
FROM    fact_cgtmse_state_cumulative curr
JOIN    fact_cgtmse_state_cumulative hist
          ON hist.state_code = curr.state_code
         AND hist.data_as_of = '2023-11-30'
JOIN    dim_state s ON s.state_code = curr.state_code
WHERE   curr.data_as_of = (SELECT MAX(data_as_of)
                             FROM fact_cgtmse_state_cumulative
                            WHERE data_as_of <> '2023-11-30')
ORDER   BY pct_growth DESC;

-- Q9. Concentration: what share of total amount sits in top-5 states?
SELECT
   ROUND(100.0 *
        (SELECT SUM(amount_approved_cr)
         FROM (SELECT amount_approved_cr
               FROM v_cgtmse_state_current
               ORDER BY amount_approved_cr DESC LIMIT 5) t)
         /
        (SELECT SUM(amount_approved_cr) FROM v_cgtmse_state_current), 2)
   AS top5_amount_share_pct;

-- Q10. Which states/UTs are missing data?
SELECT s.state_name
FROM   dim_state s
LEFT JOIN v_cgtmse_state_current v ON v.state_code = s.state_code
WHERE  v.state_code IS NULL OR v.amount_approved_cr IS NULL;
