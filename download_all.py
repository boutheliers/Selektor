import sqlite3
import shutil
from datetime import datetime
from services.downloader import DownloaderService
from database.repository import TrackRepository

DB_PATH = "database/tracks.db"


def hacer_backup():
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    destino = f"database/tracks_backup_{marca}.db"
    shutil.copyfile(DB_PATH, destino)
    print(f"Backup creado: {destino}")


def cargar_tracks_pendientes():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        SELECT id, artist, track, url
        FROM tracks
        WHERE url IS NOT NULL AND url != ''
          AND (downloaded IS NULL OR downloaded = 0)
        ORDER BY id
    """)
    rows = cur.fetchall()
    conn.close()
    return rows


def main():
    hacer_backup()

    servicio = DownloaderService(carpeta="downloads")
    repositorio = TrackRepository()

    tracks = cargar_tracks_pendientes()

    print(f"Tracks pendientes de descargar: {len(tracks)}")
    print("Esto va a tardar bastante (descarga real + analisis de audio, uno a uno).")
    print("Puedes interrumpir con Ctrl+C en cualquier momento: los ya descargados")
    print("se saltan automaticamente la proxima vez que lo ejecutes.")
    print()

    descargados = 0
    fallidos = []

    for track_id, artist, title, url in tracks:

        etiqueta = f"{artist} - {title}" if artist else title
        print(f"[{track_id}] {etiqueta} ...", flush=True)

        resultado = servicio.procesar_track(track_id, artist, title, url)

        if resultado is None:
            print("    FALLO: no se pudo descargar")
            fallidos.append(track_id)
            continue

        cambiados = repositorio.enriquecer_campos(track_id, resultado)
        descargados += 1

        print(f"    OK -> bpm={resultado['bpm']} key={resultado['key']!r} campos: {cambiados}")

    print()
    print("=" * 60)
    print(f"Descargados y analizados: {descargados}/{len(tracks)}")
    print(f"Fallidos: {len(fallidos)} -> {fallidos}")


if __name__ == "__main__":
    main()