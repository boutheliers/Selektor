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

def _mock_ydl(monkeypatch, extract_info):
    """
    Sustituye yt_dlp.YoutubeDL por un doble que se comporta como
    gestor de contexto y cuyo extract_info hace lo que se le indique
    (devolver un valor o lanzar una excepcion).
    """
    mock_cls = MagicMock()
    instancia = mock_cls.return_value.__enter__.return_value

    if isinstance(extract_info, Exception):
        instancia.extract_info.side_effect = extract_info
    else:
        instancia.extract_info.return_value = extract_info

    monkeypatch.setattr("services.downloader.yt_dlp.YoutubeDL", mock_cls)
    return mock_cls


def test_descargar_audio_guarda_el_motivo_cuando_yt_dlp_lanza_error(tmp_path, monkeypatch):
    """
    El motivo real del fallo tiene que quedar accesible: un 'FALLO'
    sin explicacion no permite arreglar nada.
    """
    servicio = DownloaderService(carpeta=str(tmp_path))
    _mock_ydl(monkeypatch, Exception("Private video. Sign in if you've been granted access"))

    ruta = servicio.descargar_audio(1, "Artista", "Titulo", "https://youtube.com/watch?v=x")

    assert ruta is None
    assert "Private video" in servicio.ultimo_error


def test_descargar_audio_guarda_motivo_si_yt_dlp_no_devuelve_info(tmp_path, monkeypatch):
    servicio = DownloaderService(carpeta=str(tmp_path))
    _mock_ydl(monkeypatch, None)

    ruta = servicio.descargar_audio(1, "Artista", "Titulo", "https://youtube.com/watch?v=x")

    assert ruta is None
    assert "privado" in servicio.ultimo_error or "borrado" in servicio.ultimo_error


def test_descargar_audio_encuentra_el_mp3_aunque_el_nombre_no_sea_el_esperado(tmp_path, monkeypatch):
    """
    yt-dlp aplica su propia limpieza de caracteres encima de la
    nuestra, asi que el archivo puede acabar con un nombre distinto
    del calculado. Antes eso se reportaba como fallo con el mp3 ya
    descargado en la carpeta.
    """
    servicio = DownloaderService(carpeta=str(tmp_path))
    _mock_ydl(monkeypatch, {"id": "x"})

    real = tmp_path / "0001 - nombre distinto del esperado.mp3"
    real.write_bytes(b"audio")

    ruta = servicio.descargar_audio(1, "Artista", "Titulo", "https://youtube.com/watch?v=x")

    assert ruta == str(real)
    assert servicio.ultimo_error == ""


def test_descargar_audio_sin_mp3_apunta_a_ffmpeg(tmp_path, monkeypatch):
    servicio = DownloaderService(carpeta=str(tmp_path))
    _mock_ydl(monkeypatch, {"id": "x"})

    ruta = servicio.descargar_audio(1, "Artista", "Titulo", "https://youtube.com/watch?v=x")

    assert ruta is None
    assert "ffmpeg" in servicio.ultimo_error


def test_descargar_audio_limpia_el_error_anterior_en_cada_intento(tmp_path, monkeypatch):
    servicio = DownloaderService(carpeta=str(tmp_path))
    servicio.ultimo_error = "fallo viejo de otro track"

    _mock_ydl(monkeypatch, {"id": "x"})
    real = tmp_path / "0001 - algo.mp3"
    real.write_bytes(b"audio")

    servicio.descargar_audio(1, "Artista", "Titulo", "https://youtube.com/watch?v=x")

    assert servicio.ultimo_error == ""


def test_procesar_track_devuelve_none_si_no_se_pudo_descargar(tmp_path, monkeypatch):
    servicio = DownloaderService(carpeta=str(tmp_path))
    monkeypatch.setattr(servicio, "descargar_audio", lambda *a, **k: None)
    mock_analizar = MagicMock()
    monkeypatch.setattr(servicio, "analizar_audio", mock_analizar)

    resultado = servicio.procesar_track(1, "Artista", "Titulo", "https://youtube.com/watch?v=x")

    assert resultado is None
    mock_analizar.assert_not_called()
