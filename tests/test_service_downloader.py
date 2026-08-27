from unittest.mock import MagicMock

from services.downloader import DownloaderService, CARACTERES_PROHIBIDOS


# ---------------------------------------------------------------------
# _nombre_archivo
# ---------------------------------------------------------------------

def test_nombre_archivo_con_artista():
    nombre = DownloaderService._nombre_archivo(3, "DJ Foo", "My Song")
    assert nombre == "0003 - DJ Foo - My Song"


def test_nombre_archivo_sin_artista():
    nombre = DownloaderService._nombre_archivo(5, "", "Track Title")
    assert nombre == "0005 - Track Title"


def test_nombre_archivo_quita_caracteres_prohibidos():
    nombre = DownloaderService._nombre_archivo(1, "A/B", "Tit:le<>")
    assert nombre == "0001 - AB - Title"
    for c in CARACTERES_PROHIBIDOS:
        assert c not in nombre


# ---------------------------------------------------------------------
# descargar_audio
# ---------------------------------------------------------------------

def test_descargar_audio_no_descarga_si_el_archivo_ya_existe(tmp_path, monkeypatch):
    servicio = DownloaderService(carpeta=str(tmp_path))
    monkeypatch.setattr("services.downloader.os.path.exists", lambda p: True)

    mock_ydl_cls = MagicMock()
    monkeypatch.setattr("services.downloader.yt_dlp.YoutubeDL", mock_ydl_cls)

    ruta = servicio.descargar_audio(1, "Artista", "Titulo", "https://youtube.com/watch?v=x")

    assert ruta is not None
    mock_ydl_cls.assert_not_called()


# ---------------------------------------------------------------------
# analizar_audio
# ---------------------------------------------------------------------

def test_analizar_audio_con_ruta_inexistente_no_lanza_excepcion(tmp_path):
    servicio = DownloaderService(carpeta=str(tmp_path))
    ruta_inexistente = str(tmp_path / "no_existe.mp3")

    resultado = servicio.analizar_audio(ruta_inexistente)

    assert resultado["bpm"] is None
    assert resultado["key"] == ""
    assert resultado["duration"] is None
    assert resultado["bitrate"] is None
    assert resultado["sample_rate"] is None
    assert resultado["audio_format"] == "mp3"


# ---------------------------------------------------------------------
# procesar_track
# ---------------------------------------------------------------------

def test_procesar_track_devuelve_none_si_no_se_pudo_descargar(tmp_path, monkeypatch):
    servicio = DownloaderService(carpeta=str(tmp_path))
    monkeypatch.setattr(servicio, "descargar_audio", lambda *a, **k: None)
    mock_analizar = MagicMock()
    monkeypatch.setattr(servicio, "analizar_audio", mock_analizar)

    resultado = servicio.procesar_track(1, "Artista", "Titulo", "https://youtube.com/watch?v=x")

    assert resultado is None
    mock_analizar.assert_not_called()
