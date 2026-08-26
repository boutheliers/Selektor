"""
core/user_config.py

Gestiona la configuración específica de cada usuario (tokens de API,
preferencias, etc.), separada del código de la aplicación.

Ningún token real debe ir dentro del .exe distribuido: cada usuario
introduce el suyo la primera vez que lo necesita, y este módulo lo
guarda en su carpeta de datos persistente (ver paths.py).
"""

import json
from core.paths import get_config_path


def load_user_config() -> dict:
    config_path = get_config_path()

    if not config_path.exists():
        return {}

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}


def save_user_config(data: dict) -> None:
    config_path = get_config_path()

    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def _ask_console() -> str:
    print("\nPara buscar sellos y catálogos en Discogs necesitas un token personal.")
    print("Puedes crear uno gratis en: https://www.discogs.com/settings/developers\n")
    return input("Pega aquí tu token de Discogs (o pulsa Enter para omitir): ").strip()


def get_discogs_token(asker=None) -> str:
    """
    Devuelve el token de Discogs del usuario. Si no existe todavía,
    lo pide una vez y lo guarda para futuras ejecuciones.

    Por defecto lo pide por consola. Si se le pasa una función
    "asker" (por ejemplo, una que abra una ventana emergente en la
    GUI), la usa en su lugar.
    """
    config = load_user_config()
    token = config.get("discogs_token", "").strip()

    if token:
        return token

    if asker is None:
        asker = _ask_console

    token = (asker() or "").strip()

    if token:
        config["discogs_token"] = token
        save_user_config(config)

    return token
