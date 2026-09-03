"""
Tests de la traducción de la interfaz.

El más importante de todos es el de cobertura: con 176 cadenas por 2
idiomas, es lo único que evita que se cuele media pantalla en español
dentro del italiano sin que nadie se entere.
"""

import ast
import re
import json
import pathlib

import pytest

from core import i18n
from core.i18n import (
    t, IDIOMAS, IDIOMA_POR_DEFECTO, activar_idioma, cargar_traducciones,
    get_idioma, get_idioma_guardado, set_idioma_guardado,
    claves_sin_traducir, claves_sobrantes, ruta_de_idioma,
)

RAIZ = pathlib.Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def volver_al_espanol():
    """Ningún test puede dejar la app en otro idioma para el siguiente."""
    yield
    activar_idioma(IDIOMA_POR_DEFECTO)


# ---------------------------------------------------------------------
# Extracción de claves del código
# ---------------------------------------------------------------------

class _BuscadorT(ast.NodeVisitor):
    def __init__(self):
        self.claves = []

    def visit_Call(self, node):
        func = node.func
        nombre = func.id if isinstance(func, ast.Name) else getattr(func, "attr", None)
        if nombre == "t":
            for arg in node.args:
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    self.claves.append(arg.value)
        self.generic_visit(node)


def claves_usadas_en_el_codigo():
    """
    Todos los textos que el código pasa a t(), más las cabeceras de tabla
    que se traducen recorriendo las constantes COLUMNAS*.
    """

    claves = set()

    for carpeta in ("gui", "core"):
        for ruta in (RAIZ / carpeta).glob("*.py"):
            arbol = ast.parse(ruta.read_text(encoding="utf-8-sig"))

            buscador = _BuscadorT()
            buscador.visit(arbol)
            claves.update(buscador.claves)

            for nodo in ast.walk(arbol):
                if not isinstance(nodo, ast.Assign):
                    continue
                for destino in nodo.targets:
                    if not (isinstance(destino, ast.Name)
                            and destino.id.startswith("COLUMNAS")):
                        continue
                    if not isinstance(nodo.value, ast.List):
                        continue
                    for elemento in nodo.value.elts:
                        if isinstance(elemento, ast.Constant) and isinstance(elemento.value, str):
                            claves.add(elemento.value)
                        elif isinstance(elemento, ast.Tuple) and elemento.elts:
                            primero = elemento.elts[0]
                            if isinstance(primero, ast.Constant) and isinstance(primero.value, str):
                                claves.add(primero.value)

    return claves


# ---------------------------------------------------------------------
# Cobertura: el test que de verdad importa
# ---------------------------------------------------------------------

IDIOMAS_TRADUCIDOS = [c for c in IDIOMAS if c != IDIOMA_POR_DEFECTO]


@pytest.mark.parametrize("codigo", IDIOMAS_TRADUCIDOS)
def test_no_falta_ninguna_cadena_por_traducir(codigo):
    faltan = claves_sin_traducir(codigo, claves_usadas_en_el_codigo())

    assert not faltan, (
        f"{len(faltan)} cadenas sin traducir en {codigo}.json:\n"
        + "\n".join(f"  - {c!r}" for c in faltan[:20])
    )


@pytest.mark.parametrize("codigo", IDIOMAS_TRADUCIDOS)
def test_no_sobran_traducciones_huerfanas(codigo):
    """
    Una traducción que ya no corresponde a ningún texto del código suele
    ser el rastro de una frase que se reescribió en español y dejó atrás
    su versión traducida.
    """
    sobran = claves_sobrantes(codigo, claves_usadas_en_el_codigo())

    assert not sobran, (
        f"{len(sobran)} traducciones huérfanas en {codigo}.json:\n"
        + "\n".join(f"  - {c!r}" for c in sobran[:20])
    )


@pytest.mark.parametrize("codigo", IDIOMAS_TRADUCIDOS)
def test_los_ficheros_de_idioma_existen_y_son_json_valido(codigo):
    ruta = ruta_de_idioma(codigo)

    assert ruta.exists(), f"falta {ruta}"

    datos = json.loads(ruta.read_text(encoding="utf-8"))
    assert isinstance(datos, dict)
    assert datos


