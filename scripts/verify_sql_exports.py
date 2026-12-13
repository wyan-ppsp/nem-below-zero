"""Reconcile SSMS 03/04 result exports against the clean price CSV.

This reads files only; it does not connect to SQL Server. Raw SSMS exports
remain unchanged. Headerless column order is defined by the current SQL files.
"""
from pathlib import Path
import csv
import hashlib
import json
import sys
from datetime import datetime, timezone
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from project_config import PROJECT_ROOT, OUTPUT_DIR

EVENT_COLUMNS = ['TotalEvents', 'TotalNegativeIntervals', 'TotalNegativeHours',
                 'AverageDurationMinutes', 'ShortestDurationMinutes', 'LongestDurationMinutes']
DEMAND_COLUMNS = ['DemandGroup', 'TotalIntervals', 'LowerThresholdMW', 'UpperThresholdMW',
                  'MinimumDemandMW', 'MaximumDemandMW', 'AverageDemandMW', 'AveragePrice',
                  'NegativeIntervals', 'NegativePercent']


def read_export(path, columns):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.reader(stream))
    assert rows and all(len(row) == len(columns) for row in rows), path.name
    if rows[0] == columns:
        rows = rows[1:]
    frame = pd.DataFrame(rows, columns=columns)
    for column in columns:
        if column != 'DemandGroup':
            frame[column] = pd.to_numeric(frame[column], errors='raise')
    return frame


def main():
    events_path = OUTPUT_DIR / 'sql_03_event_summary.csv'
    groups_path = OUTPUT_DIR / 'sql_04_demand_groups.csv'
    events = read_export(events_path, EVENT_COLUMNS)
    groups = read_export(groups_path, DEMAND_COLUMNS)
    assert len(events) == 1
    assert groups.DemandGroup.tolist() == ['Low', 'Medium', 'High']
    prices = pd.read_csv(OUTPUT_DIR / 'vic_price_demand_2025_clean.csv', parse_dates=['IntervalStart'])
    prices = prices.sort_values('IntervalStart').reset_index(drop=True)
    assert not prices.IntervalStart.duplicated().any()
    assert prices.IntervalStart.diff().dropna().eq(pd.Timedelta(minutes=5)).all()
    negative = prices.RRP.lt(0)
    event_id = (negative & ~negative.shift(fill_value=False)).cumsum()
    counts = prices.loc[negative].groupby(event_id[negative]).size()
    durations = counts * 5
    expected_events = [len(counts), int(counts.sum()), durations.sum()/60,
                       durations.mean(), durations.min(), durations.max()]
    assert np.allclose(events.iloc[0].to_numpy(dtype=float), expected_events, rtol=0, atol=.0050001)
    lower, upper = prices.TOTALDEMAND.quantile([1/3, 2/3], interpolation='linear')
    labels = pd.cut(prices.TOTALDEMAND, [-np.inf, lower, upper, np.inf],
                    labels=['Low', 'Medium', 'High'], right=True)
    assert groups.LowerThresholdMW.nunique() == groups.UpperThresholdMW.nunique() == 1
    exported_lower = float(groups.LowerThresholdMW.iloc[0])
    exported_upper = float(groups.UpperThresholdMW.iloc[0])
    exported_labels = pd.cut(prices.TOTALDEMAND, [-np.inf, exported_lower, exported_upper, np.inf],
                             labels=['Low', 'Medium', 'High'], right=True)
    assert labels.equals(exported_labels), 'Threshold precision changes group membership.'
    approximate = prices.TOTALDEMAND.quantile([.333333, .666666])
    assert np.allclose([exported_lower, exported_upper], approximate, rtol=0, atol=.0000051)
    for row in groups.itertuples(index=False):
        part = prices.loc[labels.eq(row.DemandGroup)]
        expected = [len(part), exported_lower, exported_upper, part.TOTALDEMAND.min(), part.TOTALDEMAND.max(),
                    part.TOTALDEMAND.mean(), part.RRP.mean(), part.RRP.lt(0).sum(),
                    100*part.RRP.lt(0).mean()]
        actual = [getattr(row, col) for col in DEMAND_COLUMNS[1:]]
        tolerance = [0, 0, 0, .0000051, .0000051, .00000101, .00000101, 0, .0050001]
        assert all(abs(float(a)-float(b)) <= tol for a,b,tol in zip(actual,expected,tolerance)), row
    events.to_csv(OUTPUT_DIR / 'sql_03_event_summary_normalized.csv', index=False)
    groups.to_csv(OUTPUT_DIR / 'sql_04_demand_groups_normalized.csv', index=False)
    evidence = []
    for path in [events_path, groups_path]:
        evidence.append({'path': path.relative_to(PROJECT_ROOT).as_posix(),
                         'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                         'size_bytes': path.stat().st_size})
    result = {'status': 'passed_with_threshold_precision_note', 'verified_at_utc': datetime.now(timezone.utc).isoformat(),
              'method': 'Python recomputation versus fresh SSMS result exports',
              'checks': ['SQL 03: all six annual event-summary values',
                         'SQL 04: counts, extrema, means and negative shares across all three groups',
                         'SQL 04: exported and exact-tercile thresholds produce identical membership for every price row'],
              'threshold_comparison': {
                  'exported_mw': [exported_lower, exported_upper],
                  'python_exact_terciles_mw': [float(lower), float(upper)],
                  'all_105120_group_labels_identical': True,
                  'interpretation': 'Export thresholds match quantiles at 0.333333 and 0.666666 to five decimals. Percentile-input precision is a possible explanation; the exact executed expression was not captured. Both pairs yield identical group assignments.'},
              'source_exports': evidence,
              'sql_server_connected_by_verifier': False,
              'limits': ['SQL 01 repeat-run and SQL 02 controls are supported by the first-run result image and SSMS confirmations; CSV exports cover SQL 03/04.',
                         'The verification script checks result exports and does not connect to SQL Server or inspect server objects.']}
    (OUTPUT_DIR / 'sql_export_verification.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
