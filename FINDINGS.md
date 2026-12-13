# Negative Electricity Prices and the Market Value of Wind and Solar Generation

The [interactive Power BI report](powerbi/NEM_Below_Zero.pbix) summarises the results by month and day type, with separate views of hourly patterns, price states and demand versus wind and solar output.

## Key Findings

1. The VIC1 price dataset covers 105,120 five-minute intervals, with no missing values, duplicate keys or irregular interval gaps detected.
2. Negative prices occurred in 23.95% of annual intervals; their share reached 54.57% in the 12:00 hourly group.
3. There were 1,862 observed negative-price events, with a maximum duration of 2,545 minutes.
4. Wind and utility-scale solar captured 60.33% and 33.86% of the matched-sample market average price, respectively.
5. The main Q4 classification AUC improved from 0.8800 to 0.9379 with renewables; removing month features still gave AUC gains of 0.0803, 0.0751 and 0.0636 in Q2-Q4.
6. Negative-price frequency was 52.73% in the low-demand tercile versus 3.31% in the high-demand tercile.
7. In the main 95%-coverage event sample, long events represented 11.99% of events but 80.88% of negative-price intervals.
8. Equal-hour standardisation left long events with demand 574.30 MW below short events; the comparison is descriptive, not causal.
9. In the Q4 comparison, five-minute persistence achieved ROC AUC 0.9626 using the immediately preceding price sign. The renewables logistic regression and random forest scored 0.9379 and 0.9322, respectively.

CSV and JSON files under `outputs/` are generated locally and excluded from the repository. See the [README](README.md) for reproduction steps.

## Source File Index

| File | Findings |
|---|---|
| notebooks/01_data_quality_check.ipynb | Preparation, quality and annual metrics |
| sql_notebook/01_import_and_checks.sql | Import and reconciliation |
| sql_notebook/02_market_patterns.sql | Monthly, hourly, weekday/weekend and June diagnosis |
| sql_notebook/03_negative_price_events.sql | Continuous negative-price events |
| sql_notebook/04_demand_groups.sql | Demand-level comparison |
| notebooks/02_generation_full_year.ipynb | Generation quality and associations |
| notebooks/03_negative_price_model.ipynb | Retrospective classification, calibration and Q4 algorithm and benchmark comparisons |
| notebooks/04_renewable_capture_price.ipynb | Capture prices, negative-price exposure and negative-output diagnostics |
| notebooks/05_model_time_validation.ipynb | Expanding-window validation, month-feature sensitivity and mean probability bias |
| notebooks/06_negative_event_conditions.ipynb | Event conditions, coverage sensitivity and hour standardisation |
| notebooks/07_generation_source_audit.ipynb | Negative-solar unit attribution, quality-flag run lengths and unmatched-DUID audit |
| notebooks/08_solar_price_states.ipynb | Solar output and spot-value decomposition by negative, zero and positive prices |
| notebooks/09_residual_demand_comparison.ipynb | Demand versus residual proxy, identical-window model comparison and distribution diagnostics |
| scripts/market_extensions.py | Shared implementations and reconciliation assertions for notebooks 08 and 09 |
| docs/RECONCILIATION.md | Price-frequency reference checks and reconciliation provenance |
| scripts/verify_price_outputs.py | Raw/clean price equality, event boundaries and saved-model-score checks; outputs/price_verification.json |
| scripts/verify_findings.py | Assertions for current findings, sample policies, model regression and stable CSV schemas |
| scripts/verify_sql_exports.py | Fresh SSMS 03/04 exports versus independently recomputed Python metrics |
| docs/SQL_RECONCILIATION.md | SSMS rerun evidence, normalized exports and threshold-precision note |
| scripts/data_loading.py | Shared annual input validation and named quality policies |
| scripts/prepare_reporting_data.py | Compact Excel components, full local Power BI fact/dimension exports and Python control targets |
| scripts/build_excel_summary.mjs | Four-sheet formula-linked summary and four editable charts, authored with Artifact Tool |
| scripts/verify_reporting_exports.py | Saved XLSX values/chart bindings and Python reporting-export checks; not native Power BI verification |
| scripts/prepare_powerbi_summary.py | Rebuild the four summary tables from local reporting exports |
| powerbi/NEM_Below_Zero.pbix | Market Overview and Renewable Value, with month and day-type filters |
| scripts/build_public_release.py | Builds the code-and-summary package from docs/public_outputs.json |
| scripts/quality_sensitivity.py | Paired all-category and wind/solar-only sensitivity checks |
| docs/DATA_QUALITY.md | Detailed generation audit, manual evidence and energy-reference limitations |
| docs/duid_evidence.csv | Manually transcribed DUID evidence with table/worksheet locators |

## Scope and Definitions

