from unittest.mock import MagicMock

import pytest

from services.discogs import DiscogsService


# ---------------------------------------------------------------------
# __init__
# ---------------------------------------------------------------------

def test_no_lanza_si_se_pasa_token_explicito(monkeypatch):
    monkeypatch.delenv("DISCOGS_TOKEN", raising=False)
    servicio = DiscogsService(token="x")
    assert servicio.token == "x"


# ---------------------------------------------------------------------
# _normalizar
# ---------------------------------------------------------------------

def test_normalizar_quita_acentos_y_pasa_a_minusculas():
    assert DiscogsService._normalizar("ÁÉÍÓÚ Ñandú") == "aeiou nandu"
    assert DiscogsService._normalizar("HOLA Mundo") == "hola mundo"


def test_normalizar_con_none_devuelve_cadena_vacia():
    assert DiscogsService._normalizar(None) == ""


# ---------------------------------------------------------------------
# _artista_coincide
# ---------------------------------------------------------------------

def test_artista_coincide_con_varios_nombres_encuentra_uno():
    resultado = {"title": "Various - Dj HMC - Some Track"}
    assert DiscogsService._artista_coincide("Frank De Wulf, Dj HMC", resultado) is True


def test_artista_coincide_devuelve_false_si_ninguno_aparece():
    resultado = {"title": "Unrelated Producer - Track"}
    assert DiscogsService._artista_coincide("Frank De Wulf, Dj HMC", resultado) is False


def test_artista_coincide_devuelve_false_si_artista_conocido_vacio():
    resultado = {"title": "Cualquier Cosa"}
    assert DiscogsService._artista_coincide("", resultado) is False


# ---------------------------------------------------------------------
# _track_en_tracklist
# ---------------------------------------------------------------------

def test_track_en_tracklist_encuentra_por_substring_objetivo_dentro_de_pista():
    detalle = {"tracklist": [{"title": "My Great Song (Extended Mix)"}]}
    assert DiscogsService._track_en_tracklist(detalle, "My Great Song") is True


def test_track_en_tracklist_encuentra_por_substring_pista_dentro_de_objetivo():
    detalle = {"tracklist": [{"title": "Song"}]}
    assert DiscogsService._track_en_tracklist(detalle, "Song Extended") is True


def test_track_en_tracklist_no_revienta_si_pista_sin_title():
    detalle = {"tracklist": [{"duration": "3:45"}, {"title": "Right One"}]}
    assert DiscogsService._track_en_tracklist(detalle, "Right One") is True


def test_track_en_tracklist_devuelve_false_si_no_encuentra():
    detalle = {"tracklist": [{"title": "Something Else"}]}
    assert DiscogsService._track_en_tracklist(detalle, "Not Present") is False


# ---------------------------------------------------------------------
# _parece_catalogo
# ---------------------------------------------------------------------

@pytest.mark.parametrize(
    "texto,esperado",
    [
        ("GOSU12001", True),
        ("ABC 123", False),               # tiene espacio
        ("A" * 10 + "1" * 10, False),     # demasiado largo (>15)
        ("1234567", False),               # sin letras
        ("ABCDEFG", False),               # sin digitos
        ("", False),
        (None, False),
    ],
)
def test_parece_catalogo(texto, esperado):
    assert DiscogsService._parece_catalogo(texto) == esperado


# ---------------------------------------------------------------------
# _extraer_campos
# ---------------------------------------------------------------------

def test_extraer_campos_completo():
    detalle = {
        "id": 555,
        "title": "Original Title",
        "labels": [{"name": "MyLabel", "catno": "CAT-01"}],
        "genres": ["Techno", "House"],
        "styles": ["Acid"],
        "country": "Netherlands",
        "year": 1998,
    }
    campos = DiscogsService._extraer_campos(detalle)

    assert campos["label"] == "MyLabel"
    assert campos["catalog"] == "CAT-01"
    assert campos["genre"] == "Techno, House"
    assert campos["style"] == "Acid"
    assert campos["country"] == "Netherlands"
    assert campos["year"] == 1998
    assert campos["_fuente_release_id"] == 555
    assert campos["_fuente_titulo"] == "Original Title"


def test_extraer_campos_catalogo_none_en_texto_se_convierte_en_vacio():
    detalle = {
        "labels": [{"name": "MyLabel", "catno": "None"}],
        "genres": [], "styles": [], "country": "", "year": None,
    }
    campos = DiscogsService._extraer_campos(detalle)
    assert campos["catalog"] == ""


def test_extraer_campos_sin_labels():
    detalle = {"genres": [], "styles": [], "country": "", "year": None}
    campos = DiscogsService._extraer_campos(detalle)
    assert campos["label"] == ""
    assert campos["catalog"] == ""


