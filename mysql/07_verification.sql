-- =============================================================
-- MSME CreditLens — 07 Verification
-- Smoke test: row counts, totals, sanity checks.
-- =============================================================
USE msme_creditlens;

SELECT 'dim_state'                     AS table_name, COUNT(*) AS row_count FROM dim_state
UNION ALL SELECT 'dim_financial_year', COUNT(*) FROM dim_financial_year
UNION ALL SELECT 'dim_scheme',         COUNT(*) FROM dim_scheme
UNION ALL SELECT 'fact_cgtmse_state_cumulative', COUNT(*) FROM fact_cgtmse_state_cumulative
UNION ALL SELECT 'fact_cgtmse_india_timeline',    COUNT(*) FROM fact_cgtmse_india_timeline
UNION ALL SELECT 'fact_eclgs_scheme_snapshot',    COUNT(*) FROM fact_eclgs_scheme_snapshot
UNION ALL SELECT 'source_metadata',    COUNT(*) FROM source_metadata;

-- Reconcile against PIB-reported India totals.
-- Latest dashboard-snapshot sum will be LOWER than PIB cumulative if pending_transcription rows remain empty.
SELECT 'Current snapshot amount (₹Cr)'     AS metric,
       SUM(amount_approved_cr)             AS value_cr
FROM   fact_cgtmse_state_cumulative
WHERE  data_as_of = (SELECT MAX(data_as_of) FROM fact_cgtmse_state_cumulative)
UNION ALL
SELECT 'PIB 2023-11-30 India total (₹Cr)', 533587;

SELECT 'Verification complete' AS status;
