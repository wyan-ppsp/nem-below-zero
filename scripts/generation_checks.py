import numpy as np
import pandas as pd
from scripts.data_loading import quality_mask


def inspect_solar_negatives(solar, integrated, output_dir):
    unit = solar.loc[solar['DUID'].eq('COHUNSF1')].copy()
    assert not unit['IntervalStart'].duplicated().any()
    assert len(unit) == 8928
    flags = integrated[['IntervalStart', 'Solar_MW', 'Wind_MW', 'RRP', 'TOTALDEMAND',
                        'KnownIncompleteGeneration', 'ConfirmedSourceGap']].copy()
    flags['QualityOK'] = quality_mask(integrated).to_numpy()
    negative = unit.loc[unit['SCADAVALUE'].lt(0)].merge(
        flags, on='IntervalStart', how='left', validate='one_to_one'
    )
    assert len(negative) == 1975
    target = negative['QualityOK'] & negative['Solar_MW'].lt(0)
    negative['Case'] = np.select(
        [target, ~negative['QualityOK'], negative['Solar_MW'].ge(0)],
        ['Retained aggregate-negative target', 'Excluded by generation-quality filter',
         'Retained aggregate non-negative'],
        default='Other - review'
    )
    assert target.sum() == 976
    negative['Date'] = negative['IntervalStart'].dt.strftime('%Y-%m-%d')
    negative['Hour'] = negative['IntervalStart'].dt.hour
    start, end = negative.loc[target, 'IntervalStart'].agg(['min', 'max'])
    negative['OutsideTargetWindow'] = (
        negative['IntervalStart'].lt(start) | negative['IntervalStart'].gt(end)
    )
    summary = negative.groupby('Case').agg(
        Records=('DUID', 'size'), OutsideTargetWindow=('OutsideTargetWindow', 'sum'),
        FirstInterval=('IntervalStart', 'min'), LastInterval=('IntervalStart', 'max'),
        MinimumMW=('SCADAVALUE', 'min'), MeanMW=('SCADAVALUE', 'mean')
    ).reset_index()
    by_date = negative.groupby(['Date', 'Case']).size().unstack(fill_value=0).reset_index()
    by_hour = negative.groupby(['Hour', 'Case']).size().unstack(fill_value=0).reset_index()
    negative.to_csv(output_dir/'cohun_negative_readings_classified.csv',index=False)
    summary.to_csv(output_dir/'cohun_negative_readings_summary.csv',index=False)
    by_date.to_csv(output_dir/'cohun_negative_readings_by_date.csv',index=False)
    by_hour.to_csv(output_dir/'cohun_negative_readings_by_hour.csv',index=False)
    print('COHUNSF1 December records:', len(unit))
    print(summary.to_string(index=False))
    print(by_date.to_string(index=False))
    print(by_hour.to_string(index=False))
    return summary


def energy_proxy_summary(integrated, output_dir):
    data = integrated.copy()
    data['Quarter'] = data['IntervalStart'].dt.quarter
    valid = quality_mask(data)
    rows = []
    for period, sample in [('Annual', data)] + [
        (f'Q{quarter}', frame) for quarter, frame in data.groupby('Quarter')
    ]:
        for technology, column in [('Wind', 'Wind_MW'), ('Utility-scale solar', 'Solar_MW')]:
            observed = sample[column].dropna()
            retained = sample.loc[valid.loc[sample.index], column]
            rows.append({
                'Period': period, 'Technology': technology,
                'ExpectedIntervals': len(sample), 'ObservedIntervals': len(observed),
                'RetainedIntervals': len(retained),
                'ObservedSignedProxyGWh': observed.sum(min_count=1) / 12000,
                'ObservedPositiveProxyGWh': observed.clip(lower=0).sum(min_count=1) / 12000,
                'RetainedSignedProxyGWh': retained.sum(min_count=1) / 12000,
                'ObservedMeanMW': observed.mean(),
                'ExpectedHours': len(sample) / 12,
                'KnownFlaggedIntervals': int((~valid.loc[sample.index]).sum())
            })
    result = pd.DataFrame(rows)
    result.to_csv(output_dir/'generation_energy_proxy_summary.csv',index=False)
    print(result.round(4).to_string(index=False))
    print('No gap filling or annualisation: observed subtotals are not metered annual generation.')
    return result
