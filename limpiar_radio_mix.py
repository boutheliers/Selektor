import sqlite3
import os
import shutil

db_path = os.path.join(os.environ["APPDATA"], "Selektor", "database", "tracks.db")
print(f"Usando base de datos: {db_path}\n")

# Copia de seguridad antes de tocar nada
backup_path = db_path + ".bak"
shutil.copy2(db_path, backup_path)
print(f"Copia de seguridad creada en: {backup_path}\n")

conn = sqlite3.connect(db_path)
cur = conn.cursor()

cur.execute("SELECT COUNT(*) FROM tracks")
total = cur.fetchone()[0]
print(f"Total de tracks en la base de datos: {total}\n")

cur.execute("SELECT id, artist, track, created_at FROM tracks ORDER BY id DESC LIMIT 15")
print("Los 15 tracks con el id mas alto (los importados mas recientemente):\n")
for id_, artist, track, created_at in cur.fetchall():
    print(f"  {id_}: {artist} - {track}  (creado: {created_at})")

print()
respuesta = input(
    "Mirando la lista de arriba: escribe el ID a partir del cual (inclusive) "
    "quieres borrar todo por pertenecer al radio mix no deseado, "
    "o pulsa Enter para no borrar nada: "
).strip()

if respuesta:
    id_desde = int(respuesta)
    cur.execute("SELECT COUNT(*) FROM tracks WHERE id >= ?", (id_desde,))
    cuantos = cur.fetchone()[0]
    confirmar = input(
        f"Esto va a borrar {cuantos} tracks (id >= {id_desde}). "
        f"Escribe 'si' para confirmar: "
    ).strip().lower()
    if confirmar == "si":
        cur.execute("DELETE FROM tracks WHERE id >= ?", (id_desde,))
        conn.commit()
        print(f"Borrados {cuantos} tracks.")
    else:
        print("Cancelado, no se ha borrado nada.")
else:
    print("No se ha borrado nada.")

conn.close()