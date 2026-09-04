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

# Se usa en el titulo de la ventana, en el asunto de los reportes del
# buzon de incidencias y en el nombre de la version empaquetada. Subirla
# es parte de cerrar una version, no un detalle cosmetico: un reporte que
# dice "0.1.0" no sirve para saber que codigo estaba corriendo.
VERSION = "3.0.0"
