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


def enriquecer_discogs(token):
    repo = TrackRepository()
    servicio = DiscogsService(token=token)

    tracks = _tracks_sin_label()
    print(f"Tracks a enriquecer con Discogs: {len(tracks)}")
    print()

    encontrados = 0

    for track_id, artist, track, album, version in tracks:
        print(f"[{track_id}] {artist} - {track} ...", end=" ")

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
    print(f"Enriquecidos con Discogs: {encontrados}/{len(tracks)}")


def enriquecer_musicbrainz():
    repo = TrackRepository()
    servicio = MusicBrainzService()

    tracks = _tracks_sin_label()
    print(f"Tracks a enriquecer con MusicBrainz: {len(tracks)}")
    print()

    encontrados = 0

    for track_id, artist, track, album, version in tracks:
        print(f"[{track_id}] {artist} - {track} ...", end=" ")

        try:
            resultado = servicio.buscar_track(artist, track, version)
        except ConexionFallida as e:
            print(f"SIN CONEXION ({e})")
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
    print(f"Enriquecidos con MusicBrainz: {encontrados}/{len(tracks)}")


def descargar_pendientes():
    repo = TrackRepository()
    servicio = DownloaderService(carpeta="downloads")

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        SELECT id, artist, track, url
        FROM tracks
        WHERE url IS NOT NULL AND url != ''
          AND (downloaded IS NULL OR downloaded = 0)
        ORDER BY id
    """)
    tracks = cur.fetchall()
    conn.close()

    print(f"Tracks pendientes de descargar: {len(tracks)}")
    print()

    descargados = 0

    for track_id, artist, title, url in tracks:
        etiqueta = f"{artist} - {title}" if artist else title
        print(f"[{track_id}] {etiqueta} ...", end=" ")

        resultado = servicio.procesar_track(track_id, artist, title, url)

        if resultado is None:
            print("FALLO")
            continue

        repo.enriquecer_campos(track_id, resultado)
        descargados += 1
        print(f"OK -> bpm={resultado['bpm']} key={resultado['key']!r}")

    print()
    print(f"Descargados: {descargados}/{len(tracks)}")


def exportar_biblioteca():
    repo = TrackRepository()
    biblioteca = repo.get_all()
    archivo = save_library(biblioteca)
    print(f"Excel generado: {archivo}")
