# Author: Seowon Selene Ham
# Builds the three tables that every notebook uses:
#   loan_outcomes      one row per loan: did it default, when, and how much was lost (private)
#   vintage_curve      cumulative default rate by origination year and loan age (public)
#   portfolio_monthly  delinquency and forbearance rates by calendar month (public)
# Run from the project root: python sql/build_tables.py
import time
import duckdb

# The raw performance files have no header row, so the column names are listed here in file order.
PERF_COLS = [
    "loan_id", "period", "current_upb", "dlq_status", "loan_age", "remaining_months",
    "defect_settlement_date", "mod_flag", "zb_code", "zb_date", "current_rate", "non_int_upb",
    "ddlpi", "mi_recoveries", "net_sales", "non_mi_recoveries", "total_expenses", "legal_costs",
    "maint_costs", "taxes_insurance", "misc_expenses", "actual_loss", "cum_mod_cost",
    "step_flag", "deferral_flag", "eltv", "zb_removal_upb", "dlq_accrued_interest",
    "disaster_flag", "assist_plan", "period_mod_cost", "int_upb", "mi_cancel_flag",
    "servicer_name", "cramdown_costs",
]
# Last month in the data. Nothing after this month has been observed.
LAST_PERIOD = "2026-03-01"
# Loans with a first payment after this month do not have a full 12 months of history yet.
OBS_12M = "202503"

con = duckdb.connect()
names = ", ".join(f"'{c}'" for c in PERF_COLS)

# 1. Monthly performance records, read straight from the raw txt files.
#
#    age    Months since the first payment, counted on the calendar (first payment month = 1).
#           The raw loan_age column is not used, because it restarts at 1 after a loan is
#           modified. A default five years in would then look like a first-year default.
#    dlq    Number of months behind on payments. 'RA' means the lender already owns the home,
#           so it is set to 99 to count as worse than any normal delinquency.
#    relief TRUE when the borrower was in forbearance or hit by a disaster. Missed payments in
#           these months do not mean the same thing as an ordinary default.

# Turn YYYYMM into a running month number (year * 12 + month), so months can be subtracted.
con.execute("""
    CREATE TABLE first_pay AS
    SELECT loan_seq_num AS loan_id,
           CAST(first_payment_date[1:4] AS INTEGER) * 12 + CAST(first_payment_date[5:6] AS INTEGER) AS first_month
    FROM 'data/processed/orig_2005_2020.parquet'
""")
con.execute(f"""
    CREATE VIEW perf AS
    SELECT p.*,
           CAST(period[1:4] AS INTEGER) * 12 + CAST(period[5:6] AS INTEGER) - f.first_month + 1 AS age,
           CAST(loan_age AS INTEGER) AS raw_loan_age,
           CASE WHEN dlq_status = 'RA' THEN 99 ELSE TRY_CAST(dlq_status AS INTEGER) END AS dlq,
           COALESCE(assist_plan, '') = 'F' OR COALESCE(disaster_flag, '') = 'Y' AS relief
    FROM read_csv('data/raw/sample_*/sample_perf_*.txt', delim='|', header=false,
                  all_varchar=true, names=[{names}]) p
    JOIN first_pay f USING (loan_id)
""")

