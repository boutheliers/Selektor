import sqlite3

from database.repository import TrackRepository
from services.youtube import YouTubeService
from services.discogs import DiscogsService
from services.musicbrainz import MusicBrainzService, ConexionFallida
from services.downloader import DownloaderService
from importar_spotify import importar_playlist_spotify
from importar_lista_manual import importar_lista_manual
from core.paths import get_database_path
from core.user_config import get_discogs_token
from gui.token_dialog import ask_discogs_token_gui
from export.excel import save_library

DB_PATH = str(get_database_path())


def importar_playlist_youtube(url):
    repo = TrackRepository()
    repo.initialize()
    youtube = YouTubeService()

    print("Leyendo playlist de YouTube...")
    tracks = youtube.get_playlist(url)
    print(f"Se han encontrado {len(tracks)} tracks.")

    nuevos = repo.save_many(tracks)
    print(f"\n{nuevos} canciones nuevas guardadas en la base de datos.")


def importar_spotify(url, refresh_token):
    importar_playlist_spotify(url, refresh_token=refresh_token)


def importar_manual(texto):
    importar_lista_manual(texto)


def _tracks_sin_label():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        SELECT id, artist, track, album, version
        FROM tracks
        WHERE artist IS NOT NULL AND artist != ''
          AND (label IS NULL OR label = '')
        ORDER BY id
    """)
    filas = cur.fetchall()
    conn.close()
    return filas


def enriquecer_discogs(token, on_progreso=None):
    repo = TrackRepository()
    servicio = DiscogsService(token=token)

    tracks = _tracks_sin_label()
    total = len(tracks)
    print(f"Tracks a enriquecer con Discogs: {total}")
    print()

    encontrados = 0

    for indice, (track_id, artist, track, album, version) in enumerate(tracks, start=1):
        etiqueta = f"{artist} - {track}"
        print(f"[{track_id}] {etiqueta} ...", end=" ")
        if on_progreso:
            on_progreso(indice, total, f"Discogs: {etiqueta}")

        resultado = servicio.buscar_track(artist, track, album)

        if resultado is None:
            print("sin coincidencia")
            continue

        campos = {
            "label": resultado["label"],
            "catalog": resultado["catalog"],
            "genre": resultado["genre"],
            "style": resultado["style"],
            "country": resultado["country"],
            "year": resultado["year"],
        }

        cambiados = repo.enriquecer_campos(track_id, campos)

        if cambiados:
            encontrados += 1
            print(f"OK -> {cambiados}")
        else:
            print("match pero nada vacio que rellenar")

    print()
    print(f"Enriquecidos con Discogs: {encontrados}/{total}")

    return {"tipo": "Enriquecimiento con Discogs", "encontrados": encontrados, "revisados": total}


def enriquecer_musicbrainz(on_progreso=None):
    repo = TrackRepository()
    servicio = MusicBrainzService()

    tracks = _tracks_sin_label()
    total = len(tracks)
    print(f"Tracks a enriquecer con MusicBrainz: {total}")
    print()

    encontrados = 0
    sin_conexion = 0

    for indice, (track_id, artist, track, album, version) in enumerate(tracks, start=1):
        etiqueta = f"{artist} - {track}"
        print(f"[{track_id}] {etiqueta} ...", end=" ")
        if on_progreso:
            on_progreso(indice, total, f"MusicBrainz: {etiqueta}")

        try:
            resultado = servicio.buscar_track(artist, track, version)
        except ConexionFallida as e:
            print(f"SIN CONEXION ({e})")
            sin_conexion += 1
            continue

        if resultado is None:
            print("sin coincidencia")
            continue

        campos = {
            "label": resultado["label"],
            "catalog": resultado["catalog"],
            "country": resultado["country"],
            "year": resultado["year"],
        }

        cambiados = repo.enriquecer_campos(track_id, campos)

        if cambiados:
            encontrados += 1
            print(f"OK -> {cambiados}")
        else:
            print("match pero nada vacio que rellenar")

    print()
    print(f"Enriquecidos con MusicBrainz: {encontrados}/{total}")

    return {
        "tipo": "Enriquecimiento con MusicBrainz",
        "encontrados": encontrados,
        "revisados": total,
        "sin_conexion": sin_conexion,
    }


def _tracks_pendientes_de_descargar():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        SELECT id, artist, track, url
        FROM tracks
        WHERE url IS NOT NULL AND url != ''
          AND (downloaded IS NULL OR downloaded = 0)
        ORDER BY id
    """)
    filas = cur.fetchall()
    conn.close()
    return filas


def descargar_pendientes(on_progreso=None):
    repo = TrackRepository()
    servicio = DownloaderService(carpeta="downloads")

    tracks = _tracks_pendientes_de_descargar()
    total = len(tracks)

    print(f"Tracks pendientes de descargar: {total}")
    print()

    descargados = 0

    for indice, (track_id, artist, title, url) in enumerate(tracks, start=1):
        etiqueta = f"{artist} - {title}" if artist else title
        print(f"[{track_id}] {etiqueta} ...", end=" ")
        if on_progreso:
            on_progreso(indice, total, f"Descargando: {etiqueta}")

        resultado = servicio.procesar_track(track_id, artist, title, url)

        if resultado is None:
            print("FALLO")
            continue

        repo.enriquecer_campos(track_id, resultado)
        descargados += 1
        print(f"OK -> bpm={resultado['bpm']} key={resultado['key']!r}")

    print()
    print(f"Descargados: {descargados}/{total}")

    return {"tipo": "Descarga de audio", "descargados": descargados, "pendientes": total}


def actualizar_biblioteca(discogs_token, descargar=False, on_progreso=None):
    """
    Encadena en un solo paso lo que antes eran 2 o 3 botones sueltos:
    enriquecer con Discogs, despues con MusicBrainz (sobre lo que siga
    faltando), y opcionalmente descargar el audio pendiente. Cada fase
    reporta su propio progreso (con el nombre de la fase delante, ya
    puesto por cada funcion) y esta funcion devuelve un resumen
    combinado de las 3, para mostrar un solo mensaje final en vez de
    tener que leer el log linea a linea.
    """

    print("=" * 60)
    print("ACTUALIZANDO BIBLIOTECA")
    print("=" * 60)
    print()

    resumen_discogs = enriquecer_discogs(discogs_token, on_progreso=on_progreso)

    print()
    resumen_musicbrainz = enriquecer_musicbrainz(on_progreso=on_progreso)

    resumen_descarga = None
    if descargar:
        print()
        resumen_descarga = descargar_pendientes(on_progreso=on_progreso)

    print()
    print("=" * 60)
    print("Biblioteca actualizada.")

    resultado = {
        "tipo": "Actualizar biblioteca",
        "Discogs — encontrados": f"{resumen_discogs['encontrados']}/{resumen_discogs['revisados']}",
        "MusicBrainz — encontrados": f"{resumen_musicbrainz['encontrados']}/{resumen_musicbrainz['revisados']}",
    }
    if resumen_musicbrainz["sin_conexion"]:
        resultado["MusicBrainz — sin conexión"] = resumen_musicbrainz["sin_conexion"]
    if resumen_descarga is not None:
        resultado["Descargados"] = f"{resumen_descarga['descargados']}/{resumen_descarga['pendientes']}"

    return resultado


def exportar_biblioteca():
    repo = TrackRepository()
    biblioteca = repo.get_all()
    archivo = save_library(biblioteca)
    print(f"Excel generado: {archivo}")
    return {"tipo": "Exportación a Excel", "Archivo": archivo}
