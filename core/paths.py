"""
core/paths.py

Centraliza las rutas de datos de la aplicación.

- Si TrackCollector se ejecuta como script (py app.py), los datos se
  guardan dentro del propio proyecto, exactamente como hasta ahora.
- Si se ejecuta como .exe empaquetado con PyInstaller (--onefile), los
  datos se guardan en una carpeta persistente del usuario (%APPDATA%
  en Windows, ~/Library/Application Support en macOS, ~/.local/share
  en Linux), para que no se pierdan al cerrar el programa.
"""

import sys
import os
from pathlib import Path

APP_NAME = "Selektor"


def is_frozen() -> bool:
    """True si el programa se está ejecutando como .exe empaquetado."""
    return getattr(sys, "frozen", False)


def get_data_dir() -> Path:
    """
    Devuelve la carpeta donde deben vivir la base de datos, la config
    de usuario y las descargas. Se crea automáticamente si no existe.
    """
    if not is_frozen():
        # Modo desarrollo: carpeta del proyecto, como siempre.
        data_dir = Path(__file__).resolve().parent.parent
    else:
        # Modo .exe: carpeta persistente del usuario, fuera del
        # directorio temporal donde PyInstaller extrae el programa.
        if sys.platform == "win32":
            root = os.environ.get("APPDATA", str(Path.home()))
        elif sys.platform == "darwin":
            root = str(Path.home() / "Library" / "Application Support")
        else:
            root = os.environ.get(
                "XDG_DATA_HOME", str(Path.home() / ".local" / "share")
            )
        data_dir = Path(root) / APP_NAME

    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


def get_database_path() -> Path:
    path = get_data_dir() / "database"
    path.mkdir(exist_ok=True)
    return path / "tracks.db"


def get_output_dir() -> Path:
    path = get_data_dir() / "output"
    path.mkdir(exist_ok=True)
    return path


def get_downloads_dir() -> Path:
    path = get_data_dir() / "downloads"
    path.mkdir(exist_ok=True)
    return path


def get_config_path() -> Path:
    return get_data_dir() / "user_config.json"


def get_i18n_dir() -> Path:
    """
    Carpeta con los ficheros de traducción (i18n/es.json, en.json...).

    Son datos del programa, no del usuario: viven junto al código, y en
    el .exe los extrae PyInstaller a sys._MEIPASS igual que el icono.
    Por eso NO usa get_data_dir(), que apunta a %APPDATA%.
    """

    if is_frozen():
        base_dir = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    else:
        base_dir = Path(__file__).resolve().parent.parent

    return base_dir / "i18n"


def get_icon_path() -> Path:
    """
    Ruta al icono de la app (assets/icono.ico), tanto en modo
    desarrollo como empaquetado. En el .exe, PyInstaller extrae los
    "datas" declarados en Selektor.spec a una carpeta temporal
    (sys._MEIPASS) distinta de donde vive el .exe; en modo script,
    "assets" está junto al resto del proyecto.
    """
    if is_frozen():
        base_dir = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    else:
        base_dir = Path(__file__).resolve().parent.parent
    return base_dir / "assets" / "icono.ico"