# 2. loan_outcomes: squeeze each loan's monthly history into one row.
#    Default means 90+ days delinquent, which is dlq >= 3.
#    FILTER (WHERE ...) makes an aggregate look only at the months that match.
t = time.time()
con.execute(f"""
    CREATE TABLE loan_outcomes AS
    WITH o AS (
        SELECT loan_id,
               -- When did the loan first default?
               MAX(dlq) FILTER (WHERE age <= 12)                 AS worst_dlq_12m,
               MIN(age) FILTER (WHERE dlq >= 3)                  AS default_age,
               MIN(age) FILTER (WHERE dlq >= 3 AND NOT relief)   AS default_age_no_relief,
               MAX(age)                                          AS last_age,
               -- How did the loan end? These fields are filled only in its final month, so MAX picks them up.
               -- actual_loss is positive for a loss; mi_recoveries (insurance payout) is stored as negative.
               MAX(NULLIF(zb_code, ''))                          AS zb_code,
               MAX(NULLIF(zb_date, ''))                          AS zb_date,
               MAX(TRY_CAST(zb_removal_upb AS DOUBLE))           AS removal_upb,
               MAX(TRY_CAST(actual_loss AS DOUBLE))              AS actual_loss,
               MAX(TRY_CAST(mi_recoveries AS DOUBLE))            AS mi_recoveries,
               MAX(CASE WHEN mod_flag = 'Y' THEN 1 ELSE 0 END)   AS ever_modified,
               -- Was a disaster involved in the first year? The second version is stricter:
               -- the flag must be on in a month when the loan was already 90+ days late.
               MAX(CASE WHEN disaster_flag = 'Y' THEN 1 ELSE 0 END)
                   FILTER (WHERE age <= 12)                      AS disaster_12m,
               MAX(CASE WHEN disaster_flag = 'Y' THEN 1 ELSE 0 END)
                   FILTER (WHERE age <= 12 AND dlq >= 3)         AS disaster_dlq_12m,
               -- The old definition based on the raw loan_age. Kept only so notebook H can compare the two.
               COALESCE(MAX(dlq) FILTER (WHERE raw_loan_age <= 12) >= 3, FALSE) AS default_12m_loan_age,
               MAX(CASE WHEN disaster_flag = 'Y' THEN 1 ELSE 0 END)
                   FILTER (WHERE raw_loan_age <= 12 AND dlq >= 3) AS disaster_dlq_12m_loan_age,
               -- The same events as calendar months (YYYYMM), used to line defaults up with the 2017 hurricanes.
               MIN(period) FILTER (WHERE dlq >= 3)               AS default_period,
               MIN(period) FILTER (WHERE dlq >= 3 AND disaster_flag = 'Y') AS disaster_dlq_period,
               MIN(period) FILTER (WHERE disaster_flag = 'Y')              AS disaster_period
        FROM perf
        GROUP BY loan_id
    )
    SELECT o.*,
           l.vintage,
           l.first_payment_date,
           -- Use obs_12m to drop loans that are too young to judge.
           l.first_payment_date <= '{OBS_12M}'                   AS obs_12m,
           COALESCE(o.worst_dlq_12m >= 3, FALSE)                 AS default_12m
    FROM o
    JOIN 'data/processed/orig_2005_2020.parquet' l ON o.loan_id = l.loan_seq_num
""")
con.execute("COPY loan_outcomes TO 'data/processed/loan_outcomes.parquet' (FORMAT parquet)")
print("loan_outcomes:", con.execute("SELECT COUNT(*) FROM loan_outcomes").fetchone()[0],
      "rows in", round(time.time() - t, 1), "s")

# 3. vintage_curve: of the loans made in a year, how many had defaulted by month 1, 2, 3, ...?
#    A loan made in 2024 cannot show what happens at month 60. To keep the rate fair, each loan
#    is counted at a given age only if it has been observed that long.
#      lo    each loan, with the number of months it has been observed
#      caps  the size of each vintage and the longest age it has reached
#      ages  one row for every vintage and age to be calculated
con.execute(f"""
    COPY (
        WITH lo AS (
            SELECT vintage, default_age, default_age_no_relief,
                   date_diff('month', strptime(first_payment_date, '%Y%m'),
                             DATE '{LAST_PERIOD}') AS obs_months
            FROM loan_outcomes
        ),
        caps AS (
            SELECT vintage, COUNT(*) AS total_loans, MAX(obs_months) AS max_age
            FROM lo GROUP BY vintage
        ),
        ages AS (
            SELECT c.vintage, c.total_loans, r.age
            FROM caps c, LATERAL (SELECT UNNEST(range(1, c.max_age + 1)) AS age) r
        )
        SELECT a.vintage, a.age,
               COUNT(*) FILTER (WHERE lo.obs_months >= a.age)               AS n_loans,
               COUNT(*) FILTER (WHERE lo.obs_months >= a.age
                                  AND lo.default_age <= a.age)              AS cum_defaults,
               COUNT(*) FILTER (WHERE lo.obs_months >= a.age
                                  AND lo.default_age_no_relief <= a.age)    AS cum_defaults_no_relief
        FROM ages a
        JOIN lo ON lo.vintage = a.vintage
        GROUP BY a.vintage, a.age
        -- Stop the curve once fewer than 90% of the vintage's loans can be observed at that age.
        HAVING COUNT(*) FILTER (WHERE lo.obs_months >= a.age) >= 0.9 * ANY_VALUE(a.total_loans)
        ORDER BY a.vintage, a.age
    ) TO 'results/analysis/vintage_curve.csv' (HEADER)
""")

# 4. portfolio_monthly: the health of all active loans in each calendar month.
#    The average of a 0/1 value is a share, so AVG(CASE ...) gives a rate.
#    dlq >= 2 means 60+ days late, and zb_code '01' means the loan was paid off.
con.execute("""
    COPY (
        SELECT period,
               COUNT(*)                                           AS active_loans,
               AVG(CASE WHEN dlq >= 2 THEN 1 ELSE 0 END)          AS dlq60_rate,
               AVG(CASE WHEN assist_plan = 'F' THEN 1 ELSE 0 END) AS forb_rate,
               AVG(CASE WHEN zb_code = '01' THEN 1 ELSE 0 END)    AS prepay_rate
        FROM perf
        GROUP BY period
        ORDER BY period
    ) TO 'results/analysis/portfolio_monthly.csv' (HEADER)
""")
print("done in", round(time.time() - t, 1), "s")
