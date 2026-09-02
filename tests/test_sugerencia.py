"""
Tests del motor de sugerencia (core/sugerencia.py).

Lógica pura: no toca base de datos ni Qt. Los tracks se construyen con
la factoría `make_track` de conftest, dándoles id a mano.
"""

from datetime import date

import pytest

from models.set import Set
from core.sugerencia import (
    perfil_de_noche, curva_objetivo, puntuar_track, sugerir_tracklist,
    penalizacion_por_repeticion, Fase,
    PUNTOS_MOMENT, PUNTOS_ENERGY, PUNTOS_FAVORITO, PENALIZACION_MISMO_ARTISTA,
)


@pytest.fixture
def hacer_track(make_track):
    """make_track con id, que es lo que el motor necesita."""
    contador = {"n": 0}

    def _hacer(**kwargs):
        contador["n"] += 1
        track = make_track(**kwargs)
        track.id = contador["n"]
        return track

    return _hacer


# ---------------------------------------------------------------------
# Perfil de la noche
# ---------------------------------------------------------------------

@pytest.mark.parametrize("hora,esperado", [
    ("22:00", "apertura"),
    ("23:30", "apertura"),
    ("00:00", "apertura"),
    ("01:00", "madrugada"),
    ("02:00", "madrugada"),
    ("03:59", "madrugada"),
    ("04:00", "afterhours"),
    ("06:00", "afterhours"),
])
def test_el_perfil_depende_de_la_hora_de_inicio(hora, esperado):
    assert perfil_de_noche(Set(start_time=hora)) == esperado


def test_sin_hora_de_inicio_se_asume_madrugada():
    assert perfil_de_noche(Set()) == "madrugada"
    assert perfil_de_noche(Set(start_time="no es una hora")) == "madrugada"


# ---------------------------------------------------------------------
# Curva objetivo
# ---------------------------------------------------------------------

def test_la_curva_reparte_toda_la_duracion_del_set():
    s = Set(start_time="02:00", end_time="06:00")

    fases = curva_objetivo(s)

    assert len(fases) == 4
    assert sum(f.minutos for f in fases) == pytest.approx(240)


def test_abrir_la_noche_dedica_mas_tiempo_al_warm_up_que_la_madrugada():
    """
    Cuatro horas abriendo a las 22:00 no se reparten como cuatro horas
    entrando a las 02:00.
    """
    apertura = curva_objetivo(Set(start_time="22:00", end_time="02:00"))
    madrugada = curva_objetivo(Set(start_time="02:00", end_time="06:00"))

    warm_apertura = sum(f.minutos for f in apertura if f.moment == "warm-up")
    warm_madrugada = sum(f.minutos for f in madrugada if f.moment == "warm-up")

    assert warm_apertura > warm_madrugada


def test_el_afterhours_tiene_su_propio_reparto():
    fases = curva_objetivo(Set(start_time="05:00", end_time="09:00"))

    momentos = {f.moment for f in fases}
    assert "afterhours" in momentos


def test_un_set_cruzando_medianoche_reparte_bien():
    fases = curva_objetivo(Set(start_time="23:00", end_time="03:00"))

    assert sum(f.minutos for f in fases) == pytest.approx(240)


def test_sin_horario_no_hay_curva():
    """
    Sin duración no hay nada que repartir, y rellenar con un valor
    inventado daría una propuesta con pinta de fiable que no lo es.
    """
    assert curva_objetivo(Set()) == []
    assert curva_objetivo(Set(start_time="02:00")) == []


# ---------------------------------------------------------------------
# Penalización por repetición
# ---------------------------------------------------------------------

@pytest.mark.parametrize("dias,esperado", [
    (0, 4.0), (30, 4.0),
    (31, 2.5), (90, 2.5),
    (120, 1.5), (180, 1.5),
    (200, 0.75), (365, 0.75),
    (400, 0.0),
])
def test_cuanto_mas_reciente_mas_penaliza(dias, esperado):
    assert penalizacion_por_repeticion(dias) == esperado