# ---------------------------------------------------------------------
# _elegir_mejor
# ---------------------------------------------------------------------

def test_elegir_mejor_elige_year_mas_antiguo():
    candidatos = [
        {"year": 2010, "tracklist": [{}]},
        {"year": 1995, "tracklist": [{}, {}]},
        {"year": 2000, "tracklist": [{}]},
    ]
    mejor = DiscogsService._elegir_mejor(candidatos)
    assert mejor["year"] == 1995


def test_elegir_mejor_en_empate_de_year_elige_menos_pistas():
    candidatos = [
        {"year": 2000, "tracklist": [{}, {}, {}]},
        {"year": 2000, "tracklist": [{}]},
    ]
    mejor = DiscogsService._elegir_mejor(candidatos)
    assert len(mejor["tracklist"]) == 1


# ---------------------------------------------------------------------
# buscar_track: orden de la cascada
# ---------------------------------------------------------------------

def test_buscar_track_cascada_usa_catalogo_primero_y_no_sigue(monkeypatch):
    servicio = DiscogsService(token="x")
    llamadas = []

    def fake_buscar(params):
        llamadas.append(params)
        return [{"id": 111}]

    def fake_detalle(release_id):
        assert release_id == 111
        return {
            "id": 111, "title": "Some Release",
            "labels": [{"name": "Label", "catno": "GOSU12001"}],
            "genres": [], "styles": [], "country": "", "year": 2000,
            "tracklist": [],
        }

    monkeypatch.setattr(servicio, "_buscar", fake_buscar)
    monkeypatch.setattr(servicio, "_detalle_release", fake_detalle)

    resultado = servicio.buscar_track(artist="Artist", track="Track", album="GOSU12001")

    assert resultado["catalog"] == "GOSU12001"
    assert len(llamadas) == 1
    assert llamadas[0].get("catno") == "GOSU12001"


def test_buscar_track_cascada_artist_mas_album_cuando_no_parece_catalogo(monkeypatch):
    servicio = DiscogsService(token="x")
    llamadas = []

    def fake_buscar(params):
        llamadas.append(params)
        if "artist" in params:
            return [{"id": 222}]
        return []

    def fake_detalle(release_id):
        return {
            "id": 222, "title": "x", "labels": [], "genres": [], "styles": [],
            "country": "", "year": 1999, "tracklist": [],
        }

    monkeypatch.setattr(servicio, "_buscar", fake_buscar)
    monkeypatch.setattr(servicio, "_detalle_release", fake_detalle)

    resultado = servicio.buscar_track("Artist", "Track", "My Album")

    assert resultado is not None
    assert resultado["year"] == 1999
    assert len(llamadas) == 1
    assert llamadas[0]["artist"] == "Artist"
    assert llamadas[0]["release_title"] == "My Album"


def test_buscar_track_sin_artist_devuelve_none_de_inmediato(monkeypatch):
    servicio = DiscogsService(token="x")
    mock_buscar = MagicMock(return_value=[])
    mock_detalle = MagicMock()
    monkeypatch.setattr(servicio, "_buscar", mock_buscar)
    monkeypatch.setattr(servicio, "_detalle_release", mock_detalle)

    resultado = servicio.buscar_track(artist="", track="Track", album="My Album")

    assert resultado is None
    mock_buscar.assert_not_called()
    mock_detalle.assert_not_called()


def test_buscar_track_release_title_suelto_verificado_contra_tracklist(monkeypatch):
    servicio = DiscogsService(token="x")
    llamadas = []

    resultados_busqueda = [
        {"id": 1, "title": "Random Producer - Unrelated"},
        {"id": 2, "title": "Artist - Track Name EP"},
    ]

    def fake_buscar(params):
        llamadas.append(params)
        return resultados_busqueda

    def fake_detalle(release_id):
        assert release_id == 2  # id 1 no debe verificarse: el artista no coincide
        return {
            "id": 2, "title": "x",
            "labels": [{"name": "MyLabel", "catno": "CAT1"}],
            "genres": ["Techno"], "styles": [], "country": "NL", "year": 2001,
            "tracklist": [{"title": "Track Name"}],
        }

    monkeypatch.setattr(servicio, "_buscar", fake_buscar)
    monkeypatch.setattr(servicio, "_detalle_release", fake_detalle)

    resultado = servicio.buscar_track(artist="Artist", track="Track Name", album="")

    assert resultado is not None
    assert resultado["label"] == "MyLabel"
    assert resultado["year"] == 2001
    # Una sola llamada (release_title): no debe llegar al camino "q" libre.
    assert len(llamadas) == 1
    assert llamadas[0]["release_title"] == "Track Name"
