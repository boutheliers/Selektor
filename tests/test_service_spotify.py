from unittest.mock import MagicMock, patch

import pytest

from services.spotify import SpotifyService


# ---------------------------------------------------------------------
# extraer_playlist_id
# ---------------------------------------------------------------------

def test_extraer_playlist_id_desde_url_open_spotify():
    url = "https://open.spotify.com/playlist/37i9dQZF1DXcBWIGoYBM5M?si=abc"
    assert SpotifyService.extraer_playlist_id(url) == "37i9dQZF1DXcBWIGoYBM5M"


def test_extraer_playlist_id_desde_uri_spotify():
    uri = "spotify:playlist:37i9dQZF1DXcBWIGoYBM5M"
    assert SpotifyService.extraer_playlist_id(uri) == "37i9dQZF1DXcBWIGoYBM5M"


def test_extraer_playlist_id_id_suelto_se_devuelve_igual():
    id_suelto = "37i9dQZF1DXcBWIGoYBM5M"
    assert SpotifyService.extraer_playlist_id(id_suelto) == id_suelto


# ---------------------------------------------------------------------
# __init__
# ---------------------------------------------------------------------

def test_init_lanza_excepcion_si_falta_refresh_token(monkeypatch):
    monkeypatch.delenv("SPOTIFY_CLIENT_ID", raising=False)
    monkeypatch.delenv("SPOTIFY_REFRESH_TOKEN", raising=False)

    with pytest.raises(Exception):
        SpotifyService(client_id="x", refresh_token=None)


def test_init_no_lanza_con_client_id_y_refresh_token_explicitos(monkeypatch):
    monkeypatch.delenv("SPOTIFY_CLIENT_ID", raising=False)
    monkeypatch.delenv("SPOTIFY_REFRESH_TOKEN", raising=False)

    servicio = SpotifyService(client_id="x", refresh_token="y")

    assert servicio.client_id == "x"
    assert servicio.refresh_token == "y"


# ---------------------------------------------------------------------
# get_playlist_tracks
# ---------------------------------------------------------------------

def test_get_playlist_tracks_arma_dict_correcto_desde_un_item():
    servicio = SpotifyService(client_id="x", refresh_token="y")
    servicio._token = "token-falso"  # evita llamar a _autenticar (requests.post real)

    item = {
        "name": "My Song",
        "artists": [{"name": "Artist One"}, {"name": "Artist Two"}],
        "album": {"name": "My Album"},
        "external_urls": {"spotify": "https://open.spotify.com/track/abc"},
    }
    response_data = {"items": [{"item": item}], "next": None}

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = response_data

    with patch("services.spotify.requests.get", return_value=mock_response) as mock_get:
        tracks = servicio.get_playlist_tracks("playlist123")

    assert len(tracks) == 1
    t = tracks[0]
    assert t["artist"] == "Artist One, Artist Two"
    assert t["title"] == "My Song"
    assert t["album"] == "My Album"
    assert t["spotify_url"] == "https://open.spotify.com/track/abc"
    mock_get.assert_called_once()


def test_get_playlist_tracks_403_lanza_excepcion_descriptiva():
    servicio = SpotifyService(client_id="x", refresh_token="y")
    servicio._token = "token-falso"

    mock_response = MagicMock()
    mock_response.status_code = 403

    with patch("services.spotify.requests.get", return_value=mock_response):
        with pytest.raises(Exception) as exc_info:
            servicio.get_playlist_tracks("playlist123")

    mensaje = str(exc_info.value)
    assert "403" in mensaje or "propias" in mensaje
