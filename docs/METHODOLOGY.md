# Methodology

## Data preparation

Combine 12 monthly VIC1 price-demand CSVs, preserve source filenames and derive
IntervalStart. Check expected annual count, missing fields, duplicate keys,
five-minute continuity and interval boundaries. Export one cleaned annual CSV.

Import the cleaned export into SQL Server for querying and reconciliation.
SQL is not a second raw-data cleaning implementation in this workflow.

## Descriptive analysis

Use arithmetic interval averages, monthly medians, negative-price frequency,
hourly profiles and weekday/weekend comparisons. The June >1,000 AUD/MWh
diagnostic isolates a subset for interpretation without deleting valid extremes.

An event is a run of strictly negative prices at adjacent five-minute timestamps
within a region and period type. Zero prices terminate a strict-negative event.
Events can cross days or months. Boundary events may be truncated by the dataset.

Full-year demand groups use the 33.33rd and 66.67th percentiles, approximately
4,344.09263 MW and 5,251.96686 MW. Comparisons are descriptive, not causal.

## Generation integration

Map SCADA units to region and technology using the generation-mapping inputs.
Aggregate mapped output to timestamps and join to price-demand intervals.
Retain mapping and coverage diagnostics. Do not fill missing generation with zero.

Exclude KnownIncompleteGeneration or ConfirmedSourceGap intervals and require
observed demand, RRP, wind and solar. The 103,761 retained rows are the generation
analysis sample. This conservative filter is broader than a wind/solar-only check.

Combined wind/solar output groups use retained-sample percentile boundaries of
approximately 1,183.83086 MW and 2,161.46120 MW. Joint comparisons apply the
full-year demand boundaries to the retained sample. They do not completely
control for demand, season, time of day, dispatch or curtailment.

## Classification

Use logistic regression to classify same-interval RRP < 0. The baseline uses
demand, one-hot encoded hour, seasonal month sine/cosine and a weekend flag.
The expanded model adds actual wind and utility-scale solar output.
Fit preprocessing and classifiers on January-September only. Evaluate on
October-December. The constant reference predicts the training prevalence.

Report ROC-AUC, average precision and Brier score overall and by month. Use
probability bins to compare predicted means with observed negative shares.
Do not fit a recalibration transform on the evaluation data and then report it
as independently validated performance.

The comparison is retrospective: contemporaneous actual generation and demand
are not established as available before the prediction interval. Full-year
exploration preceded evaluation. Results describe retrospective classification;
see [verification boundaries](RECONCILIATION.md#verification-boundaries) and
[FINDINGS.md](../FINDINGS.md) for evaluation and interpretation limits.

The additional Q4 algorithm comparison in notebook 03 reuses the same 77,800
training and 25,961 evaluation rows, the same renewables feature set and
the same preprocessing. A random forest is fitted with 200 trees, maximum
depth 10, minimum leaf size 32 and random seed 42. The settings are fixed
for this benchmark. The Q4 outcomes are used for scoring.

The five-minute persistence rule assigns the price sign of the immediately
preceding interval from the complete price series. It returns a hard 0 or 1;
its Brier score is therefore its misclassification rate. The previous price
is a different input from the contemporaneous features of the fitted
classifiers. Its operational publication timing has not been verified.
The comparison is historical and does not establish advance forecast skill.


## Reproducibility status

The verification scripts check local raw/clean agreement, event reconstruction,
quality-filtered model rows and exported metrics. Current evidence and remaining
checks are documented in [Reconciliation](RECONCILIATION.md#verification-boundaries).

## Additional Price-State and Residual-Proxy Analyses

Notebooks 08 and 09 reuse the main all-category quality-retained sample. Solar price-state contributions divide each state's spot-value proxy by total positive-output energy proxy; they add exactly to the existing capture price before display rounding. Within-state capture prices use a different denominator and are not additive. These are realised portfolio spot-value and energy proxies.

The residual-demand proxy subtracts signed wind and solar SCADA from TOTALDEMAND. It is a deliberately limited arithmetic feature, not measured thermal generation, a physical network balance or an operational forecast. No independent rooftop series is added or subtracted. Its full-sample quantile groups are descriptive and are not model inputs. Boundary ties can create slightly unequal demand-group counts.

Model comparisons reuse the original three expanding evaluation windows and identical calendar inputs. Regressions that use only the residual proxy constrain wind and solar to share the same subtraction coefficient relative to demand in the raw-unit linear predictor. Separate inputs relax that restriction; out-of-sample results need not dominate every metric. The existing baseline and renewables metrics are regression-checked within 1e-10. Data-availability, calendar-specification, probability calibration, prior exploration, serial-dependence and endogeneity limitations remain applicable.


## Power BI summary tables

The [compact report](../powerbi/NEM_Below_Zero.pbix) is built from the same source data as the local report and stores only aggregates. All four tables group data by month and day type. FactIntervals adds hour of day, DimPriceState adds price state, and MarketGroups adds demand and wind/solar output groups. [prepare_powerbi_summary.py](../scripts/prepare_powerbi_summary.py) reads pbi_intervals.csv, pbi_calendar.csv and pbi_price_states.csv from the reporting step.

| Table | Rows | One row represents |
|---|---:|---|
| DimDate | 24 | Month and day type (weekday or weekend) |
| FactIntervals | 576 | Month, day type and hour of day |
| DimPriceState | 72 | Month, day type and price sign (negative, zero or positive) |
| MarketGroups | 213 | An observed month, day type, demand group and wind/solar output group in the valid generation sample |

DimDate filters the three summary tables via Period (10 times the month number, plus one on weekends). Hour and group selections are specific to their respective tables. Use the shared slicers for comparisons across visuals.

FactIntervals stores sums and counts. Average price divides the sum of RRP by the interval count. Negative share divides negative intervals by all intervals. Generation measures use valid observations only. Capture price divides total spot value by total positive energy. Each price state's solar contribution uses the same total solar energy for the selected months and day types. This keeps multi-month results weighted by the appropriate denominator.

The four CSVs are local audit outputs. The report stores a compressed copy of the aggregates, so refresh does not require access to a local file path. Replacing the embedded snapshot requires updating the model separately.
