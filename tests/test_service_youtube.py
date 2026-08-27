from unittest.mock import MagicMock, patch

import pytest

from services.youtube import YouTubeService, limpiar_artista


# ---------------------------------------------------------------------
# limpiar_artista
# ---------------------------------------------------------------------

def test_limpiar_artista_descarta_combo_redundante():
    entrada = "Frank De Wulf/ Dj HMC, Frank De Wulf, Dj HMC"
    assert limpiar_artista(entrada) == "Frank De Wulf, Dj HMC"


def test_limpiar_artista_no_toca_nombres_distintos_sin_barra():
    entrada = "Artista Uno, Artista Dos"
    assert limpiar_artista(entrada) == "Artista Uno, Artista Dos"


def test_limpiar_artista_cadena_vacia_se_devuelve_igual():
    assert limpiar_artista("") == ""


def test_limpiar_artista_none_se_devuelve_igual():
    assert limpiar_artista(None) is None


# ---------------------------------------------------------------------
# _procesar_video
# ---------------------------------------------------------------------

def test_procesar_video_none_devuelve_none():
    servicio = YouTubeService()
    assert servicio._procesar_video(None) is None


def test_procesar_video_usa_artist_y_track_ya_rellenos():
    servicio = YouTubeService()
    video = {
        "id": "vid1",
        "title": "Titulo Que No Se Debe Usar - Ignorar",
        "artist": "DJ Original",
        "track": "Mi Tema",
        "album": "",
        "channel": "Canal X",
    }
    track = servicio._procesar_video(video)

    assert track.artist == "DJ Original"
    assert track.title == "Mi Tema"


def test_procesar_video_cae_a_parse_title_si_faltan_artist_track():
    servicio = YouTubeService()
    video = {
        "id": "vid2",
        "title": "Artista Del Titulo - Track Del Titulo (Original Mix)",
        "artist": "",
        "track": "",
        "album": "",
        "channel": "",
    }
    track = servicio._procesar_video(video)

    assert track.artist == "Artista Del Titulo"
    assert track.title == "Track Del Titulo"
    assert track.version == "Original Mix"


def test_procesar_video_recorta_sufijo_de_version_duplicado():
    servicio = YouTubeService()
    video = {
        "id": "vid3",
        "title": "Cool Artist - My Track (Original Mix)",
        "artist": "Cool Artist",
        "track": "My Track (Original Mix)",
        "album": "",
        "channel": "",
    }
    track = servicio._procesar_video(video)

    assert track.title == "My Track"
    assert track.version == "Original Mix"


def test_procesar_video_construye_youtube_url_desde_el_id():
    servicio = YouTubeService()
    video = {"id": "xyz789", "title": "A - B", "artist": "", "track": "", "album": "", "channel": ""}
    track = servicio._procesar_video(video)
    assert track.youtube_url == "https://www.youtube.com/watch?v=xyz789"


# ---------------------------------------------------------------------
# get_playlist / buscar_track (yt_dlp mockeado, sin red)
# ---------------------------------------------------------------------

def _mock_ydl(info):
    instancia = MagicMock()
    instancia.extract_info.return_value = info
    instancia.__enter__.return_value = instancia
    instancia.__exit__.return_value = False
    return instancia


def test_get_playlist_con_varios_entries_devuelve_todos_los_tracks():
    info = {
        "entries": [
            {"id": "a1", "title": "Artist A - Track A", "artist": "", "track": "", "album": "", "channel": ""},
            {"id": "a2", "title": "Artist B - Track B", "artist": "", "track": "", "album": "", "channel": ""},
        ]
    }
    with patch("services.youtube.yt_dlp.YoutubeDL", return_value=_mock_ydl(info)):
        servicio = YouTubeService()
        tracks = servicio.get_playlist("https://youtube.com/playlist?list=abc")

    assert len(tracks) == 2
    assert tracks[0].artist == "Artist A"
    assert tracks[1].artist == "Artist B"


def test_get_playlist_video_unico_sin_entries_se_trata_como_playlist_de_uno():
    info = {"id": "solo1", "title": "Solo Artist - Solo Track", "artist": "", "track": "", "album": "", "channel": ""}
    with patch("services.youtube.yt_dlp.YoutubeDL", return_value=_mock_ydl(info)):
        servicio = YouTubeService()
        tracks = servicio.get_playlist("https://youtube.com/watch?v=solo1")

    assert len(tracks) == 1
    assert tracks[0].artist == "Solo Artist"


def test_get_playlist_sin_info_lanza_excepcion():
    with patch("services.youtube.yt_dlp.YoutubeDL", return_value=_mock_ydl(None)):
        servicio = YouTubeService()
        with pytest.raises(Exception):
            servicio.get_playlist("https://youtube.com/x")


def test_buscar_track_devuelve_lista_de_tracks():
    info = {
        "entries": [
            {"id": "s1", "title": "Some Artist - Some Track", "artist": "", "track": "", "album": "", "channel": ""},
        ]
    }
    with patch("services.youtube.yt_dlp.YoutubeDL", return_value=_mock_ydl(info)):
        servicio = YouTubeService()
        tracks = servicio.buscar_track("some query", num_resultados=1)

    assert len(tracks) == 1
    assert tracks[0].artist == "Some Artist"
    assert tracks[0].title == "Some Track"
