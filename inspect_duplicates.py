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
        source,
        url
    FROM tracks
    WHERE track = ?
    ORDER BY id
""", ("Singularity",))


rows = cursor.fetchall()


print("REGISTROS DE SINGULARITY")
print("=" * 60)


for row in rows:

    print(f"ID:       {row[0]}")
    print(f"Artista:  {row[1] or ''}")
    print(f"Tema:     {row[2] or ''}")
    print(f"Versión:  {row[3] or ''}")
    print(f"Canal:    {row[4] or ''}")
    print(f"Fuente:   {row[5] or ''}")
    print(f"URL:      {row[6] or ''}")
    print("-" * 60)


conn.close()