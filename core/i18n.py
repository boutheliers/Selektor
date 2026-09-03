"""
Traducción de la interfaz.

Cómo se usa
-----------
    from core.i18n import t
    boton = QPushButton(t("Guardar"))
    print(t("Descargados: {n}/{total}", n=3, total=5))

**La clave es el texto en español.** No hay que inventar identificadores
para 265 cadenas, el código sigue leyéndose (`t("Guardar")` se entiende;
`t("btn.save.main")` no), y si a un idioma le falta una entrada la app
enseña el español en vez de un código feo o un hueco vacío.

El precio es que cambiar el texto español rompe la búsqueda en los otros
idiomas. Por eso existe `claves_sin_traducir()`, y un test que falla si
alguna traducción se queda coja: con 265 cadenas por 2 idiomas, ese test
es lo único que evita que se cuele media pantalla en español dentro del
italiano.

A diferencia de `tr()` de Qt, `t()` funciona en cualquier parte —
también en `gui/acciones.py` o en `core/`, que no son widgets.
"""

import json

from core.paths import get_i18n_dir
from core.user_config import load_user_config, save_user_config

IDIOMA_POR_DEFECTO = "es"

IDIOMAS = {
    "es": "Español",
    "en": "English",
    "it": "Italiano",
}

CLAVE_IDIOMA = "idioma"

# Traducciones cargadas del idioma activo: {texto en español: traducción}
_traducciones = {}
_idioma_actual = IDIOMA_POR_DEFECTO


def idiomas_disponibles() -> dict:
    return dict(IDIOMAS)


def get_idioma() -> str:
    """Idioma activo en esta sesión."""
    return _idioma_actual


def get_idioma_guardado() -> str:
    """El que el usuario dejó elegido, o el de por defecto."""

    codigo = (load_user_config().get(CLAVE_IDIOMA) or "").strip()
    return codigo if codigo in IDIOMAS else IDIOMA_POR_DEFECTO


def set_idioma_guardado(codigo: str) -> None:
    """
    Guarda la preferencia. NO cambia el idioma de la sesión en curso: el
    cambio se aplica al reabrir la app, y así ninguna pantalla se queda a
    medio traducir por haberse construido antes del cambio.
    """

    if codigo not in IDIOMAS:
        raise ValueError(f"Idioma desconocido: {codigo!r}. Debe ser uno de {sorted(IDIOMAS)}")

    config = load_user_config()
    config[CLAVE_IDIOMA] = codigo
    save_user_config(config)


def ruta_de_idioma(codigo: str):
    return get_i18n_dir() / f"{codigo}.json"


def cargar_traducciones(codigo: str) -> dict:
    """
    Lee el fichero de un idioma. Devuelve {} si no existe o está roto:
    una traducción corrupta debe dejar la app en español, nunca impedir
    que arranque.
    """

    if codigo == IDIOMA_POR_DEFECTO:
        return {}

    ruta = ruta_de_idioma(codigo)

    if not ruta.exists():
        return {}

    try:
        with open(ruta, "r", encoding="utf-8") as f:
            datos = json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}

    return datos if isinstance(datos, dict) else {}


def activar_idioma(codigo: str = None) -> str:
    """
    Carga el idioma indicado (o el guardado por el usuario) y lo deja
    activo. Se llama una vez al arrancar la app.
    """

    global _traducciones, _idioma_actual

    if codigo is None:
        codigo = get_idioma_guardado()

    if codigo not in IDIOMAS:
        codigo = IDIOMA_POR_DEFECTO

    _idioma_actual = codigo
    _traducciones = cargar_traducciones(codigo)

    return codigo


def t(texto: str, **valores) -> str:
    """
    Traduce 'texto' al idioma activo. Si no hay traducción, devuelve el
    original en español: es mucho mejor una frase sin traducir que un
    hueco o un identificador técnico.

    Los valores con nombre se sustituyen con format():
        t("Descargados: {n}/{total}", n=3, total=5)
    """

    traducido = _traducciones.get(texto, texto)

    if not valores:
        return traducido

    try:
        return traducido.format(**valores)
    except (KeyError, IndexError):
        # Una traducción con marcadores mal escritos no puede reventar
        # la app: se cae al original, que sí los tiene bien.
        try:
            return texto.format(**valores)
        except (KeyError, IndexError):
            return traducido


def claves_sin_traducir(codigo: str, claves) -> list[str]:
    """
    De 'claves' (los textos que usa el código), cuáles faltan en ese
    idioma. Es lo que consume el test de cobertura.
    """

    traducciones = cargar_traducciones(codigo)
    return sorted(c for c in claves if c not in traducciones)


def claves_sobrantes(codigo: str, claves) -> list[str]:
    """
    Traducciones que ya no corresponden a ningún texto del código —
    normalmente, restos de una frase que se reescribió en español y se
    quedó huérfana.
    """

    traducciones = cargar_traducciones(codigo)
    return sorted(k for k in traducciones if k not in set(claves))
