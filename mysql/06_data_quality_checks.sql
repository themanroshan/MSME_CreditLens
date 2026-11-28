-- =============================================================
-- MSME CreditLens — 06 Data Quality Checks
-- Each query returns rows only when a problem exists.
-- An all-clear dashboard shows zero rows from every query.
-- =============================================================
USE msme_creditlens;

-- DQ1. Duplicate (state, as_of)
SELECT state_code, data_as_of, COUNT(*) AS n
FROM   fact_cgtmse_state_cumulative
GROUP  BY state_code, data_as_of
HAVING COUNT(*) > 1;

-- DQ2. Negative or absurd amounts
SELECT * FROM fact_cgtmse_state_cumulative
WHERE  amount_approved_cr < 0 OR guarantees_count < 0;

-- DQ3. Amount present but count missing (or vice-versa)
SELECT * FROM fact_cgtmse_state_cumulative
WHERE  (amount_approved_cr IS NULL) <> (guarantees_count IS NULL);

-- DQ4. Orphan state_code (not in dim_state)
SELECT f.* FROM fact_cgtmse_state_cumulative f
LEFT JOIN dim_state s ON s.state_code = f.state_code
WHERE  s.state_code IS NULL;

-- DQ5. ECLGS MSME count > total count (impossible)
SELECT * FROM fact_eclgs_scheme_snapshot
WHERE  msme_guarantees_issued > total_guarantees_issued
    OR msme_amount_cr        > total_amount_cr;

-- DQ6. Source metadata linked to every fact row
SELECT 'fact_cgtmse_state_cumulative' AS t, COUNT(*) AS rows_without_source
FROM   fact_cgtmse_state_cumulative WHERE source_id IS NULL
UNION ALL
SELECT 'fact_eclgs_scheme_snapshot',  COUNT(*)
FROM   fact_eclgs_scheme_snapshot WHERE source_id IS NULL
UNION ALL
SELECT 'fact_cgtmse_india_timeline',  COUNT(*)
FROM   fact_cgtmse_india_timeline WHERE source_id IS NULL;

-- DQ7. Cumulative timeline should be monotonically non-decreasing
SELECT a.data_as_of AS later_date, b.data_as_of AS earlier_date,
       a.cumulative_amount_cr AS later_amt, b.cumulative_amount_cr AS earlier_amt
FROM   fact_cgtmse_india_timeline a
JOIN   fact_cgtmse_india_timeline b
         ON b.data_as_of < a.data_as_of
WHERE  a.cumulative_amount_cr IS NOT NULL
   AND b.cumulative_amount_cr IS NOT NULL
   AND a.cumulative_amount_cr < b.cumulative_amount_cr;
