"""
Tests de los modelos de la V3: Venue y Set.

Son dataclasses sin dependencias externas, asi que se prueban
aisladas, sin base de datos ni Qt.
"""

import pytest

from models.venue import Venue, normalizar_nombre_lugar
from models.set import (
    Set, SetTrack,
    ESTADOS, ESTADO_PLANIFICADO, ESTADO_EN_CURSO, ESTADO_TOCADO,
)


# ---------------------------------------------------------------------
# normalizar_nombre_lugar
# ---------------------------------------------------------------------

def test_normalizar_ignora_mayusculas_y_espacios():
    assert normalizar_nombre_lugar("Razzmatazz") == "razzmatazz"
    assert normalizar_nombre_lugar("  razzmatazz  ") == "razzmatazz"
    assert normalizar_nombre_lugar("RAZZMATAZZ") == "razzmatazz"


def test_normalizar_ignora_acentos():
    assert normalizar_nombre_lugar("El Sótano") == normalizar_nombre_lugar("El Sotano")


def test_normalizar_colapsa_espacios_interiores():
    assert normalizar_nombre_lugar("Sala   Apolo") == "sala apolo"


def test_normalizar_no_fusiona_salas_realmente_distintas():
    """
    "Razzmatazz 2" es otra sala dentro del mismo edificio, no una
    errata: no debe colapsar con "Razzmatazz".
    """
    assert normalizar_nombre_lugar("Razzmatazz 2") != normalizar_nombre_lugar("Razzmatazz")


def test_normalizar_vacio():
    assert normalizar_nombre_lugar("") == ""
    assert normalizar_nombre_lugar(None) == ""


# ---------------------------------------------------------------------
# Venue
# ---------------------------------------------------------------------

def test_venue_clave_usa_el_nombre_normalizado():
    assert Venue(name="  Sala Apolo ").clave == "sala apolo"


def test_venue_display_name_incluye_ciudad_si_la_hay():
    assert Venue(name="Apolo", city="Barcelona").display_name() == "Apolo (Barcelona)"
    assert Venue(name="Apolo").display_name() == "Apolo"


# ---------------------------------------------------------------------
# Set: duracion
# ---------------------------------------------------------------------

def test_duracion_dentro_del_mismo_dia():
    s = Set(start_time="22:00", end_time="23:30")
    assert s.duracion_minutos() == 90
    assert s.duracion_horas() == 1.5


def test_duracion_cruzando_medianoche():
    """
    El caso normal en este dominio: un set de 02:00 a 06:00 dura 4
    horas, no menos veinte.
    """
    s = Set(start_time="02:00", end_time="06:00")
    assert s.duracion_minutos() == 240
    assert s.duracion_horas() == 4.0


def test_duracion_empezando_antes_de_medianoche():
    s = Set(start_time="23:00", end_time="03:00")
    assert s.duracion_minutos() == 240


def test_duracion_de_24_horas_si_las_horas_coinciden():
    """
    Mismo inicio que fin se interpreta como un dia entero, no como
    cero: nadie planifica un set de duracion nula.
    """
    s = Set(start_time="02:00", end_time="02:00")
    assert s.duracion_minutos() == 24 * 60


@pytest.mark.parametrize("inicio,fin", [
    ("", "06:00"),
    ("02:00", ""),
    ("", ""),
    ("no es una hora", "06:00"),
    ("25:00", "06:00"),
    ("02:70", "06:00"),
])
def test_duracion_es_none_si_faltan_o_fallan_las_horas(inicio, fin):
    """
    Un set a medio planificar es normal: no debe reventar por no
    tener la hora puesta todavia.
    """
    s = Set(start_time=inicio, end_time=fin)
    assert s.duracion_minutos() is None
    assert s.duracion_horas() is None


# ---------------------------------------------------------------------
# Set: estado
# ---------------------------------------------------------------------

def test_un_set_nace_planificado():
    assert Set().status == ESTADO_PLANIFICADO
    assert Set().esta_planificado() is True


def test_helpers_de_estado():
    assert Set(status=ESTADO_EN_CURSO).esta_en_curso() is True
    assert Set(status=ESTADO_TOCADO).esta_tocado() is True
    assert Set(status=ESTADO_TOCADO).esta_planificado() is False


def test_el_ciclo_de_vida_tiene_los_tres_estados_en_orden():
    assert ESTADOS == (ESTADO_PLANIFICADO, ESTADO_EN_CURSO, ESTADO_TOCADO)


def test_display_name_del_set():
    assert Set(date="2026-09-12", name="Nitsa").display_name() == "2026-09-12 — Nitsa"
    assert Set(date="2026-09-12").display_name() == "2026-09-12"
    assert Set().display_name() == "(set sin título)"


# ---------------------------------------------------------------------
# SetTrack
# ---------------------------------------------------------------------

def test_set_track_nace_sin_pinchar_y_sin_improvisar():
    st = SetTrack(set_id=1, track_id=2)
    assert st.played is False
    assert st.improvised is False
    assert st.played_at == ""
