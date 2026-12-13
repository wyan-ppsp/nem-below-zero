"""Assert the numerical statements reported in FINDINGS.md against saved outputs.

This verifies Python outputs and recorded SQL baseline consistency. It does not
execute SQL Server, validate a Power BI report or resolve unknown DUID identities.
"""
from pathlib import Path
import json,sys
import numpy as np
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from project_config import PROJECT_ROOT,OUTPUT_DIR,CONFIG
from scripts.data_loading import load_integrated,quality_mask


def verify():
    checks=[]
    def passed(name): checks.append({'check':name,'status':'passed'})
    def near(actual,expected,tolerance=1e-6):
        assert abs(float(actual)-float(expected)) <= tolerance,(actual,expected,tolerance)
    prices=pd.read_csv(OUTPUT_DIR/'vic_price_demand_2025_clean.csv',parse_dates=['IntervalStart'])
    assert len(prices)==105120
    assert prices.SourceFile.nunique()==12
    assert prices.RRP.lt(0).sum()==25177
    assert not prices.duplicated(['REGION','PERIODTYPE','SETTLEMENTDATE']).any()
    assert prices.IntervalStart.sort_values().diff().dropna().eq(pd.Timedelta(minutes=5)).all()
    near(prices.RRP.mean(),77.88594568112633)
    near(100*prices.RRP.lt(0).mean(),23.95072298325723)
    passed('Full-year price counts, source count, continuity and headline price metrics')

    # Independently recompute SQL-derived headlines from the full price CSV.
    noon = prices.loc[prices.IntervalStart.dt.hour.eq(12)]
    assert len(noon) == 4380
    assert noon.RRP.lt(0).sum() == 2390
    near(100 * noon.RRP.lt(0).mean(), 54.5662100456621)
    lower, upper = prices.TOTALDEMAND.quantile([1 / 3, 2 / 3], interpolation='linear')
    demand_group = pd.cut(prices.TOTALDEMAND, [-np.inf, lower, upper, np.inf],
                          labels=['Low', 'Medium', 'High'], right=True)
    demand_summary = prices.assign(DemandGroup=demand_group, IsNegative=prices.RRP.lt(0)).groupby(
        'DemandGroup', observed=True).agg(TotalIntervals=('RRP', 'size'),
                                        NegativeIntervals=('IsNegative', 'sum'))
    demand_summary['NegativePercent'] = 100 * demand_summary.NegativeIntervals / demand_summary.TotalIntervals
    assert demand_summary.TotalIntervals.eq(35040).all()
    assert demand_summary.NegativeIntervals.to_dict() == {'Low': 18476, 'Medium': 5542, 'High': 1159}
    assert round(demand_summary.loc['Low', 'NegativePercent'], 2) == 52.73
    assert round(demand_summary.loc['High', 'NegativePercent'], 2) == 3.31
    demand_summary.to_csv(OUTPUT_DIR / 'verified_full_sample_demand_groups.csv')
    june_full_mean = prices.loc[prices.IntervalStart.dt.month.eq(6), 'RRP'].mean()
    near(june_full_mean, 264.601997, 1e-6)
    passed('Independent full-price CSV checks: noon 54.57%, low/high demand 52.73%/3.31% and June 264.60')

    data=load_integrated()
    all_mask=quality_mask(data,'all_categories');wind_mask=quality_mask(data,'wind_solar')
    assert all_mask.sum()==103761
    assert wind_mask.sum()==103773
    assert not (all_mask & ~wind_mask).any()
    assert (wind_mask & ~all_mask).sum()==12
    assert data.loc[wind_mask & ~all_mask,'RRP'].lt(0).sum()==7
    passed('Quality-policy sample counts and conservative-sample nesting')
    retained = data.loc[all_mask].assign(Hour=lambda x: x.IntervalStart.dt.hour)
    hourly = retained.groupby('Hour').agg(
        TotalIntervals=('RRP', 'size'), AverageWindMW=('Wind_MW', 'mean'),
        AverageSolarMW=('Solar_MW', 'mean'), AverageDemandMW=('TOTALDEMAND', 'mean'),
        AveragePrice=('RRP', 'mean'))
    saved_hourly = pd.read_csv(OUTPUT_DIR / 'generation_hourly_profile.csv').set_index('Hour')
    assert np.allclose(hourly, saved_hourly[hourly.columns], rtol=0, atol=1e-8)
    assert hourly.AverageSolarMW.idxmax() == 10
    assert round(hourly.loc[10, 'AverageSolarMW'], 2) == 654.49
    assert hourly.AverageWindMW.idxmax() == 20
    assert hourly.AveragePrice.idxmin() == 12
    assert hourly.AveragePrice.idxmax() == 19
    near(retained.loc[retained.IntervalStart.dt.month.eq(6), 'RRP'].mean(), 265.124855, 1e-6)
    passed('Independent integrated-data hourly profile: solar peak 10:00, price minimum noon, filtered June 265.12')
    coverage=pd.read_csv(OUTPUT_DIR/'vic_generation_coverage_2025_updated.csv')
    sums=coverage.groupby('Category')[['Missing_within_span','Missing_power_values']].sum()
    assert sums.loc['Wind','Missing_within_span']==1950
    assert sums.loc['Solar','Missing_within_span']==21
    assert sums.Missing_power_values.sum()==0
    categories=pd.read_csv(OUTPUT_DIR/'generation_category_aggregate_diagnostics.csv')
    assert categories.NullBeforeFirstAggregate.sum()==0
    passed('Category gap attribution and absence of pre-first category aggregate-null flags')

    annual=pd.read_csv(OUTPUT_DIR/'renewable_capture_price_annual.csv').set_index('Technology')
    near(annual.loc['Wind','CapturePrice'],47.12527350239408)
    near(annual.loc['Utility-scale solar','CapturePrice'],26.44843741738655)
    monthly=pd.read_csv(OUTPUT_DIR/'renewable_capture_price_monthly.csv').set_index(['Month','Technology'])
    near(monthly.loc[(6,'Wind'),'CapturePrice'],86.010114,1e-6)
    near(monthly.loc[(6,'Utility-scale solar'),'CapturePrice'],118.720701,1e-6)
    near(monthly.loc[(11,'Utility-scale solar'),'CapturePrice'],-5.887611,1e-6)
    passed('Annual capture prices plus June and November values')

    original=pd.read_csv(PROJECT_ROOT/'docs/model_regression_baseline.csv')
    scores=pd.read_csv(OUTPUT_DIR/'negative_price_month_feature_ablation.csv')
    joined=scores.merge(original,on=['EvaluationQuarter','Model'],suffixes=('','_expected'),validate='one_to_one')
    assert len(joined)==12
    for metric in ['ROC_AUC','AveragePrecision','BrierScore']:
        assert np.allclose(joined[metric],joined[metric+'_expected'],rtol=0,atol=1e-10)
    columns=['EvaluationQuarter','Model','TrainingRows','EvaluationRows','TrainingNegativeShare',
             'EvaluationNegativeShare','ROC_AUC','AveragePrecision','BrierScore']
    assert pd.read_csv(OUTPUT_DIR/'negative_price_time_validation.csv').columns.tolist()==columns
    calibration=pd.read_csv(OUTPUT_DIR/'negative_price_model_calibration.csv')
    renewable=calibration.loc[calibration.Model.eq('With renewables')]
    assert len(renewable)==10
    assert renewable.ObservedNegativeShare.gt(renewable.MeanPredictedProbability).all()
    passed('Frozen model-regression metrics, stable validation schema and all ten calibration bins')

    events=pd.read_csv(OUTPUT_DIR/'negative_event_conditions.csv')
    baseline=json.loads((PROJECT_ROOT/'docs/sql_reconciliation_baseline.json').read_text(encoding='utf-8'))
    assert len(events)==baseline['metrics']['TotalEvents']
    assert events.NegativeIntervals.sum()==baseline['metrics']['TotalNegativeIntervals']
    assert events.DurationMinutes.max()==baseline['metrics']['MaximumDurationMinutes']
    assert (events.GenerationCoveragePercent>=95).sum()==1801
    valid=events.loc[events.GenerationCoveragePercent>=95]
    long=valid.loc[valid.DurationMinutes>=120]
    assert len(long)==216
    near(100*len(long)/len(valid),11.993337,1e-5)
    near(100*long.NegativeIntervals.sum()/valid.NegativeIntervals.sum(),80.88480444539432)
    hourly=pd.read_csv(OUTPUT_DIR/'negative_event_hour_standardised_conditions.csv').set_index('DurationGroup')
    near(hourly.loc['Long: 120 min or more','DemandMW']-hourly.loc['Short: under 30 min','DemandMW'],-574.2983686963446)
    passed('Event metrics against recorded SQL baseline, event concentration and same-hour demand contrast')

    cohun=pd.read_csv(OUTPUT_DIR/'cohun_negative_readings_summary.csv').set_index('Case')
    assert cohun.Records.sum()==1975
    assert cohun.loc['Retained aggregate-negative target','Records']==976
    assert cohun.loc['Retained aggregate non-negative','Records']==962
    assert cohun.loc['Excluded by generation-quality filter','Records']==37
    assert cohun.OutsideTargetWindow.sum()==888
    passed('COHUNSF1 976 targets and classification of the other 999 readings')

    policy=pd.read_csv(OUTPUT_DIR/'quality_policy_model_metrics.csv')
    assert len(policy)==24
    assert policy[['ROC_AUC','AveragePrecision','BrierScore','MeanPredictedProbability']].notna().all().all()
    assert policy.MeanPredictedProbability.between(0,1).all()
    energy=pd.read_csv(OUTPUT_DIR/'generation_energy_proxy_summary.csv').set_index(['Period','Technology'])
    near(energy.loc[('Annual','Wind'),'ObservedSignedProxyGWh'],13219.595596862)
    near(energy.loc[('Annual','Utility-scale solar'),'ObservedSignedProxyGWh'],2321.7982160946663)
    near(energy.loc[('Q2','Wind'),'ObservedMeanMW'],1351.9889871757862)
    passed('Complete sensitivity model table and explicitly observed-only energy proxies')

    # Reconstruct the solar state partition directly from the retained input.
    solar_states = pd.read_csv(OUTPUT_DIR / 'solar_price_states_annual.csv').set_index('PriceState')
    positive_energy = retained.Solar_MW.clip(lower=0) * CONFIG['interval_minutes'] / 60
    total_energy = positive_energy.sum()
    masks = {'Negative': retained.RRP.lt(0), 'Zero': retained.RRP.eq(0), 'Positive': retained.RRP.gt(0)}
    assert set(solar_states.index) == set(masks)
    for state, mask in masks.items():
        row = solar_states.loc[state]
        assert row.Intervals == int(mask.sum())
        near(row.SolarEnergyProxyMWh, positive_energy.loc[mask].sum())
        near(row.SolarSpotValueProxyAUD, (positive_energy.loc[mask] * retained.loc[mask, 'RRP']).sum())
        near(row.CapturePriceContribution, row.SolarSpotValueProxyAUD / total_energy)
    near(solar_states.CapturePriceContribution.sum(), annual.loc['Utility-scale solar', 'CapturePrice'])
    near(solar_states.SolarEnergyProxyPercent.sum(), 100)
    assert solar_states.loc['Zero', 'SolarSpotValueProxyAUD'] == 0
    monthly_states = pd.read_csv(OUTPUT_DIR / 'solar_price_states_monthly.csv')
    assert len(monthly_states) == 36
    for month, part in monthly_states.groupby('Month'):
        near(part.CapturePriceContribution.sum(), monthly.loc[(month, 'Utility-scale solar'), 'CapturePrice'])
    passed('Solar price-state counts, energy/value sums and annual plus twelve monthly capture-price decompositions')

    proxy = retained.TOTALDEMAND - retained.Wind_MW - retained.Solar_MW
    proxy_groups = pd.read_csv(OUTPUT_DIR / 'residual_demand_groups.csv')
    for variable, values in [('TOTALDEMAND', retained.TOTALDEMAND), ('ResidualDemandProxyMW', proxy)]:
        lower, upper = values.quantile([1 / 3, 2 / 3], interpolation='linear')
        labels = pd.cut(values, [-np.inf, lower, upper, np.inf], labels=['Low', 'Medium', 'High'], right=True)
        saved = proxy_groups.loc[proxy_groups.Variable.eq(variable)].set_index('Group')
        for group in ['Low', 'Medium', 'High']:
            mask = labels.eq(group)
            assert saved.loc[group, 'Intervals'] == mask.sum()
            assert saved.loc[group, 'NegativeIntervals'] == retained.loc[mask, 'RRP'].lt(0).sum()
            near(saved.loc[group, 'MeanMW'], values.loc[mask].mean())
            near(saved.loc[group, 'NegativePercent'], 100 * retained.loc[mask, 'RRP'].lt(0).mean())
    proxy_scores = pd.read_csv(OUTPUT_DIR / 'residual_demand_time_validation.csv')
    assert len(proxy_scores) == 9
    assert not proxy_scores.duplicated(['EvaluationQuarter', 'Model']).any()
    for new, old in [('Demand + calendar', 'Baseline'), ('Demand + wind + solar + calendar', 'With renewables')]:
        current = proxy_scores.loc[proxy_scores.Model.eq(new)].set_index('EvaluationQuarter')
        expected = scores.loc[scores.Model.eq(old)].set_index('EvaluationQuarter')
        for metric in ['ROC_AUC', 'AveragePrecision', 'BrierScore']:
            assert np.allclose(current[metric], expected[metric], rtol=0, atol=1e-10)
    assert proxy_scores[['ROC_AUC', 'AveragePrecision', 'BrierScore', 'MeanPredictedProbability']].notna().all().all()
    assert proxy_scores.MeanPredictedProbability.between(0, 1).all()
    passed('Residual-demand proxy groups and identical-sample/window regression against the existing models')

    result={'checks':checks,'limitations':[
        'SQL values are compared with a recorded manual baseline, not a live SQL execution.',
        'Power BI report validation and same-period annual external generation reconciliation remain incomplete.',
        'PIONEER exact identity is unresolved; no new identity claim is made.'
    ]}
    (OUTPUT_DIR/'findings_verification.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    for check in checks:print('PASS:',check['check'])
    return result


if __name__=='__main__':verify()
