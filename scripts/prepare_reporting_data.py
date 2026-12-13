"""Prepare local Power BI inputs and compact Excel source aggregates.

These exports are Python controls for subsequent native report reconciliation;
they do not establish that DAX or Power BI refresh has been executed.
"""
from pathlib import Path
import json
import sys
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from project_config import CONFIG, PROJECT_ROOT, OUTPUT_DIR
from scripts.data_loading import load_integrated, quality_mask


def prepare():
    data = load_integrated()
    valid = quality_mask(data, 'all_categories')
    retained = data.loc[valid].copy()
    minutes = CONFIG['interval_minutes']
    price = data.assign(Month=data.IntervalStart.dt.month, Hour=data.IntervalStart.dt.hour,
                        Negative=data.RRP.lt(0).astype(int))
    def aggregate(grouping):
        frame = price.groupby(grouping).agg(
            Intervals=('RRP', 'size'), PriceSum=('RRP', 'sum'),
            NegativeIntervals=('Negative', 'sum'), DemandSum=('TOTALDEMAND', 'sum')).reset_index()
        return frame
    monthly, hourly = aggregate('Month'), aggregate('Hour')
    renewable_rows = []
    for month, frame in retained.groupby(retained.IntervalStart.dt.month):
        for technology, column in [('Wind', 'Wind_MW'), ('Solar', 'Solar_MW')]:
            energy = frame[column].clip(lower=0) * minutes / 60
            renewable_rows.append({
                'Month': int(month), 'Technology': technology, 'Intervals': len(frame),
                'PriceSum': frame.RRP.sum(), 'EnergyProxyMWh': energy.sum(),
                'SpotValueProxyAUD': (frame.RRP * energy).sum(),
                'NegativePriceEnergyProxyMWh': energy.loc[frame.RRP.lt(0)].sum()
            })
    renewable = pd.DataFrame(renewable_rows)
    states = pd.read_csv(OUTPUT_DIR / 'solar_price_states_annual.csv')
    models = pd.read_csv(OUTPUT_DIR / 'residual_demand_time_validation.csv')
    controls = pd.read_csv(OUTPUT_DIR / 'data_quality_summary.csv').iloc[0].to_dict()
    source = {
        'monthly': monthly.to_dict('records'), 'hourly': hourly.to_dict('records'),
        'renewable': renewable.to_dict('records'), 'solar_states': states.to_dict('records'),
        'models': models.to_dict('records'), 'controls': controls,
        'generation_intervals': int(valid.sum()), 'excluded_intervals': int((~valid).sum()),
        'sources': {
            'market': 'outputs/vic_price_demand_2025_clean.csv; AEMO PRICE_AND_DEMAND 2025 VIC1',
            'renewable': 'outputs/vic_energy_integrated_2025_updated.csv; mapped VIC SCADA, main quality rule',
            'model': 'outputs/residual_demand_time_validation.csv; notebook 09, retrospective classification',
            'solar': 'outputs/solar_price_states_annual.csv; notebook 08, positive-output weights'
        }
    }
    report_dir = OUTPUT_DIR / 'reporting'
    report_dir.mkdir(exist_ok=True)
    (report_dir / 'excel_summary_inputs.json').write_text(json.dumps(source, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    monthly.to_csv(report_dir / 'market_monthly_controls.csv', index=False)
    hourly.to_csv(report_dir / 'market_hourly_controls.csv', index=False)
    renewable.to_csv(report_dir / 'renewable_monthly_components.csv', index=False)

    fact = data[['IntervalStart', 'REGION', 'PERIODTYPE', 'RRP', 'TOTALDEMAND', 'Wind_MW', 'Solar_MW']].copy()
    fact['Date'] = fact.IntervalStart.dt.strftime('%Y-%m-%d')
    fact['Hour'] = fact.IntervalStart.dt.hour
    fact['IsGenerationValid'] = valid
    fact['IsNegative'] = fact.RRP.lt(0)
    fact['PriceState'] = np.select([fact.RRP.lt(0), fact.RRP.eq(0)], ['Negative', 'Zero'], default='Positive')
    demand_lower, demand_upper = fact.TOTALDEMAND.quantile([1 / 3, 2 / 3], interpolation='linear')
    fact['DemandGroup'] = pd.cut(fact.TOTALDEMAND, [-np.inf, demand_lower, demand_upper, np.inf], labels=['Low', 'Medium', 'High'])
    combined = retained.Wind_MW + retained.Solar_MW
    output_lower, output_upper = combined.quantile([1 / 3, 2 / 3], interpolation='linear')
    fact['WindSolarGroup'] = pd.Series(pd.NA, index=fact.index, dtype='string')
    fact.loc[valid, 'WindSolarGroup'] = pd.cut(combined, [-np.inf, output_lower, output_upper, np.inf], labels=['Low', 'Medium', 'High']).astype('string')
    for band in ['DemandGroup', 'WindSolarGroup']:
        fact[band + 'Order'] = fact[band].map({'Low': 1, 'Medium': 2, 'High': 3}).astype('Int64')
    for technology in ['Wind', 'Solar']:
        energy = data[technology + '_MW'].clip(lower=0) * minutes / 60
        fact[technology + 'PositiveEnergyProxyMWh'] = energy.where(valid)
        fact[technology + 'SpotValueProxyAUD'] = (energy * fact.RRP).where(valid)
    assert len(fact) == 105120 and fact.IntervalStart.is_unique
    assert int(valid.sum()) == 103761 and int(fact.IsNegative.sum()) == 25177
    assert fact.loc[~valid, 'SolarPositiveEnergyProxyMWh'].isna().all()
    folder = OUTPUT_DIR / 'powerbi'
    folder.mkdir(exist_ok=True)
    fact.to_csv(folder / 'pbi_intervals.csv', index=False)
    dates = pd.DataFrame({'Date': pd.date_range(f"{CONFIG['analysis_year']}-01-01", f"{CONFIG['analysis_year'] + 1}-01-01", freq='D', inclusive='left')})
    assert len(dates) == fact.Date.nunique()
    dates['Year'], dates['MonthNumber'] = dates.Date.dt.year, dates.Date.dt.month
    dates['MonthName'] = dates.Date.dt.strftime('%b')
    dates['YearMonth'] = dates.Date.dt.strftime('%Y-%m')
    dates['YearMonthSort'] = dates.Year * 100 + dates.MonthNumber
    dates['DayType'] = np.where(dates.Date.dt.dayofweek.ge(5), 'Weekend', 'Weekday')
    dates.to_csv(folder / 'pbi_calendar.csv', index=False, date_format='%Y-%m-%d')
    pd.DataFrame({'PriceState': ['Negative', 'Zero', 'Positive'], 'PriceStateOrder': [1, 2, 3]}).to_csv(folder / 'pbi_price_states.csv', index=False)

    targets = []
    contexts = {'All': pd.Series(True, index=fact.index),
                'January': fact.IntervalStart.dt.month.eq(1), 'June': fact.IntervalStart.dt.month.eq(6),
                'December': fact.IntervalStart.dt.month.eq(12), 'Hour 12': fact.Hour.eq(12),
                'Weekend': fact.IntervalStart.dt.dayofweek.ge(5)}
    for context, mask in contexts.items():
        frame, gen = fact.loc[mask], fact.loc[mask & valid]
        metrics = {
            'Intervals': len(frame), 'Average Price': frame.RRP.mean(),
            'Average Demand': frame.TOTALDEMAND.mean(), 'Negative Intervals': int(frame.IsNegative.sum()),
            'Negative Share': frame.IsNegative.mean(), 'Negative Hours': frame.IsNegative.sum() * minutes / 60,
            'Generation Intervals': len(gen), 'Excluded Generation Intervals': len(frame) - len(gen),
            'Generation Negative Share': gen.IsNegative.mean(), 'Matched Market Average': gen.RRP.mean()
        }
        for technology in ['Wind', 'Solar']:
            energy = gen[technology + 'PositiveEnergyProxyMWh']
            value = gen[technology + 'SpotValueProxyAUD']
            capture = value.sum() / energy.sum()
            metrics[technology + ' Capture Price'] = capture
            metrics[technology + ' Capture Rate'] = capture / gen.RRP.mean()
            metrics[technology + ' Negative Output Share'] = energy.loc[gen.IsNegative].sum() / energy.sum()
        targets += [{'Context': context, 'Measure': metric, 'ExpectedPythonValue': float(value),
                     'NativeDAXVerified': False} for metric, value in metrics.items()]
    targets = pd.DataFrame(targets)
    targets.to_csv(report_dir / 'powerbi_reconciliation_targets.csv', index=False)
    captures = pd.read_csv(OUTPUT_DIR / 'renewable_capture_price_annual.csv').set_index('Technology')
    for technology, label in [('Wind', 'Wind'), ('Solar', 'Utility-scale solar')]:
        expected = targets.loc[targets.Context.eq('All') & targets.Measure.eq(technology + ' Capture Price'), 'ExpectedPythonValue'].iloc[0]
        assert np.isclose(expected, captures.loc[label, 'CapturePrice'], rtol=0, atol=1e-10)
    saved = pd.read_csv(folder / 'pbi_intervals.csv')
    assert len(saved) == 105120 and saved.IsGenerationValid.sum() == 103761
    assert saved.IsNegative.sum() == 25177
    meta = {
        'python_export_status': 'passed', 'native_powerbi_refresh_verified': False,
        'fact_rows': len(fact), 'retained_generation_rows': int(valid.sum()),
        'date_rows': len(dates), 'price_state_rows': 3,
        'full_price_demand_thresholds': [float(demand_lower), float(demand_upper)],
        'retained_wind_solar_thresholds': [float(output_lower), float(output_upper)],
        'group_policy': 'Fixed reviewed full-year thresholds; slicers do not recompute cutoffs',
        'sample_policy': 'One full-year fact table; renewable measures explicitly require IsGenerationValid',
        'limits': 'Energy/value proxies; native DAX, report slicers and visual reconciliation still require Power BI Desktop'
    }
    (report_dir / 'reporting_export_checks.json').write_text(json.dumps(meta, indent=2) + '\n', encoding='utf-8')
    print('Prepared Excel aggregates and local Power BI tables; native Power BI verification remains pending.')
    return source


if __name__ == '__main__':
    prepare()