- Region: VIC1.
- Analysis year: 2025.
- Data source: AEMO PRICE_AND_DEMAND monthly CSV files.
- Resolution: five-minute intervals.
- Price unit: AUD/MWh.
- Demand unit: MW. TOTALDEMAND is the regional market demand field, not metered household consumption or total underlying consumption.
- Generation source: unit-level SCADA records aggregated using the project's fuel mapping.
- SCADA output multiplied by 5/60 is an energy proxy, not metered interval energy.
- Utility-scale solar excludes rooftop solar.
- Calendar grouping uses IntervalStart.
- IntervalStart = SETTLEMENTDATE minus five minutes.
- Timestamps use NEM market time: AEST (UTC+10), without daylight saving.
- Negative prices are defined as RRP < 0.
- Average prices are arithmetic interval averages, not demand-weighted averages.

## 1. Python Data Preparation and Quality Checks

**Source file:** `notebooks/01_data_quality_check.ipynb`

**Output files:**
- `outputs/vic_price_demand_2025_clean.csv`
- `outputs/data_quality_summary.csv`

### Data Preparation

The analysis combines the 12 monthly files, records each row's source and sorts the observations by interval start time.

### Quality Results

| Check | Result |
|---|---:|
| Total records | 105,120 |
| Source files | 12 |
| Regions | VIC1 only |
| Missing values across all columns | 0 |
| Duplicate records by REGION, SETTLEMENTDATE and PERIODTYPE | 0 |
| Non-five-minute gaps | 0 |
| First interval start | 2025-01-01 00:00:00 |
| Last interval start | 2025-12-31 23:55:00 |

### Annual Metrics

| Metric | Result |
|---|---:|
| Average price | 77.89 AUD/MWh |
| Average demand | 4,881.17 MW |
| Negative-price intervals | 25,177 |
| Negative-price share | 23.95% |

### Interpretation

The checked dataset has complete five-minute coverage for 2025, with no missing values, duplicate records or irregular time gaps detected by these checks.

These checks do not establish that every source value is economically or physically correct.

## 2. SQL Import and Reconciliation

**Source file:** `sql_notebook/01_import_and_checks.sql`

**Input file:** `outputs/vic_price_demand_2025_clean.csv`

**Database table:** `NemVicProject.dbo.price_demand_clean`

### Import Results

SQL Server imported the cleaned annual dataset. Repeating the import left the row count unchanged. See [SQL reconciliation](docs/SQL_RECONCILIATION.md) for the checks.

| Metric | SQL result |
|---|---:|
| Total records | 105,120 |
| Source files | 12 |
| First interval start | 2025-01-01 00:00:00 |
| Last interval start | 2025-12-31 23:55:00 |
| Average price | 77.885945 AUD/MWh |
| Average demand | 4,881.166142 MW |
| Negative-price intervals | 25,177 |
| Negative-price share | Approximately 0.23950723 |
| Duplicate groups | 0 |
| Non-five-minute gaps | 0 |

### Reconciliation Finding

SQL and Python agreed on row counts, source files, time coverage and negative-price counts. Average price and demand matched to the reported precision.

Both analyses used the same cleaned CSV, so the comparison checks the import and calculations but cannot independently validate the cleaning process.

## 3. Monthly Price and Demand Patterns

**Source file:** `sql_notebook/02_market_patterns.sql`

| Month | Average price (AUD/MWh) | Median price (AUD/MWh) | Negative-price share |
|---|---:|---:|---:|
| January | 48.35 | 60.25 | 28.64% |
| February | 68.55 | 65.91 | 24.55% |
| March | 61.75 | 67.68 | 18.48% |
| April | 74.76 | 79.00 | 16.26% |
| May | 78.05 | 76.63 | 16.88% |
| June | 264.60 | 138.17 | 4.00% |
| July | 82.13 | 69.91 | 12.25% |
| August | 93.19 | 80.01 | 12.91% |
| September | 55.27 | 33.55 | 31.39% |
| October | 51.37 | 19.35 | 38.88% |
| November | 31.92 | 7.47 | 44.32% |
| December | 27.51 | 8.95 | 38.90% |

### Findings

- June had the highest monthly average price:
  264.60 AUD/MWh.
- June also had the highest monthly median price:
  138.17 AUD/MWh.
- December had the lowest monthly average price:
  27.51 AUD/MWh.
- November had the highest negative-price share:
  44.32%.
- June had the lowest negative-price share:
  4.00%.
- July had the highest monthly average demand:
  5,941.99 MW, but a lower average price than June.

### Limitation

These results describe monthly variation within 2025. One year of observations does not establish a recurring seasonal pattern.

## 4. Intraday Price and Demand Patterns

**Source file:** `sql_notebook/02_market_patterns.sql`

Each hourly group contains 4,380 five-minute observations.

| Observation | Result |
|---|---:|
| Lowest hourly average price | 8.49 AUD/MWh, hour 12 |
| Highest hourly negative-price share | 54.57%, hour 12 |
| Highest hourly average price | 202.01 AUD/MWh, hour 19 |
| Highest hourly average demand | 6,293.99 MW, hour 18 |

### Findings

- Midday average prices were lower than evening averages.
- Each hourly group from hour 10 through hour 13 had a
  negative-price share above 50%.
- The highest hourly average price occurred at hour 19.
- The highest hourly average demand occurred at hour 18.

Hourly groups use interval start times. Of the 4,380 intervals beginning between 12:00 and 12:55, 2,390 had negative prices (54.57%).

