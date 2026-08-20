from database.connection import get_connection


conn = get_connection()
cursor = conn.cursor()


cursor.execute("""
    SELECT
        id,
        artist,
        track,
        version,
        channel,
        url
    FROM tracks
    ORDER BY id
    LIMIT 20
""")


rows = cursor.fetchall()


print(f"\nHay {len(rows)} canciones mostradas:\n")


for i, row in enumerate(rows, start=1):

    track_id = row[0]
    artist = row[1] or ""
    title = row[2] or ""
    version = row[3] or ""

    print(
        f"{i}. "
        f"ID: {track_id} | "
        f"{artist} | "
        f"{title} | "
        f"{version}"
    )


print("\n" + "=" * 50)
print("DUPLICADOS POR TÍTULO")
print("=" * 50)


cursor.execute("""
    SELECT
        track,
        COUNT(*) AS total
    FROM tracks
    GROUP BY track
    HAVING COUNT(*) > 1
    ORDER BY total DESC
""")


duplicates = cursor.fetchall()


if not duplicates:

    print("No hay títulos duplicados.")

else:

    for title, total in duplicates:

        print(
            f"{title}: "
            f"{total} registros"
        )


conn.close()