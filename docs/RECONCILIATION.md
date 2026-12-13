# Reconciliation and External Cross-Check

Verification dates: 30 November-3 December 2026; SSMS reconciliation dated 2 December.

## Local price-data verification

The exported price and demand CSV contained 105,120 records. Its column names and order matched the cleaned Python DataFrame.

Source: scripts/verify_price_outputs.py.

The script reread the 12 local original monthly CSVs and compared their values with the cleaned annual export after sorting by region, settlement timestamp and period type. All rows are VIC1 / TRADE. Prices and demand agree exactly. The script also checks source filenames, timestamps, missing values, duplicate keys, interval continuity and annual boundaries.

| Metric | Recomputed result |
|---|---:|
| Source files | 12 |
| Intervals | 105,120 |
| Strictly negative intervals | 25,177 |
| Strictly negative share | 23.950723% |
| Exactly-zero intervals | 1,854 |
| Negative-price events | 1,862 |
| Longest event | 509 intervals / 2,545 minutes |

The longest event runs from 24 December 2025 at 23:50 to 26 December at 18:15 (exclusive endpoint), in AEST. Every included interval has RRP < 0, and the immediately preceding and following intervals are both priced at zero. The count, negative-price condition and both zero-price boundary checks are recorded in outputs/price_verification.json. The local verification script can regenerate all 509 interval rows in outputs/longest_event_intervals.csv; that interval-level export is excluded from the public package.

## Quarterly frequency comparison

The project's strict-negative indicator excludes zero prices. AEMO's relevant QED frequency series includes negative or zero prices. Keep both definitions.

| Quarter | Local RRP < 0 | Local RRP <= 0 | AEMO report value |
|---|---:|---:|---|
| Q1 2025 | 23.8696% | 25.1852% | 25.2% |
| Q2 2025 | 12.4313% | 13.6065% | Exact regional value not transcribed in this review |
| Q3 2025 | 18.7160% | 20.7767% | Exact regional value not transcribed in this review |
| Q4 2025 | 40.6590% | 43.1461% | 43.1% |

The Q1 and Q4 non-positive shares match the published values to the displayed one-decimal precision. The quarterly comparison supports the frequency results; it does not directly verify the number or duration of continuous events.

Sources reviewed:

- [AEMO QED Q1 2025, section 2.2.3, printed page 19](https://www.aemo.com.au/-/media/files/major-publications/qed/2025/qed-q1-2025.pdf)
- [AEMO QED Q2 2025, section 2.2.3, printed page 20](https://www.aemo.com.au/-/media/files/major-publications/qed/2025/qed-q2-2025.pdf)
- [AEMO QED Q3 2025, section 2.2.3, printed page 16](https://www.aemo.com.au/-/media/files/major-publications/qed/2025/qed-q3-2025.pdf)
- [AEMO QED Q4 2025, section 2.2.3, printed page 17](https://www.aemo.com.au/-/media/files/major-publications/qed/2025/qed-q4-2025.pdf)
- [AEMO aggregated price and demand source information](https://www.aemo.com.au/energy-systems/electricity/national-electricity-market-nem/data-nem/aggregated-data)

Q2 and Q3 reports provide context; exact VIC frequency values were not transcribed from their chart workbooks. See [verification boundaries](#verification-boundaries).

## Model-export verification

The saved evaluation rows match the quality-filtered integrated dataset exactly for timestamps, RRP, demand, wind and solar. Labels equal RRP < 0. All overall ROC-AUC, average-precision and Brier metrics, including the constant reference, were recomputed from saved scores and agree within 1e-10. The two fitted models' monthly metrics also agree with the exported tables. Training rows: 77,800. Evaluation rows: 25,961.

This check recomputes metrics from saved scores. SSMS exports are checked separately; see [SQL reconciliation](SQL_RECONCILIATION.md).

## Verification boundaries

- `verify_price_outputs.py` compares the original local monthly CSVs with the clean export and recomputes saved-score metrics. It does not download a fresh official CSV snapshot or retrain the models.
- Q1/Q4 QED frequency comparisons are aggregate checks at displayed precision; exact Q2/Q3 frequency matches and independent event-boundary confirmation remain unverified.
- A matched-period annual wind-and-solar energy reconciliation remains incomplete. The completed Q2 wind comparison and source definitions are documented in [DATA_QUALITY.md](DATA_QUALITY.md).
- The main Python notebooks have saved execution outputs, and both verification scripts passed on an extracted release copy after the excluded local CSV inputs were restored. A clean-environment installation was not tested.
- Power BI headline-card checks are described in [README.md](../README.md#explore-the-project). Comprehensive native filter-case checks remain incomplete. Excel formula, saved-value and chart-binding checks passed; execution in the native Excel application was not tested.
- SQL execution evidence and the export verifier's scope are documented once in [SQL reconciliation](SQL_RECONCILIATION.md#reproduction-and-evidence-scope).

Machine-readable price and saved-score results are in `outputs/price_verification.json`; headline and regression assertions are in `outputs/findings_verification.json`.

## Refreshed SSMS evidence

SQL 01 completed twice with 105,120 rows and no duplicate/gap issues; SQL 02 key controls were confirmed in SSMS. Fresh SQL 03/04 exports reconcile to Python at exported precision. Both threshold pairs produce identical demand-group assignments for all 105,120 observations.

See [SQL reconciliation](SQL_RECONCILIATION.md) for the execution evidence and threshold-precision analysis, and `outputs/sql_export_verification.json` for the machine-readable comparison.
