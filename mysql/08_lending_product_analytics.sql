-- MSME CreditLens — lending-product analytics (synthetic module)
-- Load data/processed/synthetic_loan_applications.csv into loan_applications
-- before running. This table is intentionally separate from public scheme data.
USE msme_creditlens;

CREATE TABLE IF NOT EXISTS loan_applications (
    application_id VARCHAR(20) PRIMARY KEY, customer_id VARCHAR(20) NOT NULL,
    application_date DATE NOT NULL, state VARCHAR(60), city VARCHAR(60), industry VARCHAR(60),
    business_category VARCHAR(20), business_vintage_years INT, acquisition_channel VARCHAR(40),
    annual_turnover_lakh DECIMAL(14,2), requested_loan_amount DECIMAL(16,2), kyc_status VARCHAR(20),
    document_verification_status VARCHAR(20), credit_assessment_status VARCHAR(20), application_status VARCHAR(30),
    rejection_reason VARCHAR(60), approval_date DATE, approved_loan_amount DECIMAL(16,2),
    disbursement_date DATE, disbursed_loan_amount DECIMAL(16,2), loan_tenure_months INT,
    interest_rate_pct DECIMAL(5,2), outstanding_principal DECIMAL(16,2), repayment_amount_due DECIMAL(16,2),
    repayment_amount_received DECIMAL(16,2), days_past_due INT, customer_segment VARCHAR(30), repeat_borrower VARCHAR(3)
);

-- Q11 Business question: What is the overall application funnel?
SELECT COUNT(*) applications, SUM(kyc_status='Completed') kyc_completed,
       SUM(application_status IN ('Disbursed','Approved not disbursed')) approved,
       SUM(application_status='Disbursed') disbursed FROM loan_applications;
-- Q12 Which acquisition channels convert to disbursement best?
SELECT acquisition_channel, COUNT(*) applications, SUM(application_status='Disbursed') disbursed,
       ROUND(100*SUM(application_status='Disbursed')/COUNT(*),2) conversion_pct
FROM loan_applications GROUP BY acquisition_channel ORDER BY conversion_pct DESC;
-- Q13 Where do customers leave the journey?
SELECT application_status, COUNT(*) applications FROM loan_applications GROUP BY application_status ORDER BY applications DESC;
-- Q14 Which rejection reasons are most frequent?
SELECT rejection_reason, COUNT(*) applications FROM loan_applications WHERE application_status='Rejected' GROUP BY rejection_reason ORDER BY applications DESC;
-- Q15 Does conversion vary by industry?
SELECT industry, COUNT(*) applications, ROUND(100*AVG(application_status='Disbursed'),2) conversion_pct
FROM loan_applications GROUP BY industry ORDER BY conversion_pct DESC;
-- Q16 How does conversion vary geographically?
SELECT state, COUNT(*) applications, SUM(disbursed_loan_amount) disbursed_amount,
       ROUND(100*AVG(application_status='Disbursed'),2) conversion_pct FROM loan_applications GROUP BY state;
-- Q17 What is the monthly application/disbursement trend?
SELECT DATE_FORMAT(application_date,'%Y-%m-01') month_start, COUNT(*) applications,
       SUM(application_status='Disbursed') disbursed FROM loan_applications GROUP BY month_start ORDER BY month_start;
-- Q18 What is approval-to-disbursement leakage?
SELECT COUNT(*) approved_not_disbursed FROM loan_applications WHERE application_status='Approved not disbursed';
-- Q19 What is the portfolio by industry?
SELECT industry, SUM(disbursed_loan_amount) disbursed_amount, SUM(outstanding_principal) outstanding_principal
FROM loan_applications GROUP BY industry ORDER BY outstanding_principal DESC;
-- Q20 What is collection efficiency by segment?
SELECT customer_segment, ROUND(100*SUM(repayment_amount_received)/NULLIF(SUM(repayment_amount_due),0),2) collection_efficiency_pct
FROM loan_applications GROUP BY customer_segment;
-- Q21 How is the portfolio distributed across DPD buckets?
SELECT CASE WHEN days_past_due=0 THEN 'Current' WHEN days_past_due<30 THEN '1-29' WHEN days_past_due<90 THEN '30-89' ELSE '90+' END dpd_bucket,
       COUNT(*) loans, SUM(outstanding_principal) outstanding_principal FROM loan_applications WHERE application_status='Disbursed' GROUP BY dpd_bucket;
-- Q22 Which industries have the highest 30+ DPD rate?
SELECT industry, ROUND(100*AVG(days_past_due>=30),2) dpd_30_plus_pct FROM loan_applications WHERE application_status='Disbursed' GROUP BY industry ORDER BY dpd_30_plus_pct DESC;
-- Q23 Rank channels by disbursed value.
SELECT acquisition_channel, SUM(disbursed_loan_amount) disbursed_amount,
       DENSE_RANK() OVER (ORDER BY SUM(disbursed_loan_amount) DESC) value_rank FROM loan_applications GROUP BY acquisition_channel;
-- Q24 Which states are above average ticket size? (subquery)
SELECT state, AVG(disbursed_loan_amount) average_ticket FROM loan_applications WHERE application_status='Disbursed'
GROUP BY state HAVING AVG(disbursed_loan_amount) > (SELECT AVG(disbursed_loan_amount) FROM loan_applications WHERE application_status='Disbursed');
-- Q25 How quickly are approved applications disbursed?
SELECT AVG(DATEDIFF(disbursement_date, approval_date)) avg_approval_to_disbursement_days FROM loan_applications WHERE application_status='Disbursed';
-- Q26 How quickly are applications approved?
SELECT AVG(DATEDIFF(approval_date, application_date)) avg_application_to_approval_days FROM loan_applications WHERE approval_date IS NOT NULL;
-- Q27 Who are repeat borrowers?
SELECT repeat_borrower, COUNT(*) applications, ROUND(100*AVG(application_status='Disbursed'),2) conversion_pct FROM loan_applications GROUP BY repeat_borrower;
-- Q28 Is document verification related to conversion? (descriptive, not causal)
SELECT document_verification_status, COUNT(*) applications, SUM(application_status='Disbursed') disbursed FROM loan_applications GROUP BY document_verification_status;
-- Q29 Month-on-month applications with LAG.
WITH monthly AS (SELECT DATE_FORMAT(application_date,'%Y-%m-01') month_start, COUNT(*) applications FROM loan_applications GROUP BY month_start)
SELECT month_start, applications, LAG(applications) OVER (ORDER BY month_start) previous_month, applications-LAG(applications) OVER (ORDER BY month_start) mom_change FROM monthly;
-- Q30 Top customer segments by outstanding portfolio.
SELECT customer_segment, SUM(outstanding_principal) outstanding_principal FROM loan_applications GROUP BY customer_segment ORDER BY outstanding_principal DESC;
-- Q31 What fraction of disbursed loans are 90+ DPD?
SELECT ROUND(100*AVG(days_past_due>=90),2) dpd_90_plus_pct FROM loan_applications WHERE application_status='Disbursed';
-- Q32 Which city/industry combinations require review for collection performance?
SELECT city, industry, ROUND(100*SUM(repayment_amount_received)/NULLIF(SUM(repayment_amount_due),0),2) collection_efficiency_pct
FROM loan_applications WHERE application_status='Disbursed' GROUP BY city, industry HAVING SUM(repayment_amount_due)>0 ORDER BY collection_efficiency_pct;
-- Q33 Does business vintage vary by outcome?
SELECT application_status, ROUND(AVG(business_vintage_years),1) average_vintage_years FROM loan_applications GROUP BY application_status;
-- Q34 Identify records that violate the lifecycle; expected result is zero rows.
SELECT application_id FROM loan_applications WHERE (application_status='Rejected' AND disbursed_loan_amount<>0) OR (disbursement_date < approval_date) OR approved_loan_amount>requested_loan_amount;
-- Q35 List approved applications not yet disbursed for operational follow-up.
SELECT application_id, acquisition_channel, state, approval_date, approved_loan_amount FROM loan_applications WHERE application_status='Approved not disbursed' ORDER BY approval_date;