## 5. Weekday and Weekend Comparison

**Source file:** `sql_notebook/02_market_patterns.sql`

| Metric | Weekday | Weekend |
|---|---:|---:|
| Five-minute intervals | 75,168 | 29,952 |
| Average price (AUD/MWh) | 88.99 | 50.01 |
| Average demand (MW) | 5,020.33 | 4,531.91 |
| Negative-price share | 21.99% | 28.88% |

### Findings

- Weekend average prices were lower than weekday averages.
- Weekend average demand was lower than weekday demand.
- The weekend negative-price share was higher by
  6.89 percentage points, based on rounded percentages.

### Definitions and Limitation

Weekdays are Monday to Friday. Weekends are Saturday and Sunday. Public holidays are not classified separately.

These are descriptive associations. The analysis does not establish that lower demand caused negative prices.

## 6. June High-Price Diagnosis

**Source file:** `sql_notebook/02_market_patterns.sql`

**Diagnostic threshold:** RRP > 1,000 AUD/MWh.

The threshold was introduced during exploratory analysis; it was not preregistered.

| Metric | Result |
|---|---:|
| June intervals | 8,640 |
| Intervals above 1,000 AUD/MWh | 161 |
| Share above 1,000 AUD/MWh | 1.86% |
| Average price across all June intervals | 264.60 AUD/MWh |
| Average price at or below 1,000 AUD/MWh | 137.37 AUD/MWh |
| June median price | 138.17 AUD/MWh |
| June maximum price | 17,500.00 AUD/MWh |

### Findings

Only 1.86% of June intervals exceeded 1,000 AUD/MWh. However, the average across all intervals was 264.60 AUD/MWh, compared with 137.37 AUD/MWh for intervals at or below the threshold.

High-price intervals therefore materially elevated June's arithmetic average price.

June also had the highest monthly median price. Its high average reflects both an elevated central price level and the influence of the high-price tail.

### Limitation

The conditional average is a diagnostic comparison, not a replacement for the actual monthly average.

No high-price records were deleted or modified.

## 7. Continuous Negative-Price Events

**Source file:** `sql_notebook/03_negative_price_events.sql`

### Definition

An event consists of consecutive five-minute intervals with RRP < 0. A non-negative interval or a time gap ends the event. Events are not split at midnight or month boundaries.

EventEnd is the end of the final negative-price interval. Duration is calculated as the interval count multiplied by five minutes.

### Results

- Total events: 1,862.
- Total negative-price intervals: 25,177.
- Total negative-price duration: 2,098.08 hours.
- Average event duration: 67.61 minutes.
- Shortest event: 5 minutes.
- Longest event: 2,545 minutes (42 hours 25 minutes).

The total interval count matches the annual negative-price count from the import reconciliation.

### Longest Observed Event

- Start: 2025-12-24 23:50 AEST.
- End: 2025-12-26 18:15 AEST.
- Interval count: 509.
- Minimum price: -253.60 AUD/MWh.
- Average price: -55.50 AUD/MWh.

### Interpretation and Limitation

Negative prices occurred in both short episodes and prolonged continuous periods. The longest observed event extended across multiple calendar days.

Events touching the dataset boundaries may be truncated. Durations describe events observed within the 2025 dataset.

## 8. Demand-Level Comparison

**Source file:** `sql_notebook/04_demand_groups.sql`

### Group Definitions

Demand groups use the full-year 2025 TOTALDEMAND distribution:

- Low: demand at or below the one-third quantile.
- Medium: demand above the one-third quantile and at or below
  the two-thirds quantile.
- High: demand above the two-thirds quantile.

The SQL thresholds were approximately 4,344.09 and 5,251.97 MW. Small [differences in percentile precision](docs/SQL_RECONCILIATION.md) between SQL and Python did not change the group assigned to any of the 105,120 intervals.

These are dataset-specific exploratory groups, not predefined market operating categories.

### Results

Each group contains 35,040 intervals.

Low demand:
- Average demand: 3,669.84 MW.
- Average price: 9.29 AUD/MWh.
- Negative-price intervals: 18,476.
- Negative-price share: 52.73%.

Medium demand:
- Average demand: 4,775.24 MW.
- Average price: 64.81 AUD/MWh.
- Negative-price intervals: 5,542.
- Negative-price share: 15.82%.

High demand:
- Average demand: 6,198.42 MW.
- Average price: 159.56 AUD/MWh.
- Negative-price intervals: 1,159.
- Negative-price share: 3.31%.

### Reconciliation

SQL and Python assigned 35,040 intervals to each group and counted 25,177 negative-price intervals in total.

### Interpretation and Limitation

Lower-demand intervals were associated with lower average prices and a higher frequency of negative prices.

This comparison does not establish causation or control for time of day, season, generation availability, renewable output or interconnector conditions.

## 9. Wind and Utility-Scale Solar Analysis

**Source file:** `notebooks/02_generation_full_year.ipynb`

### Analysis Sample and Quality Sensitivity

