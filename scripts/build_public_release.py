"""Build a public code-and-summary ZIP from the documented project files."""
import argparse
import hashlib
import json
import zipfile
from pathlib import Path

PUBLIC_DOCS = ['DATA_SOURCES.md', 'DATA_DICTIONARY.md', 'DATA_QUALITY.md', 'ENVIRONMENT.md', 'METHODOLOGY.md', 'RECONCILIATION.md', 'SQL_RECONCILIATION.md', 'duid_evidence.csv', 'generation_energy_references.csv', 'model_regression_baseline.csv', 'public_outputs.json', 'qed_workbook_review.csv', 'sql_reconciliation_baseline.json']

def build(destination):
    root = Path(__file__).resolve().parents[1]
    allowlist = json.loads((root / 'docs/public_outputs.json').read_text(encoding='utf-8'))['paths']
    assert len(allowlist) == len(set(allowlist))
    for relative in allowlist:
        path = root / relative
        assert path.resolve().is_relative_to(root), relative
        if not path.is_file():
            raise FileNotFoundError(f'Run the documented analysis before packaging: {relative}')
    selected = [root / name for name in [
        '.gitignore', 'README.md', 'FINDINGS.md', 'project_config.py', 'project_config.json'
    ]]
    compact = root / 'powerbi/NEM_Below_Zero.pbix'
    # Pin the reviewed aggregate snapshot to avoid publishing the full data model.
    if hashlib.sha256(compact.read_bytes()).hexdigest() != 'f79c425b969bede005f3ec42c089d4c431233a170f056fd1cd0643effa1088e2':
        raise ValueError('Review the compact PBIX before updating its release checksum.')
    selected.append(compact)
    selected.extend(root / 'docs' / name for name in PUBLIC_DOCS)
    for directory, pattern in [
        ('scripts', '*.py'), ('scripts', '*.mjs'), ('sql_notebook', '*.sql'),
        ('powerbi', 'Market_Overview.png'), ('powerbi', 'Renewable_Value.png')
    ]:
        selected.extend(p for p in (root / directory).glob(pattern) if p.is_file() and (directory != 'powerbi' or p.name == pattern))
    selected.extend(root / "notebooks" / name for name in (
        "01_data_quality_check.ipynb",
        "02_generation_full_year.ipynb",
        "03_negative_price_model.ipynb",
        "04_renewable_capture_price.ipynb",
        "05_model_time_validation.ipynb",
        "06_negative_event_conditions.ipynb",
        "07_generation_source_audit.ipynb",
        "08_solar_price_states.ipynb",
        "09_residual_demand_comparison.ipynb",
    ))
    selected.extend(root / name for name in allowlist)
    destination = destination.resolve()
    entries = sorted(set(selected))
    if destination in entries:
        raise ValueError('Destination must not replace a selected source file.')
    if any(not p.is_file() for p in entries):
        raise FileNotFoundError('A documented public source file is missing.')
    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destination, 'w', zipfile.ZIP_DEFLATED) as archive:
        for path in entries:
            archive.write(path, path.relative_to(root).as_posix())
    with zipfile.ZipFile(destination) as archive:
        names = archive.namelist()
        assert archive.testzip() is None
        assert {n for n in names if n.startswith('outputs/')} == set(allowlist)
        active = sorted(Path(n).name[:2] for n in names
                        if n.startswith('notebooks/') and n.endswith('.ipynb'))
        assert active == [f'{i:02}' for i in range(1, 10)]
        assert not any('__pycache__' in n or '/archive/' in n or
                       n.startswith('data_raw/') or '/intermediate/' in n for n in names)
        assert [n for n in names if n.lower().endswith('.pbix')] == ['powerbi/NEM_Below_Zero.pbix']
    print(f'Public package passed integrity and inclusion checks: {len(entries)} files, {destination.stat().st_size:,} bytes.')
    return destination

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--destination', type=Path, default=Path('dist/NEM_Below_Zero_2025.zip'))
    build(parser.parse_args().destination)
