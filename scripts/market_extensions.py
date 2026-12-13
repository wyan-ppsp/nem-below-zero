"""Descriptive solar value decomposition and residual-demand proxy comparisons.

All outputs use the configured quality-retained observations. Realised inputs
make model comparisons retrospective, not operational forecasts or causal tests.
"""
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from project_config import CONFIG, OUTPUT_DIR
from scripts.data_loading import load_quality_filtered
from scripts.model_validation import fit_and_score


STATES = ['Negative', 'Zero', 'Positive']


def _divide(numerator, denominator):
    return float(numerator / denominator) if denominator else np.nan


def solar_price_states():
    """Partition positive-output-weighted solar energy/value by realised price."""
    data = load_quality_filtered()
    minutes = CONFIG['interval_minutes']
    data['PriceState'] = pd.Categorical(np.select(
        [data.RRP.lt(0), data.RRP.eq(0)], ['Negative', 'Zero'], default='Positive'),
        categories=STATES, ordered=True)
    data['PositiveSolarMW'] = data.Solar_MW.clip(lower=0)
    data['SolarEnergyProxyMWh'] = data.PositiveSolarMW * minutes / 60
    data['SolarSpotValueProxyAUD'] = data.RRP * data.SolarEnergyProxyMWh
    data['Month'] = data.IntervalStart.dt.month

    def summarize(frame, month=None):
        total_energy = frame.SolarEnergyProxyMWh.sum()
        assert total_energy > 0
        rows = []
        for state in STATES:
            part = frame.loc[frame.PriceState.eq(state)]
            energy = part.SolarEnergyProxyMWh.sum()
            value = part.SolarSpotValueProxyAUD.sum()
            row = {
                'PriceState': state, 'Intervals': len(part),
                'IntervalPercent': 100 * len(part) / len(frame),
                'PositiveOutputIntervals': int(part.PositiveSolarMW.gt(0).sum()),
                'SolarEnergyProxyMWh': energy,
                'SolarEnergyProxyPercent': 100 * energy / total_energy,
                'SolarSpotValueProxyAUD': value,
                'CapturePriceWithinState': _divide(value, energy),
                'CapturePriceContribution': value / total_energy
            }
            if month is not None:
                row = {'Month': int(month), **row}
            rows.append(row)
        result = pd.DataFrame(rows)
        assert result.Intervals.sum() == len(frame)
        assert np.isclose(result.SolarEnergyProxyPercent.sum(), 100)
        assert np.isclose(result.SolarSpotValueProxyAUD.sum(), frame.SolarSpotValueProxyAUD.sum())
        assert np.isclose(result.CapturePriceContribution.sum(), frame.SolarSpotValueProxyAUD.sum() / total_energy)
        assert result.loc[result.PriceState.eq('Zero'), 'SolarSpotValueProxyAUD'].eq(0).all()
        assert result.loc[result.PriceState.eq('Negative'), 'SolarSpotValueProxyAUD'].le(0).all()
        return result

    annual = summarize(data)
    monthly = pd.concat([summarize(frame, month) for month, frame in data.groupby('Month')], ignore_index=True)
    previous = pd.read_csv(OUTPUT_DIR / 'renewable_capture_price_annual.csv').set_index('Technology')
    expected = previous.loc['Utility-scale solar']
    capture = annual.CapturePriceContribution.sum()
    negative_energy_share = annual.loc[annual.PriceState.eq('Negative'), 'SolarEnergyProxyPercent'].iloc[0]
    assert len(data) == int(expected.Intervals)
    assert np.isclose(capture, expected.CapturePrice, rtol=0, atol=1e-10)
    assert np.isclose(negative_energy_share, expected.NegativePriceOutputPercent, rtol=0, atol=1e-10)
    prior_monthly = pd.read_csv(OUTPUT_DIR / 'renewable_capture_price_monthly.csv')
    for month, part in monthly.groupby('Month'):
        expected_month = prior_monthly.loc[prior_monthly.Month.eq(month) & prior_monthly.Technology.eq('Utility-scale solar')].iloc[0]
        assert np.isclose(part.CapturePriceContribution.sum(), expected_month.CapturePrice, rtol=0, atol=1e-10)
    annual.to_csv(OUTPUT_DIR / 'solar_price_states_annual.csv', index=False)
    monthly.to_csv(OUTPUT_DIR / 'solar_price_states_monthly.csv', index=False)
    checks = {
        'status': 'passed', 'quality_mode': data.attrs['quality_mode'],
        'retained_intervals': len(data), 'interval_minutes': minutes,
        'positive_solar_energy_proxy_mwh': float(data.SolarEnergyProxyMWh.sum()),
        'capture_price': float(capture), 'negative_price_energy_proxy_percent': float(negative_energy_share),
        'monthly_capture_reconciliation': True, 'zero_price_spot_value_is_zero': True,
        'weights': 'Positive Solar_MW times interval_minutes/60; original signed readings unchanged',
        'limits': 'SCADA energy and uncontracted spot-value proxies, not metered energy or realised profit'
    }
    (OUTPUT_DIR / 'solar_price_state_checks.json').write_text(json.dumps(checks, indent=2) + '\n', encoding='utf-8')
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    colors = ['#bb4b47', '#b4b8bd', '#327e9d']
    axes[0].bar(STATES, annual.SolarEnergyProxyPercent, color=colors)
    axes[0].set_ylabel('Share of positive solar energy proxy (%)')
    axes[0].set_title('Output by realised price state')
    axes[1].bar(STATES, annual.CapturePriceContribution, color=colors)
    axes[1].axhline(0, color='black', linewidth=.8)
    axes[1].set_ylabel('Contribution to total capture price (AUD/MWh)')
    axes[1].set_title(f'Contributions sum to {capture:.2f} AUD/MWh')
    fig.suptitle(f"VIC {CONFIG['analysis_year']}: Utility-scale solar, quality-retained sample")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / 'solar_price_states.png', dpi=160)
    plt.show()
    print('Solar price-state decomposition (energy and value proxies):')
    print(annual.round(4).to_string(index=False))
    print('\nMonthly decomposition:')
    print(monthly.round(4).to_string(index=False))
    print('\nCapture-price and energy-share reconciliation passed. Saved to outputs/.')
    return annual, monthly, checks