The conservative all-category quality policy retains 103,761 of 105,120 intervals. Restricting the checks to wind and solar retains 103,773, adding only 12 intervals, seven with negative prices. The policy comparison contains 12 matched model pairs (24 fitted model results); maximum absolute AUC change within a pair is 0.0000261. Annual capture-price differences are below 0.01 AUD/MWh for both technologies. Main conclusions are unchanged, so the original policy remains the main specification.

Flag definitions, category-gap attribution, category aggregate-null diagnostics and observed-only energy-proxy checks are documented in [DATA_QUALITY.md](docs/DATA_QUALITY.md). The same-period annual external generation reconciliation remains incomplete; the available Q2 wind scale check is documented there. Missing generation was not filled with zero, and coverage checks do not establish exhaustive reporting by every unit.

### Output and Demand Associations

| Combined output group | Intervals | Average output (MW) | Average price (AUD/MWh) | Negative-price share |
|---|---:|---:|---:|---:|
| Low | 34,587 | 691.20 | 153.27 | 8.40% |
| Medium | 34,587 | 1,646.64 | 58.01 | 24.09% |
| High | 34,587 | 2,991.89 | 23.06 | 39.27% |

Retained-sample output boundaries are approximately 1,183.83086 MW and 2,161.46120 MW. Higher output is associated with lower prices and higher negative-price frequency.

| Demand group | Output group | Intervals | Average price (AUD/MWh) | Negative-price share |
|---|---|---:|---:|---:|
| Low | Low | 9,052 | 33.66 | 31.58% |
| Low | Medium | 15,032 | 7.05 | 50.92% |
| Low | High | 10,360 | -9.46 | 74.05% |
| Medium | Low | 11,955 | 115.39 | 0.38% |
| Medium | Medium | 10,287 | 68.04 | 6.13% |
| Medium | High | 12,294 | 12.58 | 39.11% |
| High | Low | 13,580 | 266.36 | 0.01% |
| High | Medium | 9,268 | 129.54 | 0.52% |
| High | High | 11,933 | 62.10 | 9.23% |

The association persists within broad demand groups. These are descriptive comparisons, not causal estimates or hypothetical capacity-addition scenarios. Actual generation can respond to dispatch and curtailment. Rooftop solar is not included in the utility-scale solar series.

In the filtered sample, mean solar output peaked at 10:00 (654.49 MW) and wind at 20:00 (1,750.62 MW). Mean prices ranged from 8.59 AUD/MWh at noon to 202.74 AUD/MWh at 19:00. Section 4 uses all price intervals, which explains the slight differences. The timing of the solar peak alone cannot establish whether curtailment occurred.

## 10. Retrospective Negative-Price Classification

**Source file:** `notebooks/03_negative_price_model.ipynb`

Training uses 77,800 retained January-September intervals, with a negative-price share of 18.35%. Evaluation uses 25,961 October-December intervals, with a share of 40.61%. Preprocessing and logistic regression were fitted on the training sample only.

Baseline inputs are demand, hour, seasonal month features and a weekend flag. The expanded model adds actual wind and utility-scale solar output.

| Model | ROC-AUC | Average precision | Brier score |
|---|---:|---:|---:|
| Baseline | 0.8800 | 0.8361 | 0.1392 |
| With renewables | 0.9379 | 0.8995 | 0.1060 |
| Constant reference | 0.5000 | 0.4061 | 0.2907 |

| Month | Baseline AUC | Renewables AUC | Baseline Brier | Renewables Brier |
|---|---:|---:|---:|---:|
| October | 0.8451 | 0.9432 | 0.1580 | 0.0974 |
| November | 0.8842 | 0.9353 | 0.1385 | 0.1197 |
| December | 0.9098 | 0.9397 | 0.1210 | 0.1014 |

Adding renewables improved AUC and average precision in each evaluation month. The model still underestimated negative-price frequency in all 10 populated probability bins. The higher prevalence in Q4 may have contributed to this bias. Section 13 compares mean probability errors across quarters.

For example, the renewables model's 0.3-0.4 bin has a mean predicted probability of 34.79% and an observed negative-price share of 60.41%. Strong discrimination does not establish reliable absolute probabilities.

The inputs are actual values from the same interval as the price outcome. This is retrospective classification, not an operational advance forecast. Full-year exploration preceded evaluation, so the evaluation period is not an untouched research holdout. One year, serial dependence and unresolved generation coverage issues limit generalisation. No causal or trading-profit claim is made.

### Q4 algorithm and benchmark comparison

This comparison uses the same 25,961 Q4 evaluation intervals. Logistic regression and random forest use the same demand, wind, solar and calendar features, the same preprocessing, and the same January-September training rows. The random forest settings were fixed for this comparison.

| Method | ROC AUC | Average precision | Brier score | Mean probability bias |
|---|---:|---:|---:|---:|
| Constant reference | 0.5000 | 0.4061 | 0.2907 | -0.2226 |
| Five-minute persistence | 0.9626 | 0.9311 | 0.0361 | 0.0000 |
| Logistic regression with renewables | 0.9379 | 0.8995 | 0.1060 | -0.0643 |
| Random forest with renewables | 0.9322 | 0.9013 | 0.1255 | -0.1031 |

The constant reference uses the training negative-price share. The persistence rule copies the price sign of the immediately preceding five-minute interval from the full price timeline, so it returns a hard 0 or 1. Its Brier score is therefore also its misclassification rate.

Persistence performed best on this sample and requires the preceding price to be available. Among the fitted models, logistic regression had higher ROC AUC and lower Brier loss, while random forest had slightly higher average precision. The models use different information from persistence, so this comparison cannot establish which would forecast better in advance.

## 11. External Frequency Cross-Check

Source: docs/RECONCILIATION.md and scripts/verify_price_outputs.py.

AEMO's relevant quarterly series includes zero prices; the project excludes them from strict-negative results. Local non-positive shares of 25.1852% in Q1 and 43.1461% in Q4 match published values of 25.2% and 43.1% at display precision. The three headline price/event figures were reconstructed from local original CSVs. Quarterly reports do not directly verify event count or maximum duration. A fresh official CSV snapshot has not been compared row by row.

## 12. Wind and Solar Capture Prices

**Source file:** `notebooks/04_renewable_capture_price.ipynb`

[Monthly capture prices](outputs/renewable_capture_price_monthly.png)

### Method and Annual Results

Capture price was calculated as sum(price * positive output) divided by sum(positive output), using the common quality-filtered sample of 103,761 intervals. Capture rate is capture price divided by the arithmetic market average for those same intervals. Negative-price output exposure uses the same positive-output weights.

| Technology | Intervals | AverageMarketPrice | CapturePrice | CaptureRatePercent | NegativePriceOutputPercent | NegativeOutputIntervals |
| --- | --- | --- | --- | --- | --- | --- |
| Wind | 103761 | 78.1166 | 47.1253 | 60.3268 | 28.2482 | 0 |
| Utility-scale solar | 103761 | 78.1166 | 26.4484 | 33.8576 | 45.6020 | 976 |

Wind captured 47.13 AUD/MWh and solar 26.45 AUD/MWh, versus the matched market average of 78.12 AUD/MWh. Their capture rates were 60.33% and 33.86%. Negative-price output exposure was 28.25% for wind and 45.60% for solar. These results describe the timing of generation relative to spot prices.

In November, solar's capture price was -5.89 AUD/MWh and its negative-price output exposure was 76.81%. June's market average was 265.12 AUD/MWh, compared with capture prices of 86.01 for wind and 118.72 for solar. These use the quality-retained June sample; section 3 reports 264.60 AUD/MWh from all June price intervals.

### Negative Solar Output Diagnostic

There were 976 retained negative aggregate solar observations between 15 December 19:40 and 24 December 04:50 AEST (interval-start timestamps), at night or twilight, ranging from -0.19 to -0.05 MW. This is consistent with small net imports or measurement effects. Notebook 07 subsequently traced negative readings at all 976 target intervals to COHUNSF1 (Cohuna Solar Farm) and reconciled the regional aggregate to the underlying unit records. The physical cause remains unconfirmed.

Original values were preserved. Negative output was clipped only when constructing positive-generation weights. The solar capture price was 26.448437 AUD/MWh with positive-output weights and 26.448094 with signed net-output weights: a difference of 0.000343 AUD/MWh.

### Limitations

SCADA snapshots multiplied by 5/60 provide approximate energy weights, not metered interval energy. Results represent the regional generation portfolio, not individual station revenues. Contracts, subsidies, fees, costs and asset-level settlement arrangements were not modelled. Capture prices are spot-revenue proxies, not realised profits.

## 13. Expanding-Window Model Validation

**Source file:** `notebooks/05_model_time_validation.ipynb`

**Shared code:** `scripts/model_validation.py`, `scripts/data_loading.py`.

### Evaluation Design and Main Results

Each training window began in January and ended just before the evaluation quarter. Q2 used three months of training data, Q3 six months and Q4 nine months. Preprocessing was fitted within each training window using the all-category quality policy.

| EvaluationQuarter | Model | ROC_AUC | AveragePrecision | BrierScore |
| --- | --- | --- | --- | --- |
| Q2 | Baseline | 0.831343 | 0.538284 | 0.093823 |
| Q2 | With renewables | 0.962945 | 0.793103 | 0.048601 |
| Q2 | Constant reference | 0.500000 | 0.124369 | 0.122391 |
| Q3 | Baseline | 0.859392 | 0.604218 | 0.110531 |
| Q3 | With renewables | 0.940742 | 0.791531 | 0.076449 |
| Q3 | Constant reference | 0.500000 | 0.186540 | 0.151764 |
| Q4 | Baseline | 0.880012 | 0.836122 | 0.139189 |
| Q4 | With renewables | 0.937852 | 0.899475 | 0.106041 |
| Q4 | Constant reference | 0.500000 | 0.406109 | 0.290735 |

Adding wind and solar improved AUC, average precision and Brier score in all three windows.

### Month-Feature Sensitivity

Matched model pairs were additionally evaluated without month sine/cosine terms, retaining demand, hour and weekend inputs. The Q2 incremental AUC gain narrowed from 0.1316 to 0.0803 mainly because baseline AUC increased from 0.8313 to 0.8841 (+0.0528); the renewables model changed only from 0.9629 to 0.9644 (+0.0015). This identifies sensitivity to the baseline calendar specification, not a causal decomposition of seasonal extrapolation.

| EvaluationQuarter | CalendarSpecification | AUCImprovement | APImprovement | BrierReduction |
| --- | --- | --- | --- | --- |
| Q2 | With month | 0.131601 | 0.254819 | 0.045222 |
| Q2 | Without month | 0.080308 | 0.212342 | 0.026730 |
| Q3 | With month | 0.081349 | 0.187313 | 0.034081 |
| Q3 | Without month | 0.075061 | 0.183437 | 0.044840 |
| Q4 | With month | 0.057840 | 0.063353 | 0.033148 |
| Q4 | Without month | 0.063577 | 0.066416 | 0.036792 |

### Mean Predicted Probability

Shares and probabilities below are fractions; bias is mean prediction minus observed negative-price share.

| EvaluationQuarter | Model | TrainingNegativeShare | ObservedNegativeShare | MeanPredictedProbability | MeanProbabilityBias |
| --- | --- | --- | --- | --- | --- |
| Q2 | Baseline | 0.240514 | 0.124369 | 0.034574 | -0.089795 |
| Q2 | With renewables | 0.240514 | 0.124369 | 0.133903 | 0.009533 |
| Q2 | Baseline without month | 0.240514 | 0.124369 | 0.137648 | 0.013279 |
| Q2 | Renewables without month | 0.240514 | 0.124369 | 0.145183 | 0.020813 |
| Q3 | Baseline | 0.181961 | 0.186540 | 0.185810 | -0.000730 |
| Q3 | With renewables | 0.181961 | 0.186540 | 0.154179 | -0.032360 |
| Q3 | Baseline without month | 0.181961 | 0.186540 | 0.097188 | -0.089352 |
| Q3 | Renewables without month | 0.181961 | 0.186540 | 0.147880 | -0.038660 |
| Q4 | Baseline | 0.183509 | 0.406109 | 0.386378 | -0.019731 |
| Q4 | With renewables | 0.183509 | 0.406109 | 0.341787 | -0.064323 |
| Q4 | Baseline without month | 0.183509 | 0.406109 | 0.306249 | -0.099861 |
| Q4 | Renewables without month | 0.183509 | 0.406109 | 0.301508 | -0.104602 |

The Q2 original baseline underpredicted (3.46% versus 12.44% observed); adding renewables brought the mean prediction close to the observed share (13.39%, or +0.95 percentage points). In Q4, the baseline predicted 38.64% against 40.61% observed, while renewables predicted 34.18%. Better AUC and Brier score therefore coexisted with greater aggregate underprediction. Mean bias is not calibration across all risk levels, and these diagnostics do not isolate prevalence shifts from other market changes.

### Generation-Quality Policy Sensitivity

Repeating both calendar specifications in all three windows under the wind/solar-only quality rule changed AUC by at most 0.0000261, AP by 0.0000871 and Brier by 0.0000403 across the 12 matched model pairs (24 fitted model results). The renewable-input advantage remained in every window under either policy. Full values are saved in outputs/quality_policy_model_metrics.csv and interpreted in docs/DATA_QUALITY.md.

### Limitations

Contemporaneous realised demand and generation make this retrospective classification, not an advance forecast or causal estimate. All windows are in one previously explored year; overlapping training samples are not independent replications. Compare AP within windows because prevalence differs. No claim of reliable operational probabilities or trading profits is made.

## 14. Negative-Price Event Conditions

**Source file:** `notebooks/06_negative_event_conditions.ipynb`

### Event Definition and Reconciliation

Events were reconstructed from the complete price timeline before applying generation-quality restrictions. Counts matched the recorded SQL baseline: 1,862 events, 25,177 negative-price intervals, and a longest duration of 2,545 minutes. Event ends are exclusive. The longest event ran from 24 December 23:50 to 26 December 18:15 AEST.

### Main Sample and Coverage Sensitivity

The 95% coverage threshold is adopted as the main descriptive sample; 100% is retained as a strict sensitivity comparison. This choice followed inspection of data availability and was not preregistered. Within partially covered events, condition means use valid intervals only, without filling missing values. Duration and event price summaries use the full event.

| MinimumCoveragePercent | IncludedEvents | ExcludedEvents | IncludedNegativeIntervals |
| --- | --- | --- | --- |
| 100 | 1737 | 125 | 15983 |
| 95 | 1801 | 61 | 23395 |

The strict rule excluded 125 events containing 9,194 negative-price intervals, or 36.52% of the full negative-price sample. Longer events were more likely to contain at least one flagged interval.

The 95% rule retained 1,801 events and 23,395 intervals (92.92% of all negative intervals). It added 63 long events and one medium event.

