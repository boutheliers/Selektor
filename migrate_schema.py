"""
Migracion de esquema: anade a la tabla 'tracks' las columnas que ya
existen en el modelo Track (models/track.py) pero que todavia no
existen en la base de datos.

No borra ni modifica ningun dato existente. Solo anade columnas
nuevas (quedan a NULL o a su valor por defecto en los registros
que ya tienes). Crea un backup automatico antes de tocar nada.
"""

import sqlite3
import shutil
from datetime import datetime

DB_PATH = "database/tracks.db"

# Columnas que YA existen en tracks (no se tocan):
# id, artist, track, version, label, catalog, year, genre, style,
# country, channel, url, source

NUEVAS_COLUMNAS = [
    ("album", "TEXT DEFAULT ''"),
    ("release_date", "TEXT DEFAULT ''"),
    ("substyle", "TEXT DEFAULT ''"),
    ("bpm", "REAL"),
    ('"key"', "TEXT DEFAULT ''"),
    ("duration", "REAL"),
    ("bitrate", "INTEGER"),
    ("sample_rate", "INTEGER"),
    ("audio_format", "TEXT DEFAULT ''"),
    ("soundcloud_url", "TEXT DEFAULT ''"),
    ("discogs_url", "TEXT DEFAULT ''"),
    ("musicbrainz_url", "TEXT DEFAULT ''"),
    ("bandcamp_url", "TEXT DEFAULT ''"),
    ("spotify_url", "TEXT DEFAULT ''"),
    ("musicbrainz_id", "TEXT DEFAULT ''"),
    ("discogs_id", "TEXT DEFAULT ''"),
    ("downloaded", "INTEGER DEFAULT 0"),
    ("file_path", "TEXT DEFAULT ''"),
    ("cover_path", "TEXT DEFAULT ''"),
    ("notes", "TEXT DEFAULT ''"),
    ("rating", "INTEGER"),
    ("favorite", "INTEGER DEFAULT 0"),
    ("created_at", "TEXT DEFAULT ''"),
    ("updated_at", "TEXT DEFAULT ''"),
    ("last_played", "TEXT DEFAULT ''"),
]


def hacer_backup():
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    destino = f"database/tracks_backup_{marca}.db"
    shutil.copyfile(DB_PATH, destino)
    print(f"Backup creado: {destino}")


def obtener_columnas_actuales(cursor):
    cursor.execute("PRAGMA table_info(tracks)")
    return {row[1] for row in cursor.fetchall()}


def migrar():
    hacer_backup()

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    columnas_actuales = obtener_columnas_actuales(cursor)

    print(f"Columnas actuales en 'tracks' ({len(columnas_actuales)}): {sorted(columnas_actuales)}")
    print()

    anadidas = 0

    for nombre, tipo in NUEVAS_COLUMNAS:
        nombre_limpio = nombre.strip('"')

        if nombre_limpio in columnas_actuales:
            print(f"- {nombre_limpio}: ya existe, se omite")
            continue

        sql = f"ALTER TABLE tracks ADD COLUMN {nombre} {tipo}"
        cursor.execute(sql)
        print(f"+ {nombre_limpio}: anadida ({tipo})")
        anadidas += 1

    conn.commit()

    cursor.execute("SELECT COUNT(*) FROM tracks")
    total = cursor.fetchone()[0]

    cursor.execute("PRAGMA table_info(tracks)")
    columnas_finales = [row[1] for row in cursor.fetchall()]

    conn.close()

    print()
    print(f"Migracion completada. Columnas anadidas: {anadidas}")
    print(f"Total de tracks (sin tocar): {total}")
    print(f"Columnas finales ({len(columnas_finales)}): {columnas_finales}")


if __name__ == "__main__":
    migrar()