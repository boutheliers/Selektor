"""
Tests para gui/acciones.py.

Todas las funciones de este modulo hablan con servicios externos
(Discogs, MusicBrainz, el downloader de audio) o con la base de
datos. Aqui SIEMPRE se mockean los servicios externos (nunca red
real) y se usa la base de datos temporal aislada de conftest.

Detalle critico: gui/acciones.py calcula `DB_PATH` una sola vez al
importarse el modulo, y dos de sus funciones (_tracks_sin_label y
_tracks_pendientes_de_descargar) abren sqlite3.connect(DB_PATH) a
mano, sin pasar por el repo. Por eso el fixture `acciones` de este
archivo, ademas de depender de `repo`/`tmp_data_dir`, parchea
`gui.acciones.DB_PATH` para que apunte a la misma base de datos
temporal que usa el resto del test.
"""

from unittest.mock import MagicMock, patch

import pytest

from core.paths import get_database_path
from services.musicbrainz import ConexionFallida


@pytest.fixture
def acciones(repo, tmp_data_dir, monkeypatch):
    """
    Modulo gui.acciones con DB_PATH redirigido a la BD temporal del
    test. Depende de `repo` (que a su vez depende de `tmp_data_dir`)
    para garantizar que la BD temporal ya existe antes de fijar
    DB_PATH.
    """
    import gui.acciones as acciones_module

    monkeypatch.setattr(acciones_module, "DB_PATH", str(get_database_path()))
    return acciones_module


# --- enriquecer_discogs ----------------------------------------------------

def test_enriquecer_discogs_actualiza_solo_candidatos_con_match(acciones, repo, make_track):
    t_match = make_track(label="")
    t_sin_match = make_track(label="")
    t_ya_tiene_label = make_track(label="Sello Existente")

    for t in (t_match, t_sin_match, t_ya_tiene_label):
        repo.save(t)

    campos_discogs = {
        "label": "Nuevo Sello",
        "catalog": "CAT001",
        "genre": "Techno",
        "style": "Hard Techno",
        "country": "DE",
        "year": 2020,
    }

    mock_servicio = MagicMock()

    def buscar_track(artist, track, album):
        if artist == t_match.artist:
            return campos_discogs
        return None

    mock_servicio.buscar_track.side_effect = buscar_track
    on_progreso = MagicMock()

    with patch.object(acciones, "DiscogsService", return_value=mock_servicio) as mock_cls:
        resumen = acciones.enriquecer_discogs("fake-token", on_progreso=on_progreso)

    mock_cls.assert_called_once_with(token="fake-token")

    # Solo se llama a buscar_track para los 2 candidatos (artist
    # relleno + label vacio); el que ya tenia label nunca se toca.
    assert mock_servicio.buscar_track.call_count == 2
    artistas_llamados = {c.args[0] for c in mock_servicio.buscar_track.call_args_list}
    assert artistas_llamados == {t_match.artist, t_sin_match.artist}
    assert t_ya_tiene_label.artist not in artistas_llamados

    # El track con match tiene el label actualizado en la BD.
    actualizado = repo.find_existing(t_match.artist, t_match.title, t_match.version)
    assert actualizado.label == "Nuevo Sello"
    assert actualizado.catalog == "CAT001"

    # El que no tuvo match sigue sin label.
    sin_match_bd = repo.find_existing(t_sin_match.artist, t_sin_match.title, t_sin_match.version)
    assert sin_match_bd.label == ""

    assert resumen == {
        "tipo": "Enriquecimiento con Discogs",
        "encontrados": 1,
        "revisados": 2,
    }

    # on_progreso se llama una vez por candidato, en orden, con
    # (indice, total, etiqueta).
    assert on_progreso.call_count == 2
    on_progreso.assert_any_call(1, 2, f"Discogs: {t_match.artist} - {t_match.title}")
    on_progreso.assert_any_call(2, 2, f"Discogs: {t_sin_match.artist} - {t_sin_match.title}")


def test_enriquecer_discogs_sin_candidatos_no_llama_al_servicio(acciones, repo, make_track):
    t_ya_tiene_label = make_track(label="Sello Existente")
    repo.save(t_ya_tiene_label)

    mock_servicio = MagicMock()
    with patch.object(acciones, "DiscogsService", return_value=mock_servicio):
        resumen = acciones.enriquecer_discogs("fake-token")

    mock_servicio.buscar_track.assert_not_called()
    assert resumen == {"tipo": "Enriquecimiento con Discogs", "encontrados": 0, "revisados": 0}


