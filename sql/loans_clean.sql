-- One clean row per loan, as it looked when the loan was made. All notebooks read this view.
--
-- The source file writes "not available" as a code: 9999 for credit score, 999 for DTI, LTV and
-- insurance, and '9' for categories. They become NULL here. Otherwise a missing credit score
-- would count as 9999 and push the average up.
--
-- purpose: P = purchase, C = cash-out refinance, N = refinance without cash out
-- mi_pct:  share of the loan covered by mortgage insurance (0 = no insurance)
-- is_harp: refinanced through HARP, a relief program that did not require income documents
CREATE OR REPLACE VIEW loans AS
SELECT loan_seq_num                                    AS loan_id,
       vintage,
       first_payment_date,
       property_state                                  AS state,
       NULLIF(TRY_CAST(credit_score AS INTEGER), 9999) AS fico,
       NULLIF(TRY_CAST(orig_dti AS INTEGER), 999)      AS dti,
       NULLIF(TRY_CAST(orig_ltv AS INTEGER), 999)      AS ltv,
       TRY_CAST(orig_rate AS DOUBLE)                   AS rate,
       TRY_CAST(orig_upb AS DOUBLE)                    AS upb,
       NULLIF(TRIM(loan_purpose), '9')                 AS purpose,
       NULLIF(TRIM(occupancy), '9')                    AS occupancy,
       NULLIF(TRIM(first_time_homebuyer), '9')         AS first_time_buyer,
       NULLIF(TRY_CAST(mi_pct AS INTEGER), 999)        AS mi_pct,
       COALESCE(harp_indicator, '') = 'Y'              AS is_harp
FROM 'data/processed/orig_2005_2020.parquet';