def test_una_fecha_desconocida_o_futura_no_penaliza():
    assert penalizacion_por_repeticion(None) == 0.0
    assert penalizacion_por_repeticion(-10) == 0.0


# ---------------------------------------------------------------------
# Puntuación
# ---------------------------------------------------------------------

FASE_PICO = Fase(nombre="Pico", moment="peak-time", energy="high-energy", minutos=60)


def test_el_momento_pesa_mas_que_la_energia(hacer_track):
    solo_momento = hacer_track(tags=["peak-time"], downloaded=True)
    solo_energia = hacer_track(tags=["high-energy"], downloaded=True)

    p_momento, _ = puntuar_track(solo_momento, FASE_PICO)
    p_energia, _ = puntuar_track(solo_energia, FASE_PICO)

    assert p_momento > p_energia
    assert p_momento - p_energia == pytest.approx(PUNTOS_MOMENT - PUNTOS_ENERGY)


def test_un_track_sin_tags_puntua_pero_no_queda_excluido(hacer_track):
    """
    En una biblioteca real media colección no tiene tags. Filtrarlos
    fuera dejaría el motor sin material.
    """
    sin_tags = hacer_track(tags=[], downloaded=True)

    puntuacion, _ = puntuar_track(sin_tags, FASE_PICO)

    assert puntuacion > 0


def test_el_rating_y_el_favorito_suman(hacer_track):
    normal = hacer_track(tags=["peak-time"], downloaded=True)
    querido = hacer_track(tags=["peak-time"], downloaded=True, rating=5, favorite=True)

    p_normal, _ = puntuar_track(normal, FASE_PICO)
    p_querido, motivos = puntuar_track(querido, FASE_PICO)

    assert p_querido > p_normal
    assert "favorito" in motivos


def test_un_track_sin_descargar_puntua_menos_y_lo_avisa(hacer_track):
    descargado = hacer_track(tags=["peak-time"], downloaded=True)
    sin_descargar = hacer_track(tags=["peak-time"], downloaded=False)

    p_ok, _ = puntuar_track(descargado, FASE_PICO)
    p_no, motivos = puntuar_track(sin_descargar, FASE_PICO)

    assert p_ok > p_no
    assert "sin descargar" in motivos


def test_repetir_artista_dentro_de_la_fase_penaliza(hacer_track):
    track = hacer_track(artist="Keita Sano", tags=["peak-time"], downloaded=True)

    sin_repetir, _ = puntuar_track(track, FASE_PICO)
    repitiendo, _ = puntuar_track(track, FASE_PICO, artistas_usados={"Keita Sano"})

    assert sin_repetir - repitiendo == pytest.approx(PENALIZACION_MISMO_ARTISTA)


def test_lo_pinchado_hace_poco_en_esa_sala_penaliza_y_lo_explica(hacer_track):
    track = hacer_track(tags=["peak-time"], downloaded=True)

    limpio, _ = puntuar_track(track, FASE_PICO)
    repetido, motivos = puntuar_track(
        track, FASE_PICO,
        pinchados={track.id: "2026-05-01"},
        referencia=date(2026, 5, 15),
    )

    assert repetido < limpio
    assert any("ya sonó aquí" in m for m in motivos)


def test_lo_pinchado_hace_mucho_ya_no_penaliza(hacer_track):
    track = hacer_track(tags=["peak-time"], downloaded=True)

    limpio, _ = puntuar_track(track, FASE_PICO)
    antiguo, _ = puntuar_track(
        track, FASE_PICO,
        pinchados={track.id: "2023-01-01"},
        referencia=date(2026, 5, 15),
    )

    assert antiguo == limpio


