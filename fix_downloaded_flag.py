import sqlite3
import shutil
from datetime import datetime

DB_PATH = "database/tracks.db"


def hacer_backup():
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    destino = f"database/tracks_backup_{marca}.db"
    shutil.copyfile(DB_PATH, destino)
    print(f"Backup creado: {destino}")


def corregir():
    hacer_backup()

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, artist, track FROM tracks
        WHERE file_path IS NOT NULL AND file_path != ''
          AND downloaded = 0
    """)
    filas = cursor.fetchall()

    print(f"Filas a corregir: {len(filas)}")
    for fila in filas:
        print(f"  {fila}")

    cursor.execute("""
        UPDATE tracks
        SET downloaded = 1
        WHERE file_path IS NOT NULL AND file_path != ''
          AND downloaded = 0
    """)

    conn.commit()

    cursor.execute("SELECT COUNT(*) FROM tracks WHERE downloaded = 1")
    total = cursor.fetchone()[0]

    conn.close()

    print()
    print(f"Corregidas: {len(filas)}")
    print(f"Total downloaded=1 ahora: {total}")


if __name__ == "__main__":
    corregir()