"""
Tests del pre-etiquetado por BPM (core/autotag.py).

El módulo es lógica pura salvo `aplicar_propuestas`, que sí toca el
repositorio y usa el fixture `repo` de conftest.
"""

import pytest

from core.autotag import (
    normalizar_bpm, tag_de_energia, tag_de_momento,
    proponer_tags_para_track, proponer_tags, aplicar_propuestas,
    PropuestaTags,
)


# ---------------------------------------------------------------------
# normalizar_bpm: corrección del error de octava
# ---------------------------------------------------------------------

def test_un_bpm_en_rango_se_deja_como_esta():
    assert normalizar_bpm(126.0) == 126.0
    assert normalizar_bpm(94.0) == 94.0
    assert normalizar_bpm(139.7) == 139.7


def test_un_bpm_a_la_mitad_se_dobla():
    """
    Caso real de la biblioteca: librosa detectó 63.0 y 69.8 en temas
    cuyo tempo real era 126 y 139.6 — valores muy frecuentes en esa
    misma biblioteca.
    """
    assert normalizar_bpm(63.0) == 126.0
    assert normalizar_bpm(69.8) == 139.6


def test_un_bpm_al_doble_se_parte():
    assert normalizar_bpm(250.0) == 125.0
    assert normalizar_bpm(360.0) == 90.0


def test_bpm_ausente_o_absurdo():
    assert normalizar_bpm(None) is None
    assert normalizar_bpm(0) is None
    assert normalizar_bpm(-120) is None
    assert normalizar_bpm("no es un número") is None


def test_un_bpm_disparatado_no_cuelga_el_bucle():
    """
    Un valor imposible no puede dejar el bucle de corrección dando
    vueltas: se descarta y punto.
    """
    assert normalizar_bpm(0.0001) is None
    assert normalizar_bpm(10 ** 9) is None


# ---------------------------------------------------------------------
# Rangos
# ---------------------------------------------------------------------

@pytest.mark.parametrize("bpm,esperado", [
    (100.0, "low-energy"),
    (117.9, "low-energy"),
    (118.0, "medium-energy"),
    (124.5, "medium-energy"),
    (127.9, "medium-energy"),
    (128.0, "high-energy"),
    (139.7, "high-energy"),
])
def test_tag_de_energia_por_rango(bpm, esperado):
    assert tag_de_energia(bpm) == esperado


@pytest.mark.parametrize("bpm,esperado", [
    (100.0, "warm-up"),
    (119.9, "warm-up"),
    (130.0, "peak-time"),
    (139.7, "peak-time"),
])
def test_tag_de_momento_en_los_extremos(bpm, esperado):
    assert tag_de_momento(bpm) == esperado


@pytest.mark.parametrize("bpm", [120.0, 124.5, 126.0, 129.9])
def test_la_zona_intermedia_no_propone_momento(bpm):
    """
    Un tema a 125 puede abrir o cerrar según con qué se rodee. Mejor no
    proponer nada que rellenar con una suposición que habrá que
    corregir a mano.
    """
    assert tag_de_momento(bpm) is None


def test_sin_bpm_no_hay_tags():
    assert tag_de_energia(None) is None
    assert tag_de_momento(None) is None


# ---------------------------------------------------------------------
# Propuesta por track
# ---------------------------------------------------------------------

def test_propuesta_de_un_track_rapido(make_track):
    track = make_track(bpm=132.0)
    track.id = 7

    propuesta = proponer_tags_para_track(track)

    assert propuesta.track_id == 7
    assert set(propuesta.tags) == {"high-energy", "peak-time"}
    assert propuesta.bpm_normalizado == 132.0
    assert propuesta.bpm_corregido is False


def test_propuesta_de_un_track_con_bpm_a_la_mitad(make_track):
    track = make_track(bpm=63.0)
    track.id = 1

    propuesta = proponer_tags_para_track(track)

    assert propuesta.bpm_normalizado == 126.0
    assert propuesta.bpm_corregido is True
    assert propuesta.descripcion_bpm() == "63 → 126"
    assert "medium-energy" in propuesta.tags


