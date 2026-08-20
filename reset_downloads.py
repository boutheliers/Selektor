import sqlite3
import shutil
import os
from datetime import datetime

DB_PATH = "database/tracks.db"


def hacer_backup():
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    destino = f"database/tracks_backup_{marca}.db"
    shutil.copyfile(DB_PATH, destino)
    print(f"Backup creado: {destino}")


def resetear():
    hacer_backup()

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, artist, track, file_path
        FROM tracks
        WHERE downloaded = 1
    """)
    filas = cursor.fetchall()

    print(f"Tracks a resetear: {len(filas)}")

    borrados = 0
    no_encontrados = 0

    for track_id, artist, title, file_path in filas:
        if file_path and os.path.exists(file_path):
            os.remove(file_path)
            borrados += 1
            print(f"  [{track_id}] Borrado: {file_path}")
        else:
            no_encontrados += 1
            print(f"  [{track_id}] No encontrado en disco: {file_path!r}")

    cursor.execute("""
        UPDATE tracks
        SET bpm = NULL,
            key = '',
            duration = NULL,
            bitrate = NULL,
            sample_rate = NULL,
            audio_format = '',
            downloaded = 0,
            file_path = ''
        WHERE downloaded = 1
    """)

    conn.commit()

    cursor.execute("SELECT COUNT(*) FROM tracks WHERE downloaded = 1")
    quedan = cursor.fetchone()[0]

    conn.close()

    print()
    print(f"Archivos borrados del disco: {borrados}")
    print(f"No encontrados en disco: {no_encontrados}")
    print(f"Tracks con downloaded=1 restantes (deberia ser 0): {quedan}")


if __name__ == "__main__":
    resetear()