def test_una_energia_lejana_resta_mas_que_una_cercana(hacer_track):
    baja = hacer_track(tags=["peak-time", "low-energy"], downloaded=True)
    media = hacer_track(tags=["peak-time", "medium-energy"], downloaded=True)
    alta = hacer_track(tags=["peak-time", "high-energy"], downloaded=True)

    p_baja, _ = puntuar_track(baja, FASE_PICO)
    p_media, _ = puntuar_track(media, FASE_PICO)
    p_alta, _ = puntuar_track(alta, FASE_PICO)

    assert p_alta > p_media > p_baja


def test_un_track_sin_etiqueta_de_energia_no_resta(hacer_track):
    """
    No saber si encaja no es lo mismo que saber que no encaja.
    """
    sin_energia = hacer_track(tags=["peak-time"], downloaded=True)
    energia_opuesta = hacer_track(tags=["peak-time", "low-energy"], downloaded=True)

    p_sin, _ = puntuar_track(sin_energia, FASE_PICO)
    p_opuesta, _ = puntuar_track(energia_opuesta, FASE_PICO)

    assert p_sin > p_opuesta


def test_el_ambiente_afin_suma_un_poco(hacer_track):
    neutro = hacer_track(tags=["peak-time"], downloaded=True)
    oscuro = hacer_track(tags=["peak-time", "dark"], downloaded=True)

    p_neutro, _ = puntuar_track(neutro, FASE_PICO)
    p_oscuro, _ = puntuar_track(oscuro, FASE_PICO)

    assert p_oscuro > p_neutro
    assert p_oscuro - p_neutro < PUNTOS_ENERGY  # es una pista, no una regla


# ---------------------------------------------------------------------
# Propuesta completa
# ---------------------------------------------------------------------

def _biblioteca(hacer_track, n=40):
    tracks = []
    plantillas = [
        (["warm-up", "low-energy"], 360),
        (["warm-up", "medium-energy"], 380),
        (["peak-time", "high-energy"], 400),
        (["peak-time", "medium-energy"], 420),
        (["closing", "medium-energy"], 440),
        ([], 400),
    ]
    for i in range(n):
        tags, dur = plantillas[i % len(plantillas)]
        tracks.append(hacer_track(
            artist=f"Artista {i}", tags=list(tags),
            duration=dur, downloaded=True,
        ))
    return tracks


def test_la_propuesta_cubre_la_duracion_del_set(hacer_track):
    # 4 h con temas de ~6-7 min mezclados piden del orden de 42 temas:
    # con una biblioteca de 40 no se puede cubrir, y es correcto que no
    # se cubra (ver el test de biblioteca pequeña).
    biblioteca = _biblioteca(hacer_track, n=90)
    s = Set(start_time="02:00", end_time="06:00", date="2026-09-12")

    propuesta = sugerir_tracklist(s, biblioteca)

    assert propuesta
    minutos = sum((t.track.duration or 400) * 0.85 for t in propuesta) / 60
    assert minutos >= 240


def test_la_propuesta_recorre_los_cuatro_tramos_en_orden(hacer_track):
    biblioteca = _biblioteca(hacer_track, n=60)
    s = Set(start_time="02:00", end_time="06:00")

    propuesta = sugerir_tracklist(s, biblioteca)

    fases = []
    for sugerido in propuesta:
        if not fases or fases[-1] != sugerido.fase:
            fases.append(sugerido.fase)

    assert fases == ["Entrada", "Subida", "Pico", "Cierre"]


def test_ningun_track_se_repite_en_la_propuesta(hacer_track):
    biblioteca = _biblioteca(hacer_track, n=60)
    s = Set(start_time="02:00", end_time="06:00")

    propuesta = sugerir_tracklist(s, biblioteca)
    ids = [t.track.id for t in propuesta]

    assert len(ids) == len(set(ids))


