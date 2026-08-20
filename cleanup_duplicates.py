from database.connection import get_connection


TRACKS_TO_DELETE = [6]


conn = get_connection()
cursor = conn.cursor()


eliminados = 0


for track_id in TRACKS_TO_DELETE:

    cursor.execute("""
        SELECT artist, track, version
        FROM tracks
        WHERE id = ?
    """, (track_id,))

    track = cursor.fetchone()

    if track is None:

        print(f"ID {track_id}: no existe.")

        continue

    artist = track[0] or ""
    title = track[1] or ""
    version = track[2] or ""

    print(
        f"Eliminando ID {track_id}: "
        f"{artist} - {title} {version}"
    )

    # Primero eliminamos las relaciones con tags
    cursor.execute("""
        DELETE FROM track_tags
        WHERE track_id = ?
    """, (track_id,))

    # Después eliminamos el track
    cursor.execute("""
        DELETE FROM tracks
        WHERE id = ?
    """, (track_id,))

    if cursor.rowcount == 1:
        eliminados += 1


conn.commit()
conn.close()


print()
print("Limpieza completada.")
print(f"Tracks realmente eliminados: {eliminados}")