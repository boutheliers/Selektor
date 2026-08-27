from unittest.mock import MagicMock

import pytest
import requests

from services.musicbrainz import MusicBrainzService, ConexionFallida


# ---------------------------------------------------------------------
# __init__
# ---------------------------------------------------------------------

def test_no_requiere_token():
    servicio = MusicBrainzService()
    assert servicio.sesion is not None


# ---------------------------------------------------------------------
# _normalizar
# ---------------------------------------------------------------------

def test_normalizar_quita_acentos_y_pasa_a_minusculas():
    assert MusicBrainzService._normalizar("ÁÉÍÓÚ Ñandú") == "aeiou nandu"
    assert MusicBrainzService._normalizar("HOLA Mundo") == "hola mundo"


def test_normalizar_con_none_devuelve_cadena_vacia():
    assert MusicBrainzService._normalizar(None) == ""


# ---------------------------------------------------------------------
# _elegir_candidato
# ---------------------------------------------------------------------

def test_elegir_candidato_prioriza_version_aunque_tenga_menos_score():
    servicio = MusicBrainzService()
    recordings = [
        {"title": "Track Name (Extended Mix)", "score": 50},
        {"title": "Track Name (Radio Edit)", "score": 100},
    ]
    elegido = servicio._elegir_candidato(recordings, version="Extended Mix")
    assert elegido["title"] == "Track Name (Extended Mix)"


def test_elegir_candidato_sin_version_usa_mayor_score_si_supera_minimo():
    servicio = MusicBrainzService()
    recordings = [
        {"title": "A", "score": 70},
        {"title": "B", "score": 90},
    ]
    elegido = servicio._elegir_candidato(recordings, version="")
    assert elegido["title"] == "B"


def test_elegir_candidato_devuelve_none_si_mejor_score_bajo_minimo():
    servicio = MusicBrainzService(score_minimo=80)
    recordings = [{"title": "A", "score": 50}, {"title": "B", "score": 60}]
    assert servicio._elegir_candidato(recordings, version="") is None


def test_elegir_candidato_version_sin_coincidencia_cae_a_score():
    servicio = MusicBrainzService(score_minimo=80)
    recordings = [{"title": "Otra Cosa", "score": 90}]
    elegido = servicio._elegir_candidato(recordings, version="Version Que No Aparece")
    assert elegido["title"] == "Otra Cosa"


def test_elegir_candidato_lista_vacia_devuelve_none():
    servicio = MusicBrainzService()
    assert servicio._elegir_candidato([], version="") is None


# ---------------------------------------------------------------------
# _extraer_year
# ---------------------------------------------------------------------

@pytest.mark.parametrize(
    "fecha,esperado",
    [
        ("2020-05-01", 2020),
        ("", None),
        (None, None),
        ("abcd-01-01", None),
    ],
)
def test_extraer_year(fecha, esperado):
    assert MusicBrainzService._extraer_year(fecha) == esperado


# ---------------------------------------------------------------------
# _get: reintentos
# ---------------------------------------------------------------------

def test_get_reintenta_tras_503_y_luego_devuelve_200(monkeypatch):
    servicio = MusicBrainzService()
    monkeypatch.setattr("services.musicbrainz.time.sleep", lambda s: None)

    respuesta_503 = MagicMock(status_code=503)
    respuesta_200 = MagicMock(status_code=200)
    mock_get = MagicMock(side_effect=[respuesta_503, respuesta_200])
    monkeypatch.setattr(servicio.sesion, "get", mock_get)

    r = servicio._get("http://example.com", {}, intentos=5)

    assert r.status_code == 200
    assert mock_get.call_count == 2


def test_get_lanza_conexion_fallida_tras_agotar_intentos(monkeypatch):
    servicio = MusicBrainzService()
    monkeypatch.setattr("services.musicbrainz.time.sleep", lambda s: None)

    mock_get = MagicMock(side_effect=requests.exceptions.RequestException("fallo de red"))
    monkeypatch.setattr(servicio.sesion, "get", mock_get)

    with pytest.raises(ConexionFallida):
        servicio._get("http://example.com", {}, intentos=2)

    assert mock_get.call_count == 2


# ---------------------------------------------------------------------
# buscar_track
# ---------------------------------------------------------------------

def test_buscar_track_arma_dict_de_salida(monkeypatch):
    servicio = MusicBrainzService()

    recording = {
        "title": "Track Name",
        "score": 95,
        "releases": [{"id": "rel-1", "country": "US", "date": "2015-03-01"}],
    }
    monkeypatch.setattr(servicio, "_buscar_recordings", lambda artist, track: [recording])
    monkeypatch.setattr(servicio, "_obtener_label_catalogo", lambda release_id: ("MyLabel", "CAT-99"))

    resultado = servicio.buscar_track("Artist", "Track Name")

    assert resultado["label"] == "MyLabel"
    assert resultado["catalog"] == "CAT-99"
    assert resultado["country"] == "US"
    assert resultado["year"] == 2015
    assert resultado["_fuente_titulo"] == "Track Name"
    assert resultado["_fuente_score"] == 95


def test_buscar_track_sin_candidato_devuelve_none(monkeypatch):
    servicio = MusicBrainzService()
    monkeypatch.setattr(servicio, "_buscar_recordings", lambda artist, track: [])
    mock_label = MagicMock()
    monkeypatch.setattr(servicio, "_obtener_label_catalogo", mock_label)

    resultado = servicio.buscar_track("Artist", "Track Name")

    assert resultado is None
    mock_label.assert_not_called()
