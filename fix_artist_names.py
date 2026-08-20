import sqlite3
import shutil
from datetime import datetime

DB_PATH = "database/tracks.db"

# Solo las filas con el patron mecanico confirmado (combo "A/B" repetido
# como "A" y "B" sueltos). La 42/43 (Sau Poler / Pau Soler Medina) NO
# se tocan: no hay forma fiable de saber si son alias o dos personas
# distintas sin datos externos (Discogs/MusicBrainz).
CORRECCIONES = {
    35: "Frank De Wulf, Dj HMC",
    36: "Frank De Wulf, Dj HMC",
}


def hacer_backup():
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    destino = f"database/tracks_backup_{marca}.db"
    shutil.copyfile(DB_PATH, destino)
    print(f"Backup creado: {destino}")


def corregir():
    hacer_backup()

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    for track_id, nuevo_artista in CORRECCIONES.items():

        cursor.execute("SELECT artist, track FROM tracks WHERE id = ?", (track_id,))
        row = cursor.fetchone()

        if row is None:
            print(f"AVISO: no existe la fila {track_id}, se omite")
            continue

        artista_actual, titulo = row
        print(f"Fila {track_id} ({titulo}): {artista_actual!r} -> {nuevo_artista!r}")

        cursor.execute(
            "UPDATE tracks SET artist = ? WHERE id = ?",
            (nuevo_artista, track_id)
        )

    conn.commit()
    conn.close()

    print()
    print("Correccion aplicada.")


if __name__ == "__main__":
    corregir()