Under the strict rule, 153 long events represented 8.81% of included events but 72.16% of their negative-price intervals. Under the 95% rule, 216 long events represented 11.99% of events and 80.88% of intervals. Here, long means at least 120 minutes, medium means 30 to under 120, and short means under 30. These are descriptive reporting categories.

| MinimumCoveragePercent | LongMinusShortDemandMW | LongMinusShortWindSolarMW | LongMinusShortPrice |
| --- | --- | --- | --- |
| 100 | -741.7622 | -241.9595 | -11.2995 |
| 95 | -773.1397 | -269.3660 | -11.2700 |

At 95% coverage, long events had mean demand 773.14 MW lower, combined wind and solar output 269.37 MW lower, and mean prices 11.27 AUD/MWh more negative than short events. Patterns were similar at 100% coverage. Each event had equal weight in these comparisons.

### Same-Hour Comparison

To check whether overnight coverage mechanically lowered long-event solar averages, each event was first averaged within each hour. Event-hour means were then averaged within duration groups. Both groups were standardised using equal weights over the same 24 hours.

| DemandMW | WindMW | SolarMW | WindSolarMW | Price | DurationGroup | SharedHours |
| --- | --- | --- | --- | --- | --- | --- |
| 4648.1517 | 2471.6162 | 334.0321 | 2805.6483 | -10.0167 | Short: under 30 min | 24 |
| 4073.8533 | 2332.2189 | 316.0511 | 2648.2700 | -17.0345 | Long: 120 min or more | 24 |

After hour standardisation, long events had demand 574.30 MW lower, wind output 139.40 MW lower, solar output 17.98 MW lower, combined wind and solar output 157.38 MW lower, and prices 7.02 AUD/MWh more negative than short events. Demand was lower in all 24 hourly comparisons. Renewable-output and price differences did not have the same sign in every hour.

The lower-demand association persisted after accounting for hour mix. The smaller combined-output contrast shows that aggregation matters; it does not isolate how much of the difference is explained by night.

### Limitations

The hour-standardised comparison uses a different weighting scheme from the event-weighted comparison. Events spanning several hours contribute to several hourly cells. Some evening cells contain few events, and no confidence intervals or dependence-adjusted significance tests were fitted.

Hour standardisation does not control for season, day type, network conditions, dispatch or curtailment. These comparisons condition on negative-price events, not on all market intervals. They do not estimate event occurrence risk or establish that demand caused event duration. Relaxed coverage does not eliminate missing-data bias.

## 15. Generation Source and Coverage Audit

**Source file:** `notebooks/07_generation_source_audit.ipynb`

COHUNSF1 was negative at all 976 retained aggregate-negative targets between 15 December 19:40 and 24 December 04:50 AEST. Of its other 999 negative readings, 962 occurred when other units offset them to a non-negative regional sum and 37 were excluded by the main quality rule; 888 were outside the target window. Manual evidence locators, intermediate/final output paths, all-category versus wind/solar sensitivity and unresolved PIONEER scope are documented in [DATA_QUALITY.md](docs/DATA_QUALITY.md).

## 16. Solar Price-State Decomposition

**Source file:** `notebooks/08_solar_price_states.ipynb`; shared implementation: `scripts/market_extensions.py`.

[Solar generation and spot value by price state](outputs/solar_price_states.png)

The common main sample contains 103,761 quality-retained intervals. Price states partition RRP < 0, RRP == 0 and RRP > 0. Positive solar SCADA MW times 5/60 supplies the energy proxy, consistently with section 12. Original signed observations are unchanged. Interval counts include intervals with zero solar output; output shares use positive-output energy weights instead.

| PriceState | Intervals | SolarEnergyProxyPercent | CapturePriceWithinState | CapturePriceContribution |
| --- | --- | --- | --- | --- |
| Negative | 24820 | 45.6020 | -22.7092 | -10.3559 |
| Zero | 1832 | 2.5152 | 0.0000 | 0.0000 |
| Positive | 77109 | 51.8828 | 70.9374 | 36.8043 |

Negative-price intervals accounted for 45.60% of the positive solar energy proxy; zero prices accounted for 2.52% and positive prices for 51.88%. Negative prices occurred in 23.92% of retained intervals, so the output-weighted exposure and time share are different quantities.

The negative-price state's contribution was -10.3559 AUD/MWh and the positive state's contribution was +36.8043 AUD/MWh, with zero contribution at zero prices. Contributions use total solar energy proxy across all states as the denominator and sum, before rounding, to the existing 26.4484 AUD/MWh solar capture price. Within-state capture prices instead divide by each state's own energy and must not be added across states. Annual and all twelve monthly decompositions were reconciled against notebook 04 within 1e-10.

This separates observed negative-price exposure from the value earned at positive prices in an uncontracted spot-value proxy. It does not measure realised revenue, lost profit, settlement energy, contracts, subsidies, operating costs or counterfactual curtailment. It does not explain why a price state occurred.

## 17. Residual-Demand Proxy Comparison

**Source file:** `notebooks/09_residual_demand_comparison.ipynb`; shared implementation: `scripts/market_extensions.py`.

[Demand and residual-demand comparison](outputs/residual_demand_comparison.png)