def test_un_track_sin_bpm_no_genera_propuesta(make_track):
    track = make_track(bpm=None)
    track.id = 1

    assert proponer_tags_para_track(track) is None


def test_no_se_propone_energia_si_el_usuario_ya_la_decidio(make_track):
    """
    Lo que ha decidido el usuario a mano manda sobre lo que deduzca el
    tempo.
    """
    track = make_track(bpm=132.0)
    track.id = 1

    propuesta = proponer_tags_para_track(track, tags_actuales=["low-energy"])

    assert propuesta.tags == ["peak-time"]


def test_no_se_propone_nada_si_ambas_categorias_estan_decididas(make_track):
    track = make_track(bpm=132.0)
    track.id = 1

    propuesta = proponer_tags_para_track(
        track, tags_actuales=["low-energy", "closing"]
    )

    assert propuesta is None


def test_los_tags_de_otras_categorias_no_bloquean_la_propuesta(make_track):
    """
    Tener 'dark' (mood) no dice nada sobre energía ni momento.
    """
    track = make_track(bpm=132.0)
    track.id = 1

    propuesta = proponer_tags_para_track(track, tags_actuales=["dark"])

    assert set(propuesta.tags) == {"high-energy", "peak-time"}


def test_nunca_se_propone_mood_ni_atmosphere(make_track):
    """
    El tempo no distingue un tema oscuro de uno luminoso; inventarlo
    sería peor que dejarlo vacío.
    """
    for bpm in (95.0, 124.0, 138.0):
        track = make_track(bpm=bpm)
        track.id = 1
        propuesta = proponer_tags_para_track(track)
        if propuesta is None:
            continue
        for tag in propuesta.tags:
            assert tag in {
                "low-energy", "medium-energy", "high-energy",
                "warm-up", "peak-time",
            }


# ---------------------------------------------------------------------
# Propuesta para la biblioteca entera
# ---------------------------------------------------------------------

def test_proponer_tags_salta_los_que_no_aportan(make_track):
    con_bpm = make_track(bpm=132.0)
    con_bpm.id = 1
    sin_bpm = make_track(bpm=None)
    sin_bpm.id = 2
    ya_etiquetado = make_track(bpm=132.0, tags=["high-energy", "peak-time"])
    ya_etiquetado.id = 3

    propuestas = proponer_tags([con_bpm, sin_bpm, ya_etiquetado])

    assert [p.track_id for p in propuestas] == [1]


# ---------------------------------------------------------------------
# Aplicar
# ---------------------------------------------------------------------

def test_aplicar_propuestas_anade_los_tags(repo, make_track):
    t = make_track(bpm=132.0)
    repo.save(t)
    guardado = repo.find_existing(t.artist, t.title, t.version)

    propuesta = PropuestaTags(
        track_id=guardado.id, tags=["high-energy", "peak-time"]
    )

    tocados = aplicar_propuestas(repo, [propuesta])

    assert tocados == 1
    assert set(repo.get_tags_for_track(guardado.id)) == {"high-energy", "peak-time"}


def test_aplicar_propuestas_no_borra_los_tags_que_ya_habia(repo, make_track):
    """
    Una propuesta suma; nunca reemplaza lo que el usuario puso a mano.
    """
    t = make_track(bpm=132.0)
    repo.save(t)
    guardado = repo.find_existing(t.artist, t.title, t.version)
    repo.set_tags_for_track(guardado.id, ["dark", "hypnotic"])

    aplicar_propuestas(
        repo, [PropuestaTags(track_id=guardado.id, tags=["high-energy"])]
    )

    assert set(repo.get_tags_for_track(guardado.id)) == {
        "dark", "hypnotic", "high-energy"
    }


def test_aplicar_una_propuesta_vacia_no_toca_nada(repo, make_track):
    t = make_track()
    repo.save(t)
    guardado = repo.find_existing(t.artist, t.title, t.version)

    tocados = aplicar_propuestas(repo, [PropuestaTags(track_id=guardado.id, tags=[])])

    assert tocados == 0
    assert repo.get_tags_for_track(guardado.id) == []
