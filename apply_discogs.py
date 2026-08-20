import sqlite3
import shutil
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

from services.discogs import DiscogsService
from database.repository import TrackRepository

DB_PATH = "database/tracks.db"


def hacer_backup():
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    destino = f"database/tracks_backup_{marca}.db"
    shutil.copyfile(DB_PATH, destino)
    print(f"Backup creado: {destino}")


def cargar_tracks_con_artista():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        SELECT id, artist, track, album
        FROM tracks
        WHERE artist IS NOT NULL AND artist != ''
        ORDER BY id
    """)
    rows = cur.fetchall()
    conn.close()
    return rows


def main():
    hacer_backup()

    servicio = DiscogsService()
    repositorio = TrackRepository()

    tracks = cargar_tracks_con_artista()

    print(f"Procesando {len(tracks)} tracks con artista conocido...")
    print()

    encontrados = 0
    enriquecidos = 0

    for track_id, artist, track, album in tracks:

        print(f"[{track_id}] {artist} - {track}", end=" ... ", flush=True)

        resultado = servicio.buscar_track(artist, track, album)

        if resultado is None:
            print("sin coincidencia")
            continue

        encontrados += 1

        campos = {
            "label": resultado["label"],
            "catalog": resultado["catalog"],
            "genre": resultado["genre"],
            "style": resultado["style"],
            "country": resultado["country"],
            "year": resultado["year"],
        }

        cambiados = repositorio.enriquecer_campos(track_id, campos)

        if cambiados:
            enriquecidos += 1
            print(f"ENRIQUECIDO ({resultado['_fuente_titulo']}) -> {cambiados}")
        else:
            print(f"match ({resultado['_fuente_titulo']}) pero ya no habia nada vacio")

    print()
    print("=" * 60)
    print(f"Coincidencias en Discogs: {encontrados}/{len(tracks)}")
    print(f"Tracks realmente enriquecidos: {enriquecidos}")


if __name__ == "__main__":
    main()