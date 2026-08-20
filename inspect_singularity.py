from database.connection import get_connection


conn = get_connection()

rows = conn.execute("""
    SELECT id, artist, track, version, source
    FROM tracks
    WHERE track = 'Singularity'
""").fetchall()

conn.close()


print("REGISTROS DE SINGULARITY")
print("=" * 60)

for row in rows:
    print(f"ID:       {row[0]}")
    print(f"Artista:  {row[1]}")
    print(f"Tema:     {row[2]}")
    print(f"Versión:  {row[3]}")
    print(f"Fuente:   {row[4]}")
    print("-" * 60)