from pathlib import Path
import csv
from zipfile import ZipFile

def validate_scada_layout(path):
    with ZipFile(Path(path)) as archive:
        members = [name for name in archive.namelist() if name.lower().endswith(".csv")]
        if len(members) != 1:
            raise ValueError("Expected exactly one CSV member in SCADA archive.")
        with archive.open(members[0]) as stream:
            import io
            reader = csv.reader(io.TextIOWrapper(stream, encoding="utf-8-sig"))
            for row in reader:
                if row and row[0] == "I" and len(row) >= 7:
                    if row[1:3] != ["DISPATCH", "UNIT_SCADA"]:
                        continue
                    if row[4:7] != ["SETTLEMENTDATE", "DUID", "SCADAVALUE"]:
                        raise ValueError(f"SCADA layout changed: {row[4:7]}")
                    return
    raise ValueError("No expected DISPATCH/UNIT_SCADA I-row found.")