def residual_demand_comparison():
    """Compare demand and a signed demand-minus-wind-minus-solar proxy."""
    data = load_quality_filtered()
    data['ResidualDemandProxyMW'] = data.TOTALDEMAND - data.Wind_MW - data.Solar_MW
    assert np.isfinite(data.ResidualDemandProxyMW).all()
    data['Hour'] = data.IntervalStart.dt.hour
    data['Month'] = data.IntervalStart.dt.month
    data['MonthSin'] = np.sin(2 * np.pi * (data.Month - 1) / 12)
    data['MonthCos'] = np.cos(2 * np.pi * (data.Month - 1) / 12)
    data['IsWeekend'] = data.IntervalStart.dt.dayofweek.ge(5).astype(int)
    data['IsNegative'] = data.RRP.lt(0).astype(int)
    summaries, groups = [], []
    for variable in ['TOTALDEMAND', 'ResidualDemandProxyMW']:
        values = data[variable]
        lower, upper = values.quantile([1 / 3, 2 / 3], interpolation='linear')
        labels = pd.cut(values, [-np.inf, lower, upper, np.inf], labels=['Low', 'Medium', 'High'], right=True)
        part = data.assign(Group=labels).groupby('Group', observed=True).agg(
            Intervals=('RRP', 'size'), MinimumMW=(variable, 'min'),
            MaximumMW=(variable, 'max'), MeanMW=(variable, 'mean'),
            AveragePrice=('RRP', 'mean'), NegativeIntervals=('IsNegative', 'sum'))
        part['NegativePercent'] = 100 * part.NegativeIntervals / part.Intervals
        part.insert(0, 'Variable', variable)
        part['LowerThresholdMW'], part['UpperThresholdMW'] = lower, upper
        groups.append(part.reset_index())
        summaries.append({
            'Variable': variable, 'Intervals': len(data), 'MinimumMW': values.min(),
            'MedianMW': values.median(), 'MaximumMW': values.max(), 'MeanMW': values.mean(),
            'BelowZeroIntervals': int(values.lt(0).sum()),
            'SpearmanWithPrice': values.corr(data.RRP, method='spearman')
        })
        assert part.Intervals.sum() == len(data)
        assert part.NegativeIntervals.sum() == data.IsNegative.sum()
    summary = pd.DataFrame(summaries)
    group_results = pd.concat(groups, ignore_index=True)

    calendar = ['MonthSin', 'MonthCos', 'IsWeekend']
    features = {
        'Demand + calendar': ['TOTALDEMAND'] + calendar,
        'Residual proxy + calendar': ['ResidualDemandProxyMW'] + calendar,
        'Demand + wind + solar + calendar': ['TOTALDEMAND', 'Wind_MW', 'Solar_MW'] + calendar
    }
    records = []
    year = CONFIG['analysis_year']
    for quarter in [2, 3, 4]:
        start = pd.Timestamp(year=year, month=3 * quarter - 2, day=1)
        end = start + pd.offsets.QuarterBegin(startingMonth=1)
        train = data.loc[data.IntervalStart.lt(start)].copy()
        evaluation = data.loc[data.IntervalStart.ge(start) & data.IntervalStart.lt(end)].copy()
        for name, columns in features.items():
            records.append(fit_and_score(train, evaluation, columns, name, f'Q{quarter}'))
    scores = pd.DataFrame(records)
    previous = pd.read_csv(OUTPUT_DIR / 'negative_price_time_validation.csv')
    for new_name, old_name in [('Demand + calendar', 'Baseline'),
                               ('Demand + wind + solar + calendar', 'With renewables')]:
        new = scores.loc[scores.Model.eq(new_name)].set_index('EvaluationQuarter')
        old = previous.loc[previous.Model.eq(old_name)].set_index('EvaluationQuarter')
        assert new.index.equals(old.index)
        assert new.TrainingRows.eq(old.TrainingRows).all()
        assert new.EvaluationRows.eq(old.EvaluationRows).all()
        for metric in ['ROC_AUC', 'AveragePrecision', 'BrierScore']:
            assert np.allclose(new[metric], old[metric], rtol=0, atol=1e-10)
    comparisons = []
    for quarter, part in scores.groupby('EvaluationQuarter'):
        part = part.set_index('Model')
        base = part.loc['Demand + calendar']
        for name in ['Residual proxy + calendar', 'Demand + wind + solar + calendar']:
            new = part.loc[name]
            comparisons.append({
                'EvaluationQuarter': quarter, 'Model': name,
                'AUCChangeFromDemand': new.ROC_AUC - base.ROC_AUC,
                'APChangeFromDemand': new.AveragePrecision - base.AveragePrecision,
                'BrierReductionFromDemand': base.BrierScore - new.BrierScore
            })
    gains = pd.DataFrame(comparisons)
    summary.to_csv(OUTPUT_DIR / 'residual_demand_summary.csv', index=False)
    group_results.to_csv(OUTPUT_DIR / 'residual_demand_groups.csv', index=False)
    scores.to_csv(OUTPUT_DIR / 'residual_demand_time_validation.csv', index=False)
    gains.to_csv(OUTPUT_DIR / 'residual_demand_model_comparisons.csv', index=False)
    checks = {
        'status': 'passed', 'quality_mode': data.attrs['quality_mode'],
        'retained_intervals': len(data),
        'formula': 'TOTALDEMAND - Wind_MW - Solar_MW (signed observed values)',
        'existing_baseline_and_renewables_metrics_match': True,
        'evaluation_quarters': ['Q2', 'Q3', 'Q4'], 'calendar_inputs': 'one-hot hour, month sine/cosine, weekend',
        'terciles': 'Separate full-retained-sample linear quantiles; descriptive only, not evaluation features',
        'limits': 'Bookkeeping proxy, not physical residual load, dispatch, causal effect or advance forecast'
    }
    (OUTPUT_DIR / 'residual_demand_checks.json').write_text(json.dumps(checks, indent=2) + '\n', encoding='utf-8')
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    group_results.pivot(index='Group', columns='Variable', values='NegativePercent').reindex(['Low', 'Medium', 'High']).rename(
        columns={'TOTALDEMAND': 'Demand', 'ResidualDemandProxyMW': 'Residual proxy'}).plot.bar(ax=axes[0], rot=0)
    axes[0].set_xlabel('Separate within-variable terciles')
    axes[0].set_ylabel('Negative-price intervals (%)')
    axes[0].set_title('Exploratory full-sample groups')
    scores.pivot(index='EvaluationQuarter', columns='Model', values='ROC_AUC').plot(marker='o', ax=axes[1])
    axes[1].set_ylabel('ROC-AUC')
    axes[1].set_xlabel('Retrospective evaluation quarter')
    axes[1].set_title('Same training and evaluation rows')
    axes[1].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / 'residual_demand_comparison.png', dpi=160)
    plt.show()
    print('Separate full-sample demand and residual-proxy groups:')
    print(group_results.round(4).to_string(index=False))
    print('\nTime-window comparison (shared one-hot hour and calendar inputs):')
    print(scores.round(4).to_string(index=False))
    print('\nChanges relative to demand + calendar:')
    print(gains.round(4).to_string(index=False))
    print('\nExisting-model regression checks passed. Saved to outputs/.')
    return summary, group_results, scores, gains, checks
