"""Compare conservative all-category and wind/solar-only sample policies."""
import numpy as np
import pandas as pd
from project_config import OUTPUT_DIR
from scripts.data_loading import load_integrated, quality_mask
from scripts.model_validation import fit_and_score


def add_features(data):
    data=data.copy()
    data['IsNegative']=data['RRP'].lt(0).astype(int)
    data['Hour']=data['IntervalStart'].dt.hour
    data['Month']=data['IntervalStart'].dt.month
    data['IsWeekend']=data['IntervalStart'].dt.dayofweek.ge(5).astype(int)
    data['MonthSin']=np.sin(2*np.pi*(data['Month']-1)/12)
    data['MonthCos']=np.cos(2*np.pi*(data['Month']-1)/12)
    return data


def run_quality_sensitivity(output_dir=OUTPUT_DIR):
    data=load_integrated(output_dir)
    masks={mode:quality_mask(data,mode) for mode in ['all_categories','wind_solar']}
    assert not (masks['all_categories'] & ~masks['wind_solar']).any()
    samples=[];captures=[];models=[];event_counts=[];event_conditions=[];hour_contrasts=[]
    calendars=['MonthSin','MonthCos','IsWeekend']
    features={
        'Baseline':['TOTALDEMAND']+calendars,
        'With renewables':['TOTALDEMAND','Wind_MW','Solar_MW']+calendars,
        'Baseline without month':['TOTALDEMAND','IsWeekend'],
        'Renewables without month':['TOTALDEMAND','Wind_MW','Solar_MW','IsWeekend']
    }
    windows=[('Q2','2025-04-01','2025-07-01'),('Q3','2025-07-01','2025-10-01'),('Q4','2025-10-01','2026-01-01')]
    is_negative=data['RRP'].lt(0)
    starts=is_negative & ~is_negative.shift(1,fill_value=False)
    data['EventID']=starts.cumsum()
    data['WindSolar_MW']=data['Wind_MW']+data['Solar_MW']
    labels=['Short: under 30 min','Medium: 30 to under 120 min','Long: 120 min or more']

    for mode,mask in masks.items():
        sample=add_features(data.loc[mask])
        samples.append({'QualityMode':mode,'RetainedIntervals':len(sample),
                        'ExcludedIntervals':len(data)-len(sample),
                        'RetainedNegativeIntervals':int(sample.IsNegative.sum()),
                        'NegativeShare':sample.IsNegative.mean()})
        for period,group in [('Annual',sample)]+[(f'M{month:02d}',g) for month,g in sample.groupby('Month')]:
            for technology,column in [('Wind','Wind_MW'),('Utility-scale solar','Solar_MW')]:
                weights=group[column].clip(lower=0)
                average=group.RRP.mean()
                capture=(weights*group.RRP).sum()/weights.sum()
                captures.append({'QualityMode':mode,'Period':period,'Technology':technology,
                                 'Intervals':len(group),'AverageMarketPrice':average,
                                 'CapturePrice':capture,'CaptureRatePercent':100*capture/average,
                                 'NegativePriceOutputPercent':100*weights[group.RRP.lt(0)].sum()/weights.sum()})
        for quarter,start,end in windows:
            train=sample.loc[sample.IntervalStart.lt(start)]
            evaluation=sample.loc[sample.IntervalStart.ge(start)&sample.IntervalStart.lt(end)]
            for name,numeric in features.items():
                record=fit_and_score(train,evaluation,numeric,name,quarter)
                record['QualityMode']=mode;models.append(record)

        rows=data.loc[is_negative].copy()
        rows['ValidGeneration']=mask.loc[is_negative]
        power=['TOTALDEMAND','Wind_MW','Solar_MW','WindSolar_MW']
        rows.loc[~rows.ValidGeneration,power]=np.nan
        events=rows.groupby('EventID').agg(
            NegativeIntervals=('RRP','size'),AveragePrice=('RRP','mean'),
            MinimumPrice=('RRP','min'),ValidIntervals=('ValidGeneration','sum'),
            AverageDemandMW=('TOTALDEMAND','mean'),AverageWindSolarMW=('WindSolar_MW','mean')
        ).reset_index()
        events['DurationMinutes']=events.NegativeIntervals*5
        events['CoveragePercent']=100*events.ValidIntervals/events.NegativeIntervals
        events['DurationGroup']=pd.cut(events.DurationMinutes,bins=[0,30,120,float('inf')],labels=labels,right=False)
        for threshold in [100,95]:
            selected=events.loc[events.CoveragePercent.ge(threshold)].copy()
            event_counts.append({'QualityMode':mode,'MinimumCoveragePercent':threshold,
                                 'IncludedEvents':len(selected),'ExcludedEvents':len(events)-len(selected),
                                 'IncludedNegativeIntervals':int(selected.NegativeIntervals.sum())})
            summary=selected.groupby('DurationGroup',observed=True).agg(
                Events=('EventID','size'),TotalNegativeIntervals=('NegativeIntervals','sum'),
                MeanEventPrice=('AveragePrice','mean'),MeanEventDemandMW=('AverageDemandMW','mean'),
                MeanEventWindSolarMW=('AverageWindSolarMW','mean')
            ).reset_index()
            summary['QualityMode']=mode;summary['MinimumCoveragePercent']=threshold
            event_conditions.append(summary)
            if threshold==95:
                matched=rows.loc[rows.ValidGeneration].merge(
                    selected[['EventID','DurationGroup']],on='EventID',validate='many_to_one'
                )
                matched['Hour']=matched.IntervalStart.dt.hour
                eh=matched.groupby(['EventID','DurationGroup','Hour'],observed=True)[power+['RRP']].mean().reset_index()
                hourly=eh.groupby(['DurationGroup','Hour'],observed=True)[power+['RRP']].mean()
                short=hourly.loc[labels[0]];long=hourly.loc[labels[2]]
                common=short.index.intersection(long.index)
                diff=(long.loc[common]-short.loc[common]).mean()
                hour_contrasts.append({'QualityMode':mode,'SharedHours':len(common),
                                       'LongMinusShortDemandMW':diff.TOTALDEMAND,
                                       'LongMinusShortWindSolarMW':diff.WindSolar_MW,
                                       'LongMinusShortPrice':diff.RRP})
    outputs={
        'quality_policy_samples.csv':pd.DataFrame(samples),
        'quality_policy_capture_prices.csv':pd.DataFrame(captures),
        'quality_policy_model_metrics.csv':pd.DataFrame(models),
        'quality_policy_event_counts.csv':pd.DataFrame(event_counts),
        'quality_policy_event_conditions.csv':pd.concat(event_conditions,ignore_index=True),
        'quality_policy_hour_contrasts.csv':pd.DataFrame(hour_contrasts)
    }
    added=data.loc[masks['wind_solar']&~masks['all_categories']].copy()
    added.to_csv(output_dir/'quality_policy_additional_intervals.csv',index=False)
    for filename,frame in outputs.items():frame.to_csv(output_dir/filename,index=False)
    print(outputs['quality_policy_samples.csv'].to_string(index=False))
    print('\nAnnual capture-price comparison:')
    print(outputs['quality_policy_capture_prices.csv'].query('Period == "Annual"').round(6).to_string(index=False))
    print('\nQ4 main-model comparison:')
    print(outputs['quality_policy_model_metrics.csv'].query('EvaluationQuarter == "Q4" and Model in ["Baseline", "With renewables"]').round(6).to_string(index=False))
    print('\nEvent coverage comparison:')
    print(outputs['quality_policy_event_counts.csv'].to_string(index=False))
    print('\nEqual-hour event contrasts:')
    print(outputs['quality_policy_hour_contrasts.csv'].round(4).to_string(index=False))
    return outputs
