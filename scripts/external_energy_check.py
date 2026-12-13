from pathlib import Path
import hashlib
import pandas as pd


def compare_energy_references(energy, data_dir, output_dir, project_root):
    q2_url = ('https://www.aemo.com.au/-/media/files/major-publications/qed/2025/'
              'qed-q2-2025.pdf?rev=8732b44ba628445da5883f92e84cd87d&sc_lang=en')
    vret_url = ('https://www.parliament.vic.gov.au/4a25bf/globalassets/'
                'tabled-paper-documents/tabled-paper-9503/vret-progress-report-2024-25-final.pdf')
    reference_rows = [
        {'Period':'Q2','Technology':'Wind','ReferenceValue':1352.0,'ReferenceUnit':'MW',
         'ReferencePeriod':'2025-04-01 to 2025-06-30','SourceURL':q2_url,
         'Locator':'Printed page 32, section 2.3.4; Victoria average output paragraph',
         'Comparability':'Same quarter and region; published MW rounded to nearest integer'},
        {'Period':'Annual','Technology':'Wind','ReferenceValue':12229.0,'ReferenceUnit':'GWh',
         'ReferencePeriod':'Financial year 2024/25','SourceURL':vret_url,
         'Locator':'Table 1: Victorian electricity generation by source, 2024/25 financial year',
         'Comparability':'Context only: financial year differs from project calendar year'},
        {'Period':'Annual','Technology':'Utility-scale solar','ReferenceValue':2310.0,'ReferenceUnit':'GWh',
         'ReferencePeriod':'Financial year 2024/25','SourceURL':vret_url,
         'Locator':'Table 1: Solar (large scale) row',
         'Comparability':'Context only: financial year differs from project calendar year'}
    ]
    reference = pd.DataFrame(reference_rows)
    reference['EntryMethod'] = 'Manual transcription from inspected official report'
    reference['EntryDate'] = '2026-11-30'
    reference.to_csv(project_root/'docs/generation_energy_references.csv',index=False)
    result = reference.merge(energy,on=['Period','Technology'],validate='one_to_one')
    result['ComparisonStatus'] = 'Different annual periods; not an exact reconciliation'
    q2 = result['Period'].eq('Q2')
    result.loc[q2,'DifferenceMW'] = result.loc[q2,'ObservedMeanMW'] - result.loc[q2,'ReferenceValue']
    result.loc[q2,'ReferenceEquivalentGWh'] = result.loc[q2,'ReferenceValue'] * result.loc[q2,'ExpectedHours'] / 1000
    result.loc[q2,'ComparisonStatus'] = (
        'Within published +/-0.5 MW rounding band'
        if result.loc[q2,'DifferenceMW'].abs().le(0.5).all()
        else 'Outside published rounding band; review required'
    )
    result.to_csv(output_dir/'generation_external_reference_comparison.csv',index=False)
    inventory = []
    for file in sorted((Path(data_dir)/'generation_info').glob('QED*.xlsx')):
        book = pd.ExcelFile(file)
        contents = pd.read_excel(book,sheet_name='Contents',header=None)
        for row in contents.itertuples(index=False,name=None):
            values = [str(value) for value in row if pd.notna(value)]
            if any('Average quarterly VRE generation by fuel type' in value for value in values):
                inventory.append({
                    'File':file.name,'SHA256':hashlib.sha256(file.read_bytes()).hexdigest(),
                    'Locator':'Contents: ' + ' | '.join(values),
                    'ScopeNote':'This chart is NEM-wide, not a VIC annual total; not used as VIC denominator'
                })
    pd.DataFrame(inventory).to_csv(project_root/'docs/qed_workbook_review.csv',index=False)
    print(result[['Period','Technology','ObservedSignedProxyGWh','ReferenceValue',
                  'ReferenceUnit','ReferencePeriod','ComparisonStatus']].to_string(index=False))
    print('Calendar-2025 VIC wind and solar annual external reconciliation remains incomplete.')
    return result
