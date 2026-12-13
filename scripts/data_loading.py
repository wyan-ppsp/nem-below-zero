"""Shared input validation and explicitly named generation-quality policies."""
from pathlib import Path
import numpy as np
import pandas as pd
from project_config import CONFIG, OUTPUT_DIR

QUALITY_COLUMNS = {
    'all_categories': 'KnownIncompleteGeneration',
    'wind_solar': 'KnownIncompleteWindSolar'
}
REQUIRED_VALUES = ['RRP', 'TOTALDEMAND', 'Wind_MW', 'Solar_MW']


def _boolean_column(frame, column):
    values = frame[column]
    if values.isna().any():
        raise ValueError(f'Missing quality flag: {column}')
    if pd.api.types.is_bool_dtype(values):
        return values
    parsed = values.astype(str).str.strip().str.lower()
    if not parsed.isin(['true', 'false', '1', '0']).all():
        raise ValueError(f'Unexpected quality-flag values in {column}')
    return parsed.isin(['true', '1'])


def quality_mask(frame, mode=None):
    """Return a mask without filling power values or asserting coverage is exhaustive.

    all_categories: any mapped VIC unit's internal monthly-span gap, missing
    power value, or null monthly-present category aggregate excludes the interval.
    wind_solar: only the corresponding wind/solar conditions exclude it.
    Both policies exclude confirmed source gaps and missing required values.
    """
    mode = mode or CONFIG.get('quality_mode', 'all_categories')
    if mode not in QUALITY_COLUMNS:
        raise ValueError(f'Unknown quality mode: {mode}')
    flag = QUALITY_COLUMNS[mode]
    required = REQUIRED_VALUES + [flag, 'ConfirmedSourceGap']
    missing = set(required).difference(frame.columns)
    if missing:
        raise ValueError(f'Missing columns {sorted(missing)}; rerun notebook 02.')
    values = frame[REQUIRED_VALUES]
    finite = pd.Series(np.isfinite(values.astype(float)).all(axis=1), index=frame.index)
    return (~_boolean_column(frame, flag)
            & ~_boolean_column(frame, 'ConfirmedSourceGap')
            & values.notna().all(axis=1) & finite)


def load_integrated(output_dir=None):
    folder = Path(output_dir) if output_dir is not None else OUTPUT_DIR
    data = pd.read_csv(folder/'vic_energy_integrated_2025_updated.csv',
                       parse_dates=['IntervalStart', 'SETTLEMENTDATE'])
    data = data.sort_values('IntervalStart').reset_index(drop=True)
    if data['IntervalStart'].isna().any() or data['IntervalStart'].duplicated().any():
        raise ValueError('Missing or duplicate integrated timestamps.')
    if not data['REGION'].eq(CONFIG['region']).all():
        raise ValueError('Unexpected region in integrated input.')
    start = pd.Timestamp(f"{CONFIG['analysis_year']}-01-01")
    end = start + pd.offsets.YearBegin(1)
    expected = pd.date_range(start, end, freq=f"{CONFIG['interval_minutes']}min", inclusive='left')
    if not pd.DatetimeIndex(data['IntervalStart']).equals(expected):
        raise ValueError('Integrated input must cover the configured full-year timeline.')
    return data


def load_quality_filtered(output_dir=None, mode=None):
    data = load_integrated(output_dir)
    mode = mode or CONFIG.get('quality_mode', 'all_categories')
    result = data.loc[quality_mask(data, mode)].copy()
    result.attrs['quality_mode'] = mode
    result.attrs['excluded_intervals'] = len(data)-len(result)
    return result
