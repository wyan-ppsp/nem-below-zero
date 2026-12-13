# Generation Data Quality and Source Audit

**Source file:** `notebooks/07_generation_source_audit.ipynb`

**Canonical generated output locations:**

The paths below describe the working project after regeneration. Interval-level exports and intermediate files are intentionally omitted from the public package; summary selections are listed in docs/public_outputs.json and can be rebuilt in the README execution order.

| File | Directory |
|---|---|
| `negative_solar_duid_audit.csv` | `outputs/` |
| `negative_solar_aggregate_reconciliation.csv` | `outputs/` |
| `generation_quality_flag_runs.csv` | `outputs/` |
| `generation_quality_flag_run_summary.csv` | `outputs/` |
| `unmatched_duid_registry_audit.csv` | `outputs/` |
| `supplemental_duid_region_evidence.csv` | `outputs/intermediate/` |
| `unresolved_duid_power_activity.csv` | `outputs/` |
| `unmatched_duid_final_activity_review.csv` | `outputs/` |
| `shoal1_registration_evidence.csv` | `outputs/` |
| `pioneer_station_candidates.csv` | `outputs/` |

### Negative Solar Attribution

COHUNSF1 (Cohuna Solar Farm) recorded negative output at all 976 retained intervals with negative aggregate solar output. Reconstructing the regional solar sum from the December unit records matched the integrated dataset; the maximum absolute difference was approximately 9.7e-17 MW.

At these target intervals, the unit's minimum was -0.19 MW and its mean negative output was approximately -0.17 MW. Across all December records, COHUNSF1 had 1,975 negative readings. A negative unit reading does not necessarily produce a negative regional sum when other units are positive.

The unit had records throughout December, from 1 December 00:00 to 31 December 23:55. These observations do not establish commissioning dates or whether the negative readings reflected auxiliary consumption or measurement effects. The capture-price sensitivity from notebook 04 remained negligible; no generation totals were revised by this audit.

### Consecutive Regional Quality Flags

The 1,359 intervals with any generation-quality flag formed 848 runs. Median run duration was 5 minutes and maximum duration was 165 minutes. The longest run was 27 November 14:05 to 16:50 AEST, end exclusive, covering 33 consecutive intervals.

The confirmed source gap was one five-minute interval and overlapped the broader quality flags. It was not an additional excluded interval.

These are runs of regional quality flags, not individual-unit missing-record streaks, outage durations or complete losses of regional generation data. A region can remain flagged while different units contribute to the flag at successive intervals. Per-unit consecutive missing-record lengths were not reconstructed in this check.

### Unmatched Identifier Audit

The original unmatched inventory contained 387 distinct identifiers. Of these, 340 were explicitly non-VIC in the four supplied generation information workbooks. Supplemental AEMO loss-factor evidence identified nine more non-VIC identifiers. These classifications were documented in audit outputs without modifying the existing VIC generation mapping.

The remaining 38 identifiers covered 3,809,235 published records. Scanning the twelve raw archives reproduced the inventory record counts. For 33 identifiers, all 3,284,033 published readings were valid and exactly zero. This establishes zero contribution from their recorded values, not their identity or the absence of unreported observations.

Five identifiers had non-zero readings. Three were confirmed as non-VIC pumping loads: PUMP1 and PUMP2 (Wivenhoe, QLD1), and SNOWYP (Lower Tumut, NSW1). A fourth, SHOAL1, exactly matched the downloaded AEMO registration workbook: Shoalhaven Starches Cogeneration Plant, NSW1, natural gas. It is not the similarly named Shoalhaven pumped-hydro plant.

PIONEER remained the only unresolved non-zero identifier. The registration workbook listed Pioneer Sugar Mill in QLD1, but its DUID cells contained placeholders rather than PIONEER. Station-name similarity was retained as a candidate, not treated as an exact DUID match or a verified exclusion.

The audit therefore classified 353 identifiers as non-VIC, retained 33 zero-reading identifiers with unresolved identities, and retained one unresolved non-zero identifier. It did not establish exhaustive coverage of every VIC generator or eliminate all possible omitted-output risk.

### Evidence and Limitations

The downloaded registration workbook was the current snapshot, not a 2025 historical snapshot. Its classifications corroborate identities but do not independently establish their complete 2025 registration history. No mapping or integrated-generation values were silently changed.

Evidence sources:

- [AEMO registration and exemption list landing page](https://www.aemo.com.au/energy-systems/electricity/national-electricity-market-nem/participate-in-the-market/registration), workbook sheet `PU and Scheduled Loads`.
- [AEMO 2025-26 marginal loss factors](https://www.aemo.com.au/-/media/files/electricity/nem/security_and_reliability/loss_factors_and_regional_boundaries/2025-26-marginal-loss-factors/marginal-loss-factors-for-the-2025-26-fin-year.pdf?la=en).
- [AEMO revised loss-factor evidence used for Kidston generation units](https://www.aemo.com.au/-/media/files/electricity/nem/security_and_reliability/loss_factors_and_regional_boundaries/2025-26-marginal-loss-factors/marginal-loss-factors-for-the-2025-26-fin-year.pdf?rev=62ef3a2c1e274d1581bcae5439882f9a&sc_lang=en).

## Manual Evidence Provenance

Supplemental region assignments were entered manually after inspecting the cited AEMO sources. They were not extracted automatically from PDF files. The canonical record is `duid_evidence.csv`: DUID, Region, StationName, EvidenceSource, EvidenceURL, PrintedPage, TableOrWorksheet, EntryDate, EntryMethod and Scope. Table/row locators are provided even where printed-page numbers differ between PDF revisions.

Notebook 07 reads this CSV rather than maintaining separate region/name dictionaries. Exact registration matches remain distinct from station-name candidates. The current registration snapshot does not establish an unchanged registration throughout 2025.

## Scope of Potential Output Effects

The analysed renewable series contain mapped VIC wind and utility-scale solar, not every fuel type in the SCADA archive. A missing identifier would change those series only if it represented omitted VIC wind or solar output. Confirmed non-VIC units, pumping loads and SHOAL1's gas generation are outside these series. The 33 all-zero identifiers have no contribution from their published readings, regardless of their unresolved identities.

PIONEER was not precisely linked to the registration entry. The QLD sugar mill entry is only a candidate. Its exclusion is documented, but the audit does not prove zero omitted VIC wind/solar risk. No further identity investigation is planned within this release. No RT_ or DG_ identity is inferred from the spelling of its identifier.

## The Other 999 Negative COHUNSF1 Readings

All 8,928 December timestamps for COHUNSF1 were present. Of 1,975 negative unit readings, 976 coincided with retained aggregate-negative targets, 962 occurred in retained intervals with non-negative regional solar sums, and 37 were excluded by the existing generation-quality filter. Thus the other 999 readings are not explained by missing COHUNSF1 records.

Of those 999 readings, 888 were outside the target window (883 in the retained aggregate-non-negative group and five in the excluded group). The remaining 111 occurred within the target window. Other solar units can offset negative output in the regional sum. This arithmetic explanation does not establish the physical cause of the negative unit reading.

| Case | Records | OutsideTargetWindow | FirstInterval | LastInterval | MinimumMW | MeanMW |
| --- | --- | --- | --- | --- | --- | --- |
| Excluded by generation-quality filter | 37 | 5 | 2025-12-16 23:15:00 | 2025-12-29 21:50:00 | -0.1800 | -0.1641 |
| Retained aggregate non-negative | 962 | 883 | 2025-12-15 05:05:00 | 2025-12-31 23:20:00 | -0.2100 | -0.1662 |
| Retained aggregate-negative target | 976 | 0 | 2025-12-15 19:40:00 | 2025-12-24 04:50:00 | -0.1900 | -0.1698 |

Daily and hourly distributions are saved in `outputs/cohun_negative_readings_by_date.csv` and `outputs/cohun_negative_readings_by_hour.csv`. All 1,975 classified records are saved in `outputs/cohun_negative_readings_classified.csv`.

## Energy Proxy and External Reference Check

The calculation is sum(SCADA MW * 5/60) / 1,000 in GWh. It uses snapshot values as an approximation to interval-average output. Signed and positive output are exported separately. Available regional partial sums are included in observed subtotals; missing regional values are not filled or annualised. Quality-filtered subtotals cover fewer intervals and must not be presented as full-year totals. None of these are metered settlement quantities.

| Period | Technology | ObservedIntervals | RetainedIntervals | ObservedSignedProxyGWh | RetainedSignedProxyGWh |
| --- | --- | --- | --- | --- | --- |
| Annual | Wind | 105119 | 103761 | 13219.5956 | 13074.6149 |
| Annual | Utility-scale solar | 105119 | 103761 | 2321.7982 | 2287.0245 |
| Q1 | Wind | 25919 | 25537 | 2865.8376 | 2832.0291 |
| Q1 | Utility-scale solar | 25919 | 25537 | 718.4872 | 713.1884 |
| Q2 | Wind | 26208 | 25963 | 2952.7439 | 2926.4893 |
| Q2 | Utility-scale solar | 26208 | 25963 | 431.5748 | 427.9066 |
| Q3 | Wind | 26496 | 26300 | 4186.1666 | 4156.2570 |
| Q3 | Utility-scale solar | 26496 | 26300 | 467.4580 | 461.7110 |
| Q4 | Wind | 26496 | 25961 | 3214.8474 | 3159.8395 |
| Q4 | Utility-scale solar | 26496 | 25961 | 704.2782 | 684.2185 |

### Same-period external check

AEMO QED Q2 2025, printed page 32, section 2.3.4, reports Victorian wind output of 1,352 MW. The observed project average was 1,351.988987 MW, within the report's integer-MW rounding precision. Multiplying the rounded reference by 2,184 quarter-hours gives 2,952.768 GWh, compared with the project proxy of 2,952.743948 GWh. This is a quarter-level wind scale check, not a verification of calendar-year wind or solar totals.

### Annual context with a different period

The Victorian Government VRET 2024/25 Progress Report, Table 1, reports 12,229 GWh wind and 2,310 GWh large-scale solar for financial year 2024/25. They are useful scale context but cover different dates from calendar 2025. A direct percentage comparison requires matching reporting periods.

The four supplied 2025 QED workbooks were reviewed. Their NEM-wide VRE total charts must not be used as VIC totals, and their regional changes must not be treated as regional absolute generation. A same-period external annual reconciliation for both VIC technologies remains incomplete. Sources, locators and date comparability are recorded in `generation_energy_references.csv`; workbook hashes and chart scopes are recorded in `qed_workbook_review.csv`. The computed comparisons are in `outputs/generation_external_reference_comparison.csv`.

Reference links:

- [AEMO Q2 2025 report](https://www.aemo.com.au/-/media/files/major-publications/qed/2025/qed-q2-2025.pdf?rev=8732b44ba628445da5883f92e84cd87d&sc_lang=en), printed page 32, section 2.3.4.
- [Victorian VRET 2024/25 Progress Report](https://www.parliament.vic.gov.au/4a25bf/globalassets/tabled-paper-documents/tabled-paper-9503/vret-progress-report-2024-25-final.pdf), Table 1.

## Output Organisation

Runnable intermediate exports are routed to `outputs/intermediate`. Historical prototype exports are stored outside this project folder. The principal audit outputs listed above and the final `unmatched_duid_final_activity_review.csv` remain in `outputs`. Old exports are retained for traceability; no source files were deleted. `unresolved_duid_activity_review.csv` is an intermediate version and must not be used as the final audit table.


## Quality-Policy Definition and Reconstruction

KnownIncompleteGeneration includes all mapped VIC categories, not just wind and solar. A mapped unit contributes an internal-gap flag within its first-to-last observed monthly span, and a missing power value contributes a missing-power flag. Any null aggregate among categories present in that monthly dataset also flags the interval. Entirely absent monthly categories and units outside the observed span are not proven complete by these checks. The confirmed source-gap interval is excluded independently.

KnownIncompleteWindSolar counts only wind/solar internal gaps and missing power values and tests null wind/solar aggregates. It also excludes the confirmed source-gap interval. Both modes require finite, non-missing price, demand, wind and solar values. scripts/data_loading.py defines both masks; quality_mode in project_config.json selects the main policy. The conservative all-category main policy was retained for continuity and compared with the narrower policy, without silently substituting samples.

Unit-interval gap counts by category (not unique regional intervals):

| Category | Missing_within_span | Missing_power_values |
| --- | --- | --- |
| Battery | 8 | 0 |
| Coal | 10 | 0 |
| Gas | 21 | 0 |
| Hydro | 26 | 0 |
| Solar | 21 | 0 |
| Wind | 1950 | 0 |

Monthly category aggregate-null diagnostics before the confirmed-source-gap masking:

| Category | NullAggregateIntervals | NullBeforeFirstAggregate | NullAfterLastAggregate |
| --- | --- | --- | --- |
| Battery | 1 | 0 | 0 |
| Coal | 1 | 0 | 0 |
| Gas | 1 | 0 | 0 |
| Hydro | 0 | 0 | 0 |
| Solar | 1 | 0 | 0 |
| Wind | 0 | 0 | 0 |

All pre-first-aggregate null counts were zero. The proposed late-start category mechanism therefore did not explain exclusions in these files. A unit starting later than others is not by itself proof of this mechanism: existing units in the same category can keep the regional category aggregate non-null. This check does not establish commissioning dates.

### Sample and Output Sensitivity

| QualityMode | RetainedIntervals | ExcludedIntervals | RetainedNegativeIntervals | NegativeShare |
| --- | --- | --- | --- | --- |
| all_categories | 103761 | 1359 | 24820 | 0.239204 |
| wind_solar | 103773 | 1347 | 24827 | 0.239243 |

| QualityMode | MinimumCoveragePercent | IncludedEvents | ExcludedEvents | IncludedNegativeIntervals |
| --- | --- | --- | --- | --- |
| all_categories | 100 | 1737 | 125 | 15983 |
| all_categories | 95 | 1801 | 61 | 23395 |
| wind_solar | 100 | 1743 | 119 | 16634 |
| wind_solar | 95 | 1802 | 60 | 23425 |

| QualityMode | SharedHours | LongMinusShortDemandMW | LongMinusShortWindSolarMW | LongMinusShortPrice |
| --- | --- | --- | --- | --- |
| all_categories | 24 | -574.298369 | -157.378266 | -7.017710 |
| wind_solar | 24 | -574.046082 | -157.371321 | -6.990714 |

| QualityMode | Technology | Intervals | CapturePrice | CaptureRatePercent | NegativePriceOutputPercent |
| --- | --- | --- | --- | --- | --- |
| all_categories | Wind | 103761 | 47.125274 | 60.326821 | 28.248229 |
| all_categories | Utility-scale solar | 103761 | 26.448437 | 33.857632 | 45.601973 |
| wind_solar | Wind | 103773 | 47.124079 | 60.331226 | 28.249738 |
| wind_solar | Utility-scale solar | 103773 | 26.439411 | 33.849406 | 45.609458 |

The narrow policy added 12 intervals, including seven negative-price intervals. Across the 12 matched quarter/model pairs, maximum absolute differences were AUC 0.0000260835, AP 0.0000870865 and Brier 0.0000402666. Renewable inputs improved AUC/AP/Brier against their matched baselines in all three windows under both quality policies. This sensitivity supports the reported directional associations, not causality or exhaustive unit coverage.

At 100% event coverage, included events increased from 1,737 to 1,743 and represented intervals from 15,983 to 16,634. At 95%, events increased from 1,801 to 1,802 and intervals from 23,395 to 23,425. Small changes in individual interval flags can admit whole long events across a coverage threshold. Equal-hour long-minus-short demand remained approximately -574 MW under both policies.

The main findings continue to use all_categories. Outputs/quality_policy_capture_prices.csv includes all monthly capture-price comparisons; outputs/quality_policy_model_metrics.csv contains all quarter/model results; outputs/quality_policy_event_conditions.csv contains duration-group conditions. Additional retained timestamps are in outputs/quality_policy_additional_intervals.csv. No missing power values were imputed.

### Active and Historical Output Locations

The final table is outputs/unmatched_duid_final_activity_review.csv. Active audit intermediates (unmatched_duids_remaining_review.csv, unmatched_duids_requiring_review.csv, unmatched_duid_audit_with_evidence.csv, unresolved_duid_activity_review.csv and related stage exports) are in outputs/intermediate and are regenerated in notebook order. Historical prototype outputs are stored outside this project folder. The final source data and principal diagnostic tables remain in outputs. Do not confuse an intermediate activity review with the final audit table.


### Energy-Proxy Scale Check

Summing all available regional SCADA values, including known partial regional sums, gave observed-only calendar-2025 proxies of 13,219.60 GWh wind and 2,321.80 GWh utility-scale solar. Each series has 105,119 non-missing observations; no missing value was filled or annualised. The main quality-retained subtotals over 103,761 intervals were 13,074.61 and 2,287.02 GWh, respectively. SCADA snapshots times 5/60 approximate interval energy; none of these quantities are metered annual totals.

For the same Q2 2025 period, the project wind mean of 1,351.988987 MW agrees with AEMO's rounded 1,352 MW (QED Q2 2025, printed page 32, section 2.3.4). This corresponds to 2,952.743948 GWh versus 2,952.768 GWh when the rounded reference is multiplied by quarter-hours. It is a wind quarter-level scale check, not a same-period annual wind-and-solar reconciliation; that annual external check remains incomplete.

