from pathlib import Path
import json
import os

PROJECT_ROOT = Path(__file__).resolve().parent
CONFIG = json.loads((PROJECT_ROOT / "project_config.json").read_text(encoding="utf-8"))
DATA_DIR = Path(os.environ.get("VIC_DATA_ROOT", PROJECT_ROOT / CONFIG["data_directory"])).resolve()
OUTPUT_DIR = (PROJECT_ROOT / CONFIG["output_directory"]).resolve()
ARCHIVE_OUTPUT_DIR = OUTPUT_DIR / "archive"
INTERMEDIATE_OUTPUT_DIR = OUTPUT_DIR / "intermediate"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

INTERMEDIATE_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