def _palabras_traducibles(texto):
    """
    Letras que quedan al quitar los marcadores {…}. Sirve para no
    confundir "{etiqueta} ({actual}/{total})" —que es correcto dejar
    igual, porque no tiene ni una palabra— con una frase olvidada.
    """
    sin_marcadores = re.sub(r"\{[^}]*\}", "", texto)
    return sum(1 for c in sin_marcadores if c.isalpha())


@pytest.mark.parametrize("codigo", IDIOMAS_TRADUCIDOS)
def test_ninguna_traduccion_se_deja_el_texto_en_espanol(codigo):
    """
    Una entrada idéntica al original suele ser un olvido. Se permiten
    los símbolos, los nombres propios y las cadenas que son solo
    marcadores, que es correcto no traducir.
    """
    traducciones = cargar_traducciones(codigo)

    iguales = [
        clave for clave, valor in traducciones.items()
        if clave == valor and _palabras_traducibles(clave) > 12
    ]

    assert not iguales, f"sin traducir de verdad en {codigo}.json: {iguales}"


# ---------------------------------------------------------------------
# t()
# ---------------------------------------------------------------------

def test_en_espanol_devuelve_el_texto_tal_cual():
    activar_idioma("es")

    assert t("Guardar") == "Guardar"
    assert get_idioma() == "es"


def test_traduce_al_idioma_activo():
    activar_idioma("en")
    assert t("Guardar") == "Save"

    activar_idioma("it")
    assert t("Guardar") == "Salva"


def test_una_cadena_sin_traduccion_cae_al_espanol():
    """
    Mucho mejor una frase sin traducir que un hueco o un identificador
    técnico en mitad de la pantalla.
    """
    activar_idioma("en")

    assert t("Un texto que no está en ningún diccionario") == \
        "Un texto que no está en ningún diccionario"


def test_los_valores_con_nombre_se_sustituyen():
    activar_idioma("es")

    assert t("Descargados: {n}/{total}", n=3, total=5) == "Descargados: 3/5"


def test_una_traduccion_con_marcadores_rotos_no_revienta(monkeypatch):
    """
    Un fallo de traducción no puede tumbar la app: se cae al original,
    que sí tiene los marcadores bien.
    """
    monkeypatch.setattr(i18n, "_traducciones", {"Hola {nombre}": "Ciao {nome}"})

    assert i18n.t("Hola {nombre}", nombre="Enrique") == "Hola Enrique"


def test_un_idioma_desconocido_cae_al_espanol():
    assert activar_idioma("klingon") == IDIOMA_POR_DEFECTO


def test_una_traduccion_corrupta_no_impide_arrancar(tmp_path, monkeypatch):
    """
    Un JSON roto deja la app en español; nunca impide que abra.
    """
    monkeypatch.setattr(i18n, "get_i18n_dir", lambda: tmp_path)
    (tmp_path / "en.json").write_text("{esto no es json", encoding="utf-8")

    assert cargar_traducciones("en") == {}


# ---------------------------------------------------------------------
# Preferencia guardada
# ---------------------------------------------------------------------

def test_por_defecto_el_idioma_es_espanol(tmp_data_dir):
    assert get_idioma_guardado() == "es"


def test_el_idioma_elegido_se_recuerda(tmp_data_dir):
    set_idioma_guardado("it")

    assert get_idioma_guardado() == "it"


def test_guardar_un_idioma_invalido_es_un_error(tmp_data_dir):
    with pytest.raises(ValueError):
        set_idioma_guardado("klingon")


def test_guardar_la_preferencia_no_cambia_la_sesion_en_curso(tmp_data_dir):
    """
    El cambio se aplica al reabrir: si cambiara al vuelo, las pantallas
    ya construidas se quedarían a medio traducir.
    """
    activar_idioma("es")

    set_idioma_guardado("en")

    assert get_idioma() == "es"
    assert t("Guardar") == "Guardar"
