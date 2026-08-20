from core.paths import get_data_dir

ROOT = get_data_dir()

DATABASE_PATH = ROOT / "database" / "tracks.db"

OUTPUT_FOLDER = ROOT / "output"

EXCEL_PATH = OUTPUT_FOLDER / "playlist.xlsx"

# Nos aseguramos de que las carpetas existen antes de que nada
# intente leer o escribir en ellas.
DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

APP_NAME = "Selektor"

VERSION = "0.1.0"
