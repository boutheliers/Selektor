import sqlite3
import shutil
from datetime import datetime

DB_PATH = "database/tracks.db"
IDS_A_BORRAR = [56, 57]


def hacer_backup():
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    destino = f"database/tracks_backup_{marca}.db"
    shutil.copyfile(DB_PATH, destino)
    print(f"Backup creado: {destino}")


def limpiar():
    hacer_backup()

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    placeholders = ",".join("?" for _ in IDS_A_BORRAR)

    cursor.execute(
        f"SELECT id, artist, track, version, source, url FROM tracks WHERE id IN ({placeholders})",
        IDS_A_BORRAR
    )
    filas = cursor.fetchall()

    print("Filas que se van a borrar:")
    for fila in filas:
        print(f"  {fila}")

    if len(filas) != len(IDS_A_BORRAR):
        print("AVISO: no se encontraron todas las filas esperadas, revisa antes de continuar.")

    cursor.execute(
        f"DELETE FROM tracks WHERE id IN ({placeholders})",
        IDS_A_BORRAR
    )

    conn.commit()

    cursor.execute("SELECT COUNT(*) FROM tracks")
    total = cursor.fetchone()[0]

    conn.close()

    print()
    print(f"Borradas: {cursor.rowcount if cursor.rowcount != -1 else len(filas)}")
    print(f"Total de tracks ahora: {total}")


if __name__ == "__main__":
    limpiar()