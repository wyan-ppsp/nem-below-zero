# Data Dictionary

## Price-demand table

Five-minute VIC1 observations. SQL destination: NemVicProject.dbo.price_demand_clean.

| Field | Meaning | Unit / rule |
|---|---|---|
| REGION | Market region | VIC1 only |
| SETTLEMENTDATE | Source settlement interval-end timestamp | AEST; no daylight saving |
| IntervalStart | Start of represented interval | SETTLEMENTDATE minus five minutes |
| TOTALDEMAND | Source regional demand power measure | MW; not interval energy or all behind-the-meter consumption |
| RRP | Regional reference price | AUD/MWh; signed numeric value |
| PERIODTYPE | Source period type | TRADE in the current sample |
| SourceFile | Original monthly CSV basename | Traceability field |

No currency or energy-unit conversion was applied to RRP in the cleaned export. Zero and negative prices are retained. Missing values are distinct from zero.

## Generation and quality fields

| Field | Meaning |
|---|---|
| Wind_MW | Aggregated wind SCADA output for mapped VIC units; MW |
| Solar_MW | Aggregated utility-scale solar SCADA output; MW; excludes rooftop solar |
| WindSolar_MW | Derived sum of Wind_MW and Solar_MW |
| KnownIncompleteGeneration | Current diagnostics indicate incomplete generation coverage; broader than wind/solar alone |
| ConfirmedSourceGap | Explicitly identified source-gap interval |

The flags overlap. Do not sum their counts as mutually exclusive exclusions. A populated regional total can still be incomplete. Unit coverage checks do not guarantee exhaustive reporting outside each unit's observed span.

## Derived analysis fields

| Field | Rule |
|---|---|
| IsNegative | 1 if RRP < 0, otherwise 0 for observed prices |
| NonPositive | RRP <= 0; external-comparison indicator only |
| Hour | Hour extracted from IntervalStart, 0-23 |
| IsWeekend | Saturday or Sunday; public holidays not classified separately |
| MonthSin / MonthCos | Seasonal month encoding used by the classifier |
| EventStart | First included interval start |
| EventEnd | Last included interval start plus five minutes; exclusive endpoint |
| DurationMinutes | NegativeIntervals multiplied by five |
| MinimumPrice | Lowest RRP within an event |
| BaselineScore | Saved negative-class probability from the baseline model |
| RenewablesScore | Saved negative-class probability from the expanded model |

## June diagnostic threshold

Definition: RRP > 1,000 AUD/MWh, applied only to June 2025.

This round-number exploratory cutoff was selected to examine the contribution of extreme positive prices to June's arithmetic mean. It is not an official market threshold, not a pre-registered choice, and not a data-exclusion rule. The main analysis retains those prices. The mean at or below the cutoff is a subset statistic, not a counterfactual estimate of the market without spikes.

## Sample definitions

- Price-demand SQL summaries: all 105,120 intervals.
- Generation analysis: 103,761 intervals after the current quality filter.
- Model training: retained intervals before 1 October 2025, 77,800 rows.
- Model evaluation: retained intervals from 1 October 2025, 25,961 rows.

Do not compare statistics across these samples without labelling the difference.


## Revision: Energy Proxies and Evidence Records

- ObservedSignedProxyGWh: sum of available signed regional SCADA MW * 5/60 / 1000. Includes known partial regional sums and excludes missing values without imputation. Not a metered annual total.
- ObservedPositiveProxyGWh: the same calculation with negative regional output clipped to zero.
- RetainedSignedProxyGWh: signed proxy over quality-retained intervals only; not scaled to a year.
- SCADA MW * 5/60 is an energy approximation from snapshots, not metered interval energy.
- ObservedIntervals and RetainedIntervals identify the sample supporting each subtotal.
- duid_evidence.csv contains manually transcribed identity evidence. PrintedPage is optional when TableOrWorksheet supplies an exact locator; EntryDate and EntryMethod are required.
- A generation-quality run is a consecutive sequence of regional flags, not an outage or per-unit missing-record streak.
- PIONEER remains an unresolved SCADA identifier; the QLD sugar-mill station-name candidate is not an exact DUID match.
- Storage modelling is outside this project's scope.


## Named Quality Policies

- KnownIncompleteGeneration: broad mapped-VIC-unit/monthly-category flag across all fuels; not a renewable-only flag.
- WindSolarInternalGapRecords: count of known missing wind/solar unit records inside first-to-last monthly observed spans at an interval.
- WindSolarMissingPowerRecords: count of present wind/solar records with missing SCADAVALUE at an interval.
- KnownIncompleteWindSolar: wind/solar internal-gap or missing-power count above zero, or null wind/solar aggregate; also set at the confirmed source gap.
- NullBeforeFirstAggregate: monthly category-null interval count before its first non-null regional aggregate, not a unit commissioning measure.
- Main policy all_categories retains 103,761 intervals; sensitivity wind_solar retains 103,773. Counted unit gaps overlap and are not unique five-minute intervals.
- Runtime intermediate files live in outputs/intermediate; outputs/archive contains historical prototype exports.

## Solar Price-State and Residual-Demand Outputs

| Field | Definition / unit |
|---|---|
| PriceState | Negative if RRP < 0; Zero if RRP == 0; Positive if RRP > 0 |
| SolarEnergyProxyMWh | Sum(max(Solar_MW, 0) * interval_minutes/60); SCADA approximation, not metered energy |
| SolarEnergyProxyPercent | State energy proxy divided by energy proxy across all states in that annual/monthly sample, times 100 |
| SolarSpotValueProxyAUD | Sum(RRP * positive solar energy proxy); uncontracted spot-value proxy, not realised profit |
| CapturePriceWithinState | State value proxy divided by state energy proxy; AUD/MWh |
| CapturePriceContribution | State value proxy divided by energy proxy across all states; AUD/MWh; contributions sum to total capture price |
| PositiveOutputIntervals | State interval count with Solar_MW > 0; differs from all state intervals |
| ResidualDemandProxyMW | TOTALDEMAND - Wind_MW - Solar_MW; signed arithmetic proxy in MW, not a physical energy balance |
| Variable / Group | Separate full-retained-sample demand or proxy terciles; thresholds use linear interpolation and right-closed bins |
| SpearmanWithPrice | Rank correlation with RRP on the same retained rows; descriptive, without significance claims |
| AUCChangeFromDemand / APChangeFromDemand | Model metric minus demand-plus-calendar metric in the same evaluation quarter |
| BrierReductionFromDemand | Demand-plus-calendar Brier minus model Brier; positive means a reduction |

Annual and monthly denominators must not be mixed. Zero energy produces an undefined within-state capture price; zero-value contribution is still zero when the full-sample energy denominator is positive. Solar state weighting clips negative readings only for generation weights; the residual-demand proxy preserves the original signed values. Thirty-eight negative residual-proxy values are arithmetic observations, not evidence of measured exports or oversupply.

## Reporting exports

FactIntervals retains all 105,120 original price intervals. IsGenerationValid encodes the main all-category quality mask; it is not a page-1 price filter. Positive energy and spot-value columns are null for invalid generation intervals. DemandGroup uses full-price-sample tercile thresholds; WindSolarGroup uses quality-retained combined-output thresholds. Both are fixed at export, not recalculated by slicers. DimDate stores AEST interval-start dates; DimPriceState contains the strict negative/zero/positive partition.

The Excel Models sheet displays probability bias in percentage points, calculated as 100 * (mean prediction minus observed share). Power BI target CSV values named Share or Rate remain fractions; format them as percentages in the report. Do not multiply a DAX percentage measure by 100 before applying percentage formatting.
