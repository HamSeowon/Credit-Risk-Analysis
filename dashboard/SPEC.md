# Power BI dashboard spec

Build in Power BI Desktop (Windows) and save as `dashboard/credit_risk.pbix`.
Four pages: Overview, Risk drivers, Vintage, Loss.

**One rule for every number:** compute rates as measures from counts or dollar totals. Never sum or average a rate column.
Example: averaging the `lgd` column over vintages gives 25.6%. The true LGD is 45.4%.

## 1. Load the data

Copy these files from `results/analysis/` to the Windows PC, then Home > Get data > Text/CSV.

| File | One row = | Page |
|---|---|---|
| `portfolio_monthly.csv` | calendar month | 1 |
| `A_vintage_profile.csv` | vintage | 1 |
| `C_fico_ltv_long.csv` | FICO band × LTV band | 2 |
| `C_iv.csv` | variable | 2 |
| `vintage_curve.csv` | vintage × loan age | 3 |
| `D_lgd_by_vintage.csv` | vintage | 4 |
| `D_lgd_by_ltv.csv` | LTV band | 4 |
| `D_expected_loss.csv` | vintage | 4 |

All files are aggregates. Do not load anything from `data/`.

**Power Query, `portfolio_monthly` only:** Add Column > Custom Column, name it `date`, then set its type to Date.

```
= #date(Number.FromText(Text.Start(Text.From([period]), 4)), Number.FromText(Text.End(Text.From([period]), 2)), 1)
```

**Column settings:** set `vintage`, `age` and `period` to "Don't summarize". Hide the ready-made rate columns (`default_rate`, `lgd`, `lgd_before_mi`, `pd`, `ead`, `el_per_loan`, `loss_pct_of_orig_upb`, `dlq60_rate`, `forb_rate`, `prepay_rate`) in report view, so they cannot be dragged into a chart by mistake.

## 2. Model

Modeling > New table:

```dax
Vintage = SELECTCOLUMNS(GENERATESERIES(2005, 2025), "Vintage", [Value])
```

Create one-to-many relationships (single direction) from `Vintage[Vintage]` to the `vintage` column of `vintage_curve`, `A_vintage_profile`, `D_lgd_by_vintage` and `D_expected_loss`. Power BI may show the last three as one-to-one; that also works.

The other tables have no vintage column, so a vintage slicer does not change them. Do not put a vintage slicer on page 2.

## 3. Measures

```dax
60+ Dlq Rate =
DIVIDE(
    SUMX(portfolio_monthly, portfolio_monthly[dlq60_rate] * portfolio_monthly[active_loans]),
    SUM(portfolio_monthly[active_loans])
)

Forbearance Rate =
DIVIDE(
    SUMX(portfolio_monthly, portfolio_monthly[forb_rate] * portfolio_monthly[active_loans]),
    SUM(portfolio_monthly[active_loans])
)

12M Default Rate = DIVIDE(SUM(C_fico_ltv_long[defaults]), SUM(C_fico_ltv_long[loans]))

Cum Default Rate =
IF(
    HASONEVALUE(vintage_curve[age]) && HASONEVALUE(Vintage[Vintage]),
    DIVIDE(SUM(vintage_curve[cum_defaults]), SUM(vintage_curve[n_loans]))
)

Cum Default Rate No Relief =
IF(
    HASONEVALUE(vintage_curve[age]) && HASONEVALUE(Vintage[Vintage]),
    DIVIDE(SUM(vintage_curve[cum_defaults_no_relief]), SUM(vintage_curve[n_loans]))
)

LGD = DIVIDE(SUM(D_lgd_by_vintage[actual_loss]), SUM(D_lgd_by_vintage[removal_upb]))

LGD (50+ loans) = IF(SUM(D_lgd_by_vintage[loss_loans]) >= 50, [LGD])

LTV LGD After MI = DIVIDE(SUM(D_lgd_by_ltv[actual_loss]), SUM(D_lgd_by_ltv[removal_upb]))

LTV LGD Before MI = DIVIDE(SUM(D_lgd_by_ltv[loss_before_mi]), SUM(D_lgd_by_ltv[removal_upb]))

Loss per Loan = DIVIDE(SUM(D_expected_loss[total_loss]), SUM(D_expected_loss[n_loans]))
```

Why the `IF(HASONEVALUE(...))` guard: the curve is already cumulative. Adding ages 12 and 13 together counts the same defaults twice, so the measure stays blank unless exactly one age and one vintage are selected.

Format: rates as percentage with 2 decimals (LGD with 1), `Loss per Loan` as currency with 0 decimals.

## 4. Pages

Use the finding as the page title.

### Page 1: Overview

> **Serious delinquency peaked twice in 20 years: 4.8% after the financial crisis (Jan 2010) and 4.0% in COVID (Jun 2020)**

- Line chart: x = `date` (continuous, not the date hierarchy), y = `60+ Dlq Rate`.
- Line chart below it, same x-axis range: `Forbearance Rate`. Keep two charts, not two y-axes.
- Constant lines on the x-axis: 2008-09 "Financial crisis", 2020-03 "COVID", 2022-03 "Rate hikes".
- Line chart: x = `vintage`, y = `pct_fico_below_660` from `A_vintage_profile` (one row per vintage, so the column is safe here).
- Footnote: "Sample of about 50,000 loans per vintage, not Freddie Mac's full portfolio. Forbearance codes start in January 2014."

### Page 2: Risk drivers

> **Credit score separates risk best: 12-month default rates run from 0.08% to 4.8% across FICO and LTV, a 57x difference**

- Matrix: rows = `fico_band`, columns = `ltv_band`, values = `12M Default Rate`. Background color: one blue gradient, light to dark. Turn off subtotals or label them clearly.
- Bar chart: `variable` by `iv` from `C_iv`, sorted descending.
- Footnote: "Default = 90+ days delinquent within 12 calendar months. Vintages 2005-2024. Cells under 200 loans are left out."

### Page 3: Vintage

> **2007 loans were the worst in the long run: 15.7% defaulted within 10 years, but only 1.1% in the first 12 months**

- Line chart: x = `age`, y = `Cum Default Rate`, legend = `Vintage[Vintage]`.
- Same chart with `Cum Default Rate No Relief`, same y-axis maximum (18%).
- Line colors: 2005-2008 `#257DE0`, all others `#B0B0B0`; make 2007 thicker.
- Slicer: `Vintage[Vintage]` (multi-select).
- Footnote: "The right chart leaves out months in forbearance or with a disaster flag. Curves stop when fewer than 90% of loans can be observed."

### Page 4: Loss

> **Each 2007 loan lost $7,263 on average, against $44 for 2017: more loans failed, and each failure cost more**

- Column chart: x = `Vintage[Vintage]`, y = `Loss per Loan`.
- Column chart: x = `Vintage[Vintage]`, y = `LGD (50+ loans)`.
- Clustered column chart: x = `ltv_band`, y = `LTV LGD Before MI` (`#F47230`) and `LTV LGD After MI` (`#257DE0`).
- Card: `LGD`.
- Footnote: "Losses realized up to March 2026; recent vintages will still grow. 7% of loss-type exits have no reported loss and are left out."

## 5. Check the measures

Compare these with Power BI before finishing. They were computed from the CSV files.

| Measure | Filter | Expected |
|---|---|---|
| 60+ Dlq Rate | period 201001 | 4.80% |
| 60+ Dlq Rate | period 202006 | 3.99% |
| Forbearance Rate | period 202006 | 4.69% |
| 12M Default Rate | none | 0.56% |
| 12M Default Rate | FICO <620, all LTV | 3.35% |
| Cum Default Rate | vintage 2007, age 12 / 36 / 120 | 1.11% / 9.05% / 15.74% |
| Cum Default Rate | vintage 2017, age 36 | 3.34% |
| Cum Default Rate No Relief | vintage 2017, age 36 | 1.07% |
| Cum Default Rate | no age selected | blank |
| LGD | none | 45.4% |
| LGD | vintage 2007 / 2017 | 49.4% / 14.1% |
| LTV LGD Before / After MI | LTV 91-95 | 52.0% / 29.3% |
| Loss per Loan | vintage 2007 / 2017 | $7,263 / $44 |

If `LGD` shows 25.6%, the `lgd` column is being averaged instead of the measure.

## 6. When finished

Export one screenshot per page to `dashboard/` as `page1_overview.png`, `page2_risk_drivers.png`, `page3_vintage.png` and `page4_loss.png`. The README will use them in Stage 8.
