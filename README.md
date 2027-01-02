# Credit Risk Analysis: Freddie Mac mortgages, 2005–2025

**When does a mortgage default become a real loss?** This project looks at who defaults, when, and how much is lost, and then at how three outside shocks changed the answer: the 2008 financial crisis, the 2017 hurricanes and COVID.

An analysis of 1.05 million US home loans (a sample of about 50,000 per year) using DuckDB SQL and Python.

> This analysis is extended into an automated monitoring system: [Automated-Credit-Risk-Monitoring](https://github.com/HamSeowon/Automated-Credit-Risk-Monitoring)

## Key findings

**A jump in defaults does not have to mean a jump in losses.** COVID pushed new defaults to the highest peak in 20 years, yet almost none became losses. The financial crisis had a lower peak and far larger losses. ([notebook E](notebooks/E_external_shocks.ipynb))

| | Peak monthly default rate | Ended in a loss within 48 months | House prices over those 48 months |
|---|---|---|---|
| Calm period (2015–2016) | – | 32% | +22% |
| Financial crisis (2008–2010) | 0.41% | 46% | −3% |
| Hurricanes (FL and TX, 2017) | 0.84% | 1.1% | +48% |
| COVID (2020) | 1.77% | 0.5% | +48% |

![What happened within 48 months of the first default](results/analysis/E_shock_outcomes.png)

**Who defaults, when, and how much is lost**

1. **Lending standards tightened sharply after 2007.** Loans with a FICO score below 660 fell from 14.9% of the 2007 vintage to 2.4% in 2009. ([notebook A](notebooks/A_portfolio.ipynb))
2. **Credit score separates risk best.** Its information value (0.70) is over three times that of DTI (0.21) or LTV (0.20), and it ranks first in every era. Across FICO × LTV groups, 12-month default rates run from 0.08% to 4.8%, a 57x difference. ([notebook C](notebooks/C_risk_drivers.ipynb))
3. **The first year hides most of the risk.** Of 2007 loans, 1.1% defaulted within 12 months but 15.7% within 10 years. ([notebook B](notebooks/B_vintage.ipynb))
4. **Mortgage insurance reverses the loss ranking.** For 2005–2008 loans with LTV 91–95, the loss was 60% of the balance before insurance and 33% after. That is lower than the 54% on LTV 61–80 loans, which carry almost no insurance. ([notebook D](notebooks/D_loss.ipynb))

**What the shocks did**

5. **The crisis followed house prices.** States where prices fell most had 2.4 times the monthly default rate of states where they held (0.33% against 0.14%). ([notebook E](notebooks/E_external_shocks.ipynb))
6. **COVID defaults were mostly payment relief.** 97% were in forbearance or disaster relief when they happened. Of those, 0.2% ended in a loss, against 7.7% of the defaults outside relief, with the same house price growth. ([notebook E](notebooks/E_external_shocks.ipynb))
7. **Hurricanes explain most of the 2017 jump in early defaults.** 2017 loans defaulted in their first year 2.5 times as often as 2016 loans. Removing disaster-flagged defaults closes 64% of that gap; the rest is not fully explained. ([notebook E](notebooks/E_external_shocks.ipynb))

![Cumulative default rate by vintage](results/analysis/B_vintage_curves.png)

![12-month default rate by FICO and LTV](results/analysis/C_fico_ltv_heatmap.png)

## Dashboard

In progress: a Power BI dashboard with four pages (overview, risk drivers, vintage, loss). Design and measures: [dashboard/SPEC.md](dashboard/SPEC.md).

<!-- TODO: add screenshots when the dashboard is built
![Overview](dashboard/page1_overview.png)
![Risk drivers](dashboard/page2_risk_drivers.png)
![Vintage](dashboard/page3_vintage.png)
![Loss](dashboard/page4_loss.png)
-->

## Methods

- **Default:** first time a loan is 90+ days delinquent. Two versions: within 12 months (risk drivers) and over the loan's life (vintage curves).
- **Calendar months, not `loan_age`:** `loan_age` in the raw data restarts after a loan modification. Using it would count 8,616 first-year defaults instead of 5,618.
- **Censoring:** recent loans have not been observed for long, so each loan counts only for the months it could be observed.
- **WoE and IV:** measure how well each variable separates good and bad loans, overall and within each era.
- **Risk bands:** cut-offs at FICO 620/660/740, LTV 80 and DTI 43 follow common US mortgage underwriting lines.
- **LGD (loss given default):** weighted by dollar amount, not a mean of loan-level percentages. PD × LGD × EAD is checked against the actual total loss.
- **Comparing shocks:** monthly rate of first defaults among loans that had not defaulted before, also compared with similar loans (credit score, LTV, age) in 2015–2016. Every default is then followed for 48 months.
- **Relief months:** COVID forbearance and disaster flags are separated from ordinary delinquency.

## Limitations

- This is a sample with about the same number of loans per year, not Freddie Mac's full portfolio.
- Losses for recent vintages are still growing. About 7% of loss-type exits have no reported loss amount and are left out.
- Forbearance codes start in January 2014, so earlier relief cannot be identified.
- The shock comparison shows patterns, not causes. Relief and rising house prices came together, and there is only one event of each kind.
- The 2017 study covers 191 defaults; state results outside FL and TX rest on very few cases.

## Data and how to run

State house prices come from FHFA and state unemployment from BLS through FRED. Both are public and already included in `results/analysis/state_macro.csv`; run `python sql/get_state_macro.py` to refresh them.

The data is Freddie Mac's Single-Family Loan-Level sample dataset. Under its terms, this repository holds only aggregated results and no loan-level data.

1. Download the 2005–2025 sample files from Freddie Mac and unzip them to `data/raw/sample_YYYY/`.
2. Build `data/processed/orig_2005_2020.parquet` with `src/load_data.py` from the monitoring repository. Despite its name, the file covers 2005–2025.
3. Run:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python sql/build_tables.py                 # builds the analysis tables, under a minute
jupyter nbconvert --to notebook --execute --inplace notebooks/*.ipynb
```

## Tech stack

DuckDB (SQL), Python (pandas, NumPy, matplotlib), Jupyter, Power BI