def test_la_propuesta_es_determinista(hacer_track):
    """
    Dos ejecuciones sobre los mismos datos tienen que dar lo mismo, o no
    se puede razonar sobre la propuesta ni testearla.
    """
    biblioteca = _biblioteca(hacer_track, n=30)
    s = Set(start_time="02:00", end_time="04:00")

    primera = [t.track.id for t in sugerir_tracklist(s, biblioteca)]
    segunda = [t.track.id for t in sugerir_tracklist(s, biblioteca)]

    assert primera == segunda


def _proporcion_con_tag(propuesta, fase, tag):
    de_la_fase = [t for t in propuesta if t.fase == fase]
    if not de_la_fase:
        return 0.0
    return sum(1 for t in de_la_fase if tag in t.track.tags) / len(de_la_fase)


def test_el_pico_concentra_los_tracks_de_alta_energia(hacer_track):
    """
    La afirmación que de verdad importa: la alta energía se concentra en
    el pico y no se gasta en la entrada.
    """
    biblioteca = _biblioteca(hacer_track, n=90)
    s = Set(start_time="02:00", end_time="06:00")

    propuesta = sugerir_tracklist(s, biblioteca)

    en_pico = _proporcion_con_tag(propuesta, "Pico", "high-energy")
    en_entrada = _proporcion_con_tag(propuesta, "Entrada", "high-energy")

    assert en_pico > en_entrada


def test_los_bombazos_no_se_gastan_en_el_warm_up(hacer_track):
    """
    Sin la penalización por energía fuera de sitio, los tramos de antes
    se comen los temas más potentes y al pico llega lo que ha sobrado.
    """
    biblioteca = _biblioteca(hacer_track, n=90)
    s = Set(start_time="22:00", end_time="02:00")

    propuesta = sugerir_tracklist(s, biblioteca)

    en_apertura = _proporcion_con_tag(propuesta, "Apertura", "high-energy")
    assert en_apertura < 0.2


def test_lo_pinchado_hace_poco_en_la_sala_cae_en_la_propuesta(hacer_track):
    biblioteca = _biblioteca(hacer_track, n=40)
    favorito_del_pico = biblioteca[2]  # peak-time / high-energy
    s = Set(start_time="02:00", end_time="04:00", date="2026-09-12")

    sin_penalizar = sugerir_tracklist(s, biblioteca)
    posicion_antes = [t.track.id for t in sin_penalizar].index(favorito_del_pico.id)

    con_penalizacion = sugerir_tracklist(
        s, biblioteca, pinchados={favorito_del_pico.id: "2026-09-01"}
    )
    ids_despues = [t.track.id for t in con_penalizacion]

    if favorito_del_pico.id in ids_despues:
        assert ids_despues.index(favorito_del_pico.id) > posicion_antes


def test_sin_horario_no_hay_propuesta(hacer_track):
    biblioteca = _biblioteca(hacer_track)

    assert sugerir_tracklist(Set(), biblioteca) == []


def test_sin_biblioteca_no_hay_propuesta():
    s = Set(start_time="02:00", end_time="06:00")

    assert sugerir_tracklist(s, []) == []


def test_una_biblioteca_pequena_no_se_repite_para_rellenar(hacer_track):
    """
    Con 5 tracks y un set de 4 horas no se puede cubrir el hueco. Es
    preferible una propuesta corta que una que repita temas.
    """
    biblioteca = _biblioteca(hacer_track, n=5)
    s = Set(start_time="02:00", end_time="06:00")

    propuesta = sugerir_tracklist(s, biblioteca)

    assert len(propuesta) == 5
    assert len({t.track.id for t in propuesta}) == 5


def test_cada_sugerencia_explica_de_donde_sale(hacer_track):
    biblioteca = _biblioteca(hacer_track, n=20)
    s = Set(start_time="02:00", end_time="03:00")

    propuesta = sugerir_tracklist(s, biblioteca)

    con_motivos = [t for t in propuesta if t.motivos]
    assert con_motivos, "ninguna sugerencia explica por qué está ahí"
