"""Check saved XLSX contents and Python controls; do not certify native Power BI."""
import hashlib
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
import zipfile
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from project_config import OUTPUT_DIR


def verify():
    folder = OUTPUT_DIR / 'reporting'
    filename = folder / 'VIC_Energy_Summary_2025.xlsx'
    namespaces = {'s': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main',
                  'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
    with zipfile.ZipFile(filename) as archive:
        assert archive.testzip() is None
        workbook = ET.fromstring(archive.read('xl/workbook.xml'))
        sheets = workbook.findall('s:sheets/s:sheet', namespaces)
        assert [sheet.attrib['name'] for sheet in sheets] == ['Overview', 'Renewables', 'Models', 'MarketData']
        relationships = ET.fromstring(archive.read('xl/_rels/workbook.xml.rels'))
        paths = {item.attrib['Id']: item.attrib['Target'] for item in relationships}
        saved = {}
        for sheet in sheets:
            target = paths[sheet.attrib['{' + namespaces['r'] + '}id']]
            target = target.lstrip('/') if target.startswith('/') else 'xl/' + target
            xml = ET.fromstring(archive.read(target))
            cells = {cell.attrib['r']: cell for cell in xml.findall('.//s:sheetData/s:row/s:c', namespaces)}
            assert not any(cell.attrib.get('t') == 'e' for cell in cells.values()), sheet.attrib['name']
            saved[sheet.attrib['name']] = cells
        def number(sheet, address):
            cell = saved[sheet][address]
            value = cell.find('s:v', namespaces)
            assert value is not None and value.text is not None, (sheet, address, 'Missing cached value')
            return float(value.text)
        for sheet, address, expected in [
            ('Overview', 'C6', 105120), ('Overview', 'C7', 77.88594568112633),
            ('Overview', 'C9', 25177 / 105120), ('Overview', 'C15', 103761),
            ('Overview', 'C16', 1359), ('Renewables', 'I7', 47.12527350239408),
            ('Renewables', 'I8', 26.44843741738655), ('Models', 'D26', 0.9351096468382477),
            ('Models', 'K8', 9.080977057587826)
        ]:
            assert abs(number(sheet, address) - expected) < 1e-7, (sheet, address)
        chart_files = [name for name in archive.namelist() if '/charts/chart' in name and name.endswith('.xml')]
        assert len(chart_files) == 4
        for name in chart_files:
            chart = ET.fromstring(archive.read(name))
            assert chart.findall('.//{http://schemas.openxmlformats.org/drawingml/2006/chart}f'), name
    fact = pd.read_csv(OUTPUT_DIR / 'powerbi/pbi_intervals.csv')
    assert len(fact) == 105120 and fact.IntervalStart.is_unique
    assert fact.IsGenerationValid.sum() == 103761
    assert fact.IsNegative.sum() == 25177
    assert fact.loc[~fact.IsGenerationValid, ['WindPositiveEnergyProxyMWh', 'SolarPositiveEnergyProxyMWh']].isna().all().all()
    dates = pd.read_csv(OUTPUT_DIR / 'powerbi/pbi_calendar.csv')
    states = pd.read_csv(OUTPUT_DIR / 'powerbi/pbi_price_states.csv')
    assert dates.Date.is_unique and set(fact.Date).issubset(set(dates.Date))
    assert states.PriceState.is_unique and set(fact.PriceState).issubset(set(states.PriceState))
    targets = pd.read_csv(folder / 'powerbi_reconciliation_targets.csv')
    assert not targets.NativeDAXVerified.any()
    annual = pd.read_csv(OUTPUT_DIR / 'renewable_capture_price_annual.csv').set_index('Technology')
    controls = targets.loc[targets.Context.eq('All')].set_index('Measure').ExpectedPythonValue
    assert np.isclose(controls['Solar Capture Price'], annual.loc['Utility-scale solar', 'CapturePrice'])
    assert np.isclose(controls['Wind Capture Price'], annual.loc['Wind', 'CapturePrice'])
    result = {
        'xlsx_saved_values_and_formulas': 'passed', 'editable_chart_source_bindings': 'passed',
        'powerbi_python_export_controls': 'passed', 'workbook_sha256': hashlib.sha256(filename.read_bytes()).hexdigest(),
        'native_excel_session_verified': False, 'native_powerbi_dax_verified': False,
        'native_powerbi_report_completed': False
    }
    (folder / 'reporting_verification.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print('Saved XLSX values, four chart bindings and Power BI Python controls passed; native report verification remains pending.')
    return result


if __name__ == '__main__':
    verify()