ResidualDemandProxyMW = TOTALDEMAND - Wind_MW - Solar_MW, preserving signed observations. The quantity is an arithmetic proxy, not a physical dispatch balance, observed thermal generation requirement or complete net-load measure. No additional rooftop-solar, interconnector, loss or storage series is introduced. Its 38 below-zero observations are not interpreted as measured exports, oversupply or unmet demand.

### Descriptive comparison

Each variable has its own full-retained-sample linear-interpolated tercile thresholds. Demand and proxy groups are separate rankings, not matched operating states. Boundary ties can give slightly unequal counts; groups cover all 103,761 rows. These exploratory thresholds are not used as model inputs.

| Variable | Group | Intervals | AveragePrice | NegativePercent |
| --- | --- | --- | --- | --- |
| TOTALDEMAND | Low | 34587 | 9.2544 | 52.6730 |
| TOTALDEMAND | Medium | 34588 | 64.8816 | 15.7887 |
| TOTALDEMAND | High | 34586 | 160.2166 | 3.2990 |
| ResidualDemandProxyMW | Low | 34587 | -6.3324 | 61.6301 |
| ResidualDemandProxyMW | Medium | 34587 | 58.6357 | 9.9748 |
| ResidualDemandProxyMW | High | 34587 | 182.0465 | 0.1561 |

The residual proxy's low/high groups had negative-price shares of 61.63% and 0.16%; demand's groups on this same retained sample had shares of 52.67% and 3.30%. Section 8 instead uses the full price sample and reports 52.73% and 3.31%. Spearman price correlations were 0.6766 for demand and 0.8680 for the proxy; these are descriptive rank associations, not independence-adjusted significance tests.

### Identical-window model comparison

The three specifications use identical training/evaluation observations and the existing expanding Q2, Q3 and Q4 windows. Every model includes the same one-hot hour, month sine/cosine and weekend features. Preprocessing is fitted on training observations only. The demand and separate-wind/solar models reproduce notebook 05 AUC, AP and Brier values within 1e-10.

| EvaluationQuarter | Model | ROC_AUC | AveragePrecision | BrierScore | MeanProbabilityBias |
| --- | --- | --- | --- | --- | --- |
| Q2 | Demand + calendar | 0.8313 | 0.5383 | 0.0938 | -0.0898 |
| Q2 | Residual proxy + calendar | 0.9444 | 0.6637 | 0.0848 | 0.0908 |
| Q2 | Demand + wind + solar + calendar | 0.9629 | 0.7931 | 0.0486 | 0.0095 |
| Q3 | Demand + calendar | 0.8594 | 0.6042 | 0.1105 | -0.0007 |
| Q3 | Residual proxy + calendar | 0.9448 | 0.7937 | 0.0810 | -0.0581 |
| Q3 | Demand + wind + solar + calendar | 0.9407 | 0.7915 | 0.0764 | -0.0324 |
| Q4 | Demand + calendar | 0.8800 | 0.8361 | 0.1392 | -0.0197 |
| Q4 | Residual proxy + calendar | 0.9351 | 0.8915 | 0.1088 | -0.0690 |
| Q4 | Demand + wind + solar + calendar | 0.9379 | 0.8995 | 0.1060 | -0.0643 |

The residual proxy improved AUC, average precision and Brier relative to demand alone in all three windows under this calendar specification. Q4 AUC was 0.8800 for demand, 0.9351 for the proxy and 0.9379 for separate wind/solar inputs. In Q3 the proxy had slightly higher AUC than the separate-input model (0.9448 versus 0.9407) but a worse Brier score (0.0810 versus 0.0764). No one model dominates every metric/window.

Probability bias remains material: the Q2 proxy model predicted a mean 21.52% against 12.44% observed, while Q4 predicted 33.71% against 40.61% observed. Better discrimination is not evidence of reliable absolute probabilities. The original Q2 baseline's month-specification sensitivity discussed in section 13 still applies; these comparisons do not isolate an independent causal contribution from renewables.

### Limitations

Contemporaneous realised inputs make this retrospective classification, not an advance forecast or a trading strategy. A single residual proxy imposes a common subtraction weight on wind and solar; separate inputs allow different fitted relationships. The evaluation year was already explored, serial dependence is present, and no dependence-adjusted uncertainty interval was estimated. Calendar controls do not remove dispatch endogeneity or establish causality. The formula is not an operational energy balance or evidence of curtailment.

## 18. Limitations and Future Work

The results cover Victoria in 2025. Testing other years and NEM regions would show whether long events consistently account for most negative-price hours and whether solar faces greater negative-price exposure than wind. Some generator identities, including PIONEER, remain unresolved in the [generation audit](docs/DATA_QUALITY.md).

The previous five-minute price sign was the strongest Q4 benchmark. A 30-minute forecast test could compare persistence with models using only information available when the forecast is issued. The evaluation should check both ranking and probability calibration on a previously unseen period.

For wind and solar assets, the next question is how much spot value could change under different curtailment rules. Comparing those scenarios with contract payments, certificate revenue and storage costs would help assess when reducing output makes economic sense.
