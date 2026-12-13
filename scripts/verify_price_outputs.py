"""Verify saved VIC price and model outputs without changing source data."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from project_config import PROJECT_ROOT, DATA_DIR, OUTPUT_DIR
from scripts.data_loading import quality_mask

import numpy as np
import pandas as pd


def binary_metrics(y, score):
    y = np.asarray(y, dtype=int)
    score = np.asarray(score, dtype=float)
    positives = int(y.sum())
    negatives = len(y) - positives
    assert positives and negatives
    ranks = pd.Series(score).rank(method='average').to_numpy()
    auc = (ranks[y == 1].sum() - positives * (positives + 1) / 2) / (positives * negatives)
    grouped = pd.DataFrame({'score': score, 'positive': y}).groupby('score').positive.agg(['sum', 'size']).sort_index(ascending=False)
    precision = grouped['sum'].cumsum() / grouped['size'].cumsum()
    ap = (precision * grouped['sum'] / positives).sum()
    return {'ROC_AUC': float(auc), 'AveragePrecision': float(ap), 'BrierScore': float(np.mean((score - y) ** 2))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project-root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--output-dir', type=Path, default=None)
    parser.add_argument('--data-dir', type=Path, default=DATA_DIR)
    args = parser.parse_args()
    root = args.project_root.resolve()
    destination = (args.output_dir or root / 'outputs').resolve()
    destination.mkdir(parents=True, exist_ok=True)
    files = sorted(args.data_dir.glob('PRICE_AND_DEMAND_2025??_VIC1.csv'))
    assert len(files) == 12, f'Expected 12 source files, found {len(files)}'
    raw = pd.concat([pd.read_csv(f).assign(SourceFile=f.name) for f in files], ignore_index=True)
    raw['SETTLEMENTDATE'] = pd.to_datetime(raw['SETTLEMENTDATE'])
    raw['IntervalStart'] = raw['SETTLEMENTDATE'] - pd.Timedelta(minutes=5)
    keys = ['REGION', 'SETTLEMENTDATE', 'PERIODTYPE']
    raw = raw.sort_values(keys).reset_index(drop=True)
    assert len(raw) == 105120
    assert set(raw.REGION) == {'VIC1'}
    assert set(raw.PERIODTYPE.str.strip()) == {'TRADE'}
    assert not raw.duplicated(keys).any()
    assert not raw.isna().any().any()
    assert raw.IntervalStart.diff().iloc[1:].eq(pd.Timedelta(minutes=5)).all()
    assert raw.IntervalStart.iloc[0] == pd.Timestamp('2025-01-01')
    assert raw.IntervalStart.iloc[-1] == pd.Timestamp('2025-12-31 23:55:00')
    clean = pd.read_csv(root / 'outputs/vic_price_demand_2025_clean.csv', parse_dates=['SETTLEMENTDATE', 'IntervalStart']).sort_values(keys).reset_index(drop=True)
    assert len(raw) == len(clean)
    for column in ['REGION', 'SETTLEMENTDATE', 'PERIODTYPE', 'SourceFile', 'IntervalStart']:
        pd.testing.assert_series_equal(raw[column], clean[column], check_dtype=False)
    for column in ['RRP', 'TOTALDEMAND']:
        np.testing.assert_array_equal(raw[column], clean[column])
    negative = raw.RRP.lt(0)
    starts = negative & ~negative.shift(fill_value=False)
    raw['EventID'] = starts.cumsum()
    events = raw.loc[negative].groupby('EventID').agg(EventStart=('IntervalStart', 'min'), LastIntervalStart=('IntervalStart', 'max'), NegativeIntervals=('RRP', 'size'), MinimumPrice=('RRP', 'min'), AveragePrice=('RRP', 'mean'))
    events['EventEnd'] = events.LastIntervalStart + pd.Timedelta(minutes=5)
    events['DurationMinutes'] = events.NegativeIntervals * 5
    events = events.sort_values('DurationMinutes', ascending=False)
    assert int(negative.sum()) == 25177
    assert len(events) == 1862
    assert int(events.iloc[0].DurationMinutes) == 2545
    longest = events.iloc[0]
    event_rows = raw.loc[raw.IntervalStart.ge(longest.EventStart) & raw.IntervalStart.lt(longest.EventEnd)]
    assert len(event_rows) == 509 and event_rows.RRP.lt(0).all()
    assert raw.loc[raw.IntervalStart.eq(longest.EventStart - pd.Timedelta(minutes=5)), 'RRP'].iloc[0] == 0
    assert raw.loc[raw.IntervalStart.eq(longest.EventEnd), 'RRP'].iloc[0] == 0
    quarters = []
    for quarter, group in raw.groupby(raw.IntervalStart.dt.quarter):
        quarters.append({'Quarter': int(quarter), 'Intervals': len(group), 'AveragePrice': group.RRP.mean(), 'StrictNegativePercent': group.RRP.lt(0).mean() * 100, 'NonPositivePercent': group.RRP.le(0).mean() * 100})
    pd.DataFrame(quarters).to_csv(destination / 'quarterly_price_crosscheck.csv', index=False)
    events.head(10).to_csv(destination / 'longest_negative_events.csv')
    event_rows[['REGION', 'SETTLEMENTDATE', 'IntervalStart', 'RRP', 'SourceFile']].to_csv(destination / 'longest_event_intervals.csv', index=False)
    integrated = pd.read_csv(root / 'outputs/vic_energy_integrated_2025_updated.csv', parse_dates=['IntervalStart'])
    quality_ok = quality_mask(integrated, mode='all_categories')
    retained = integrated.loc[quality_ok].sort_values('IntervalStart')
    assert len(retained) == 103761
    train = retained.loc[retained.IntervalStart.lt('2025-10-01')]
    evaluation = retained.loc[retained.IntervalStart.ge('2025-10-01')]
    scores = pd.read_csv(root / 'outputs/negative_price_model_evaluation_scores.csv', parse_dates=['IntervalStart']).sort_values('IntervalStart').reset_index(drop=True)
    assert len(train) == 77800 and len(evaluation) == len(scores) == 25961
    for column in ['IntervalStart', 'RRP', 'TOTALDEMAND', 'Wind_MW', 'Solar_MW']:
        pd.testing.assert_series_equal(evaluation[column].reset_index(drop=True), scores[column], check_dtype=False, check_exact=True)
    np.testing.assert_array_equal(scores.IsNegative, scores.RRP.lt(0).astype(int))
    probabilities = {'Baseline': scores.BaselineScore, 'With renewables': scores.RenewablesScore, 'Constant reference': np.full(len(scores), train.RRP.lt(0).mean())}
    saved = pd.read_csv(root / 'outputs/negative_price_model_metrics.csv').set_index('Model')
    computed = {}
    for model, probability in probabilities.items():
        assert np.isfinite(probability).all() and np.logical_and(probability >= 0, probability <= 1).all()
        computed[model] = binary_metrics(scores.IsNegative, probability)
        for metric, value in computed[model].items():
            assert np.isclose(value, saved.loc[model, metric], rtol=0, atol=1e-10), (model, metric)
    saved_monthly = pd.read_csv(root / 'outputs/negative_price_model_monthly_metrics.csv').set_index(['Month', 'Model'])
    for month, group in scores.groupby(scores.IntervalStart.dt.month):
        for model, column in [('Baseline', 'BaselineScore'), ('With renewables', 'RenewablesScore')]:
            expected = saved_monthly.loc[(month, model)]
            assert len(group) == expected.Rows
            assert np.isclose(group.IsNegative.mean(), expected.NegativeShare, atol=1e-12)
            for metric, value in binary_metrics(group.IsNegative, group[column]).items():
                assert np.isclose(value, expected[metric], rtol=0, atol=1e-10)
    report = {'status': 'passed', 'source_files': len(files), 'regions': sorted(raw.REGION.unique()), 'rows': len(raw), 'raw_clean_prices_equal': True, 'raw_clean_demand_equal': True, 'negative_intervals': int(negative.sum()), 'negative_share': float(negative.mean()), 'zero_intervals': int(raw.RRP.eq(0).sum()), 'events': len(events), 'longest_event_start': str(longest.EventStart), 'longest_event_end_exclusive': str(longest.EventEnd), 'longest_event_minutes': int(longest.DurationMinutes), 'retained_generation_rows': len(retained), 'training_rows': len(train), 'evaluation_rows': len(evaluation), 'training_negative_share': float(train.RRP.lt(0).mean()), 'evaluation_negative_share': float(scores.IsNegative.mean()), 'model_metrics_recomputed_from_saved_scores': computed, 'monthly_metrics_match': True, 'model_retrained_in_this_check': False, 'fresh_official_csv_comparison_completed': False}
    report.update({
        'longest_event_intervals_all_negative': True,
        'longest_event_preceding_price': 0.0,
        'longest_event_following_price': 0.0,
        'sql_rerun_verified': False
    })
    (destination / 'price_verification.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