# --- enriquecer_musicbrainz -------------------------------------------------

def test_enriquecer_musicbrainz_continua_tras_conexion_fallida(acciones, repo, make_track):
    # Orden de guardado == orden de procesamiento (por id ascendente).
    # El fallo de conexion va PRIMERO para probar que el bucle sigue
    # procesando los siguientes tracks en vez de detenerse.
    t_error_conexion = make_track(label="")
    t_sin_match = make_track(label="")
    t_match = make_track(label="")

    for t in (t_error_conexion, t_sin_match, t_match):
        repo.save(t)

    campos_mb = {"label": "Sello MB", "catalog": "MB01", "country": "UK", "year": 1999}

    def buscar_track(artist, track, version):
        if artist == t_match.artist:
            return campos_mb
        if artist == t_sin_match.artist:
            return None
        raise ConexionFallida("timeout simulado")

    mock_servicio = MagicMock()
    mock_servicio.buscar_track.side_effect = buscar_track

    with patch.object(acciones, "MusicBrainzService", return_value=mock_servicio):
        resumen = acciones.enriquecer_musicbrainz()

    # Los 3 tracks se procesaron pese a la excepcion en el primero.
    assert mock_servicio.buscar_track.call_count == 3

    assert resumen == {
        "tipo": "Enriquecimiento con MusicBrainz",
        "encontrados": 1,
        "revisados": 3,
        "sin_conexion": 1,
    }

    actualizado = repo.find_existing(t_match.artist, t_match.title, t_match.version)
    assert actualizado.label == "Sello MB"

    sin_match_bd = repo.find_existing(t_sin_match.artist, t_sin_match.title, t_sin_match.version)
    assert sin_match_bd.label == ""

    error_bd = repo.find_existing(t_error_conexion.artist, t_error_conexion.title, t_error_conexion.version)
    assert error_bd.label == ""


# --- descargar_pendientes ---------------------------------------------------

def test_descargar_pendientes_procesa_solo_candidatos(acciones, repo, make_track):
    t_pend_ok = make_track(downloaded=False)
    t_pend_fail = make_track(downloaded=False)
    t_sin_url = make_track(youtube_url="")

    t_ya_descargado = make_track(downloaded=False)
    repo.save(t_ya_descargado)
    guardado = repo.find_existing(t_ya_descargado.artist, t_ya_descargado.title, t_ya_descargado.version)
    repo.enriquecer_campos(guardado.id, {"downloaded": True, "file_path": "ya_descargado.mp3"})

    for t in (t_pend_ok, t_pend_fail, t_sin_url):
        repo.save(t)

    resultado_ok = {
        "downloaded": True,
        "bpm": 128.0,
        "key": "A minor",
        "duration": 180.0,
        "bitrate": 320,
        "sample_rate": 44100,
        "audio_format": "mp3",
        "file_path": "downloads/track.mp3",
    }

    mock_servicio = MagicMock()

    def procesar_track(track_id, artist, title, url):
        if artist == t_pend_ok.artist:
            return resultado_ok
        return None

    mock_servicio.procesar_track.side_effect = procesar_track
    on_progreso = MagicMock()

    with patch.object(acciones, "DownloaderService", return_value=mock_servicio) as mock_cls:
        resumen = acciones.descargar_pendientes(on_progreso=on_progreso)

    mock_cls.assert_called_once_with(carpeta="downloads")

    # Solo los 2 candidatos (youtube_url presente + downloaded=False)
    # se procesan; ni el ya descargado ni el que no tiene url.
    assert mock_servicio.procesar_track.call_count == 2
    artistas_llamados = {c.args[1] for c in mock_servicio.procesar_track.call_args_list}
    assert artistas_llamados == {t_pend_ok.artist, t_pend_fail.artist}
    assert t_ya_descargado.artist not in artistas_llamados
    assert t_sin_url.artist not in artistas_llamados

    ok_bd = repo.find_existing(t_pend_ok.artist, t_pend_ok.title, t_pend_ok.version)
    assert ok_bd.downloaded is True
    assert ok_bd.bpm == 128.0
    assert ok_bd.key == "A minor"

    fail_bd = repo.find_existing(t_pend_fail.artist, t_pend_fail.title, t_pend_fail.version)
    assert fail_bd.downloaded is False

    assert resumen == {"tipo": "Descarga de audio", "descargados": 1, "pendientes": 2}

    assert on_progreso.call_count == 2


def test_descargar_pendientes_explica_por_que_ha_fallado_cada_track(acciones, repo, make_track, capsys):
    """
    Un 'FALLO' pelado no permite arreglar nada. El motivo que expone
    el downloader debe llegar al log y al resumen de fallidos.
    """
    t = make_track(downloaded=False)
    repo.save(t)

    mock_servicio = MagicMock()
    mock_servicio.procesar_track.return_value = None
    mock_servicio.ultimo_error = "Video unavailable"

    with patch.object(acciones, "DownloaderService", return_value=mock_servicio):
        acciones.descargar_pendientes()

    salida = capsys.readouterr().out

    assert "FALLO — Video unavailable" in salida
    assert "No se pudieron descargar:" in salida
    assert "Video unavailable" in salida.split("No se pudieron descargar:")[1]


def _guardar_y_devolver_id(repo, track):
    repo.save(track)
    return repo.find_existing(track.artist, track.title, track.version).id


def test_descargar_pendientes_con_ids_solo_procesa_los_marcados(acciones, repo, make_track):
    """
    La seleccion de checkboxes llega como 'ids' y restringe la
    descarga a esos tracks, aunque haya mas pendientes en la BD.
    """
    marcado_a = make_track(downloaded=False)
    marcado_b = make_track(downloaded=False)
    sin_marcar = make_track(downloaded=False)

    id_a = _guardar_y_devolver_id(repo, marcado_a)
    id_b = _guardar_y_devolver_id(repo, marcado_b)
    _guardar_y_devolver_id(repo, sin_marcar)

    mock_servicio = MagicMock()
    mock_servicio.procesar_track.return_value = None

    with patch.object(acciones, "DownloaderService", return_value=mock_servicio):
        resumen = acciones.descargar_pendientes(ids=[id_a, id_b])

    assert mock_servicio.procesar_track.call_count == 2
    artistas = {c.args[1] for c in mock_servicio.procesar_track.call_args_list}
    assert artistas == {marcado_a.artist, marcado_b.artist}
    assert sin_marcar.artist not in artistas

    assert resumen["pendientes"] == 2
    assert resumen["seleccionados"] == 2


def test_descargar_pendientes_ignora_ids_de_tracks_que_ya_estan_descargados(acciones, repo, make_track):
    """
    Marcar algo ya descargado no lo vuelve a bajar: 'ids' se cruza con
    los criterios de siempre (tiene url y downloaded = 0), no los
    sustituye.
    """
    ya_descargado = make_track(downloaded=False)
    id_descargado = _guardar_y_devolver_id(repo, ya_descargado)
    repo.enriquecer_campos(id_descargado, {"downloaded": True})

    mock_servicio = MagicMock()

    with patch.object(acciones, "DownloaderService", return_value=mock_servicio):
        resumen = acciones.descargar_pendientes(ids=[id_descargado])

    mock_servicio.procesar_track.assert_not_called()
    assert resumen["pendientes"] == 0


def test_descargar_pendientes_con_ids_vacio_baja_todos_los_pendientes(acciones, repo, make_track):
    """
    Sin nada marcado (None o lista vacia) el comportamiento es el de
    la V2: se descargan todos los pendientes, y el resumen no lleva
    la clave 'seleccionados'.
    """
    t1 = make_track(downloaded=False)
    t2 = make_track(downloaded=False)
    for t in (t1, t2):
        repo.save(t)

    mock_servicio = MagicMock()
    mock_servicio.procesar_track.return_value = None

    with patch.object(acciones, "DownloaderService", return_value=mock_servicio):
        resumen = acciones.descargar_pendientes(ids=[])

    assert mock_servicio.procesar_track.call_count == 2
    assert resumen == {"tipo": "Descarga de audio", "descargados": 0, "pendientes": 2}


# --- actualizar_biblioteca ---------------------------------------------------

def test_actualizar_biblioteca_sin_descargar_no_llama_a_descargar_pendientes(acciones, monkeypatch):
    monkeypatch.setattr(
        acciones, "enriquecer_discogs",
        lambda *a, **k: {"tipo": "Enriquecimiento con Discogs", "encontrados": 2, "revisados": 5},
    )
    monkeypatch.setattr(
        acciones, "enriquecer_musicbrainz",
        lambda *a, **k: {
            "tipo": "Enriquecimiento con MusicBrainz",
            "encontrados": 1,
            "revisados": 3,
            "sin_conexion": 0,
        },
    )

    def descargar_pendientes_no_debe_llamarse(*a, **k):
        raise AssertionError("descargar_pendientes no deberia llamarse con descargar=False")

    monkeypatch.setattr(acciones, "descargar_pendientes", descargar_pendientes_no_debe_llamarse)

    resultado = acciones.actualizar_biblioteca("fake-token", descargar=False)

    assert resultado["Discogs — encontrados"] == "2/5"
    assert resultado["MusicBrainz — encontrados"] == "1/3"
    assert "MusicBrainz — sin conexión" not in resultado
    assert "Descargados" not in resultado


def test_actualizar_biblioteca_con_descargar_incluye_resumen_de_descarga(acciones, monkeypatch):
    monkeypatch.setattr(
        acciones, "enriquecer_discogs",
        lambda *a, **k: {"tipo": "Enriquecimiento con Discogs", "encontrados": 0, "revisados": 0},
    )
    monkeypatch.setattr(
        acciones, "enriquecer_musicbrainz",
        lambda *a, **k: {
            "tipo": "Enriquecimiento con MusicBrainz",
            "encontrados": 0,
            "revisados": 0,
            "sin_conexion": 2,
        },
    )

    mock_descargar = MagicMock(
        return_value={"tipo": "Descarga de audio", "descargados": 3, "pendientes": 5}
    )
    monkeypatch.setattr(acciones, "descargar_pendientes", mock_descargar)

    resultado = acciones.actualizar_biblioteca("fake-token", descargar=True)

    mock_descargar.assert_called_once()
    assert resultado["Descargados"] == "3/5"
    assert resultado["MusicBrainz — sin conexión"] == 2


def test_actualizar_biblioteca_reenvia_ids_descarga_solo_a_la_fase_de_descarga(acciones, monkeypatch):
    """
    La seleccion de checkboxes afecta a la descarga y solo a ella: el
    enriquecimiento sigue pasando por todo lo que le falten datos.
    """
    llamadas_enriquecer = []

    def _discogs(*a, **k):
        llamadas_enriquecer.append(("discogs", k))
        return {"tipo": "Enriquecimiento con Discogs", "encontrados": 0, "revisados": 0}

    def _musicbrainz(*a, **k):
        llamadas_enriquecer.append(("musicbrainz", k))
        return {
            "tipo": "Enriquecimiento con MusicBrainz",
            "encontrados": 0, "revisados": 0, "sin_conexion": 0,
        }

    monkeypatch.setattr(acciones, "enriquecer_discogs", _discogs)
    monkeypatch.setattr(acciones, "enriquecer_musicbrainz", _musicbrainz)

    mock_descargar = MagicMock(
        return_value={
            "tipo": "Descarga de audio",
            "descargados": 2, "pendientes": 2, "seleccionados": 2,
        }
    )
    monkeypatch.setattr(acciones, "descargar_pendientes", mock_descargar)

    resultado = acciones.actualizar_biblioteca(
        "fake-token", descargar=True, ids_descarga=[7, 9]
    )

    _, kwargs = mock_descargar.call_args
    assert kwargs["ids"] == [7, 9]

    # Ninguna de las dos fases de enriquecimiento recibe la seleccion.
    for _, kwargs_enriquecer in llamadas_enriquecer:
        assert "ids" not in kwargs_enriquecer
        assert "ids_descarga" not in kwargs_enriquecer

    assert resultado["Descarga — marcados"] == 2


# --- exportar_biblioteca -----------------------------------------------------

def test_exportar_biblioteca_pasa_los_tracks_del_repo_y_devuelve_la_ruta(acciones, repo, make_track):
    tracks_guardados = [make_track(), make_track()]
    for t in tracks_guardados:
        repo.save(t)

    mock_save_library = MagicMock(return_value="output/biblioteca.xlsx")

    with patch.object(acciones, "save_library", mock_save_library):
        resultado = acciones.exportar_biblioteca()

    mock_save_library.assert_called_once()
    (tracks_pasados,), _ = mock_save_library.call_args
    assert len(tracks_pasados) == 2
    assert {t.artist for t in tracks_pasados} == {t.artist for t in tracks_guardados}

    assert resultado == {"tipo": "Exportación a Excel", "Archivo": "output/biblioteca.xlsx"}
