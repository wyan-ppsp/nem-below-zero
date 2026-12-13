# SQL Reconciliation

Reconciliation date: 2 December 2026. Documentation updated: 3 December 2026.

## SSMS execution evidence

SQL 01 was executed twice in SSMS. The first-run result image records 105,120 rows, 12 source files, 25,177 negative intervals, zero duplicate groups and zero irregular gaps. The same controls were confirmed after the second complete run. SQL 02's displayed key controls were also confirmed in SSMS.

SQL 03 and SQL 04 results were exported to `outputs/sql_03_event_summary.csv` and `outputs/sql_04_demand_groups.csv`. Both original exports lack headers and are preserved byte-for-byte. Separate `*_normalized.csv` files add headers from the expected result schema.

## Results

SQL 03 reports 1,862 events, 25,177 negative intervals, 2,098.08 negative hours, 67.61 minutes mean duration, and minimum/maximum durations of 5/2,545 minutes. All six values agree with Python event reconstruction at the exported precision.

SQL 04 assigns 35,040 observations to each demand group. Low/Medium/High negative counts are 18,476 / 5,542 / 1,159, with shares of 52.73% / 15.82% / 3.31%. Counts, extrema and means reconcile to Python at the exported numerical precision (up to 1e-6 for means).

## Threshold precision

Exported thresholds are 4,344.09263 and 5,251.96686 MW. Python's exact one-third/two-third linear quantiles are 4,344.093333333333 and 5,251.976666666664 MW. The exports match percentile inputs 0.333333 and 0.666666 to five decimals, suggesting percentile-input precision. The executed expression was not captured, so this explanation remains an inference.

Both threshold pairs produce identical Low/Medium/High assignments for all 105,120 rows. Group summaries and reported conclusions are unchanged. The recorded status is `passed_with_threshold_precision_note`.

## Reproduction and evidence scope

Run `python scripts/verify_sql_exports.py` after restoring the local clean price CSV and the two SSMS exports. It writes `outputs/sql_export_verification.json`, including hashes and schema details, and the normalized exports. The baseline is [sql_reconciliation_baseline.json](sql_reconciliation_baseline.json).

The verification script does not connect to SQL Server. It checks exported results against Python recomputation; SSMS execution evidence consists of the first-run result image and repeat-run/displayed-control confirmations. The exact executed SQL text and server primary-key metadata were not separately captured. Earlier saved outputs retain the evidence status recorded when they were generated.

For checks outside SQL, see [Reconciliation and External Cross-Check](RECONCILIATION.md#verification-boundaries).
