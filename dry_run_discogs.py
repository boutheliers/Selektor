import sqlite3
from dotenv import load_dotenv
from services.discogs import DiscogsService

load_dotenv()

DB_PATH = "database/tracks.db"


def cargar_tracks():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        SELECT id, artist, track, album, label, catalog, genre, style, country, year
        FROM tracks
        ORDER BY id
    """)
    rows = cur.fetchall()
    conn.close()
    return rows


def main():
    servicio = DiscogsService()
    tracks = cargar_tracks()

    con_artista = [t for t in tracks if t[1]]
    sin_artista = [t for t in tracks if not t[1]]

    print(f"Total tracks: {len(tracks)}")
    print(f"Con artista conocido (se intenta Discogs): {len(con_artista)}")
    print(f"Sin artista (se omiten): {len(sin_artista)}")
    print()
    print("Esto puede tardar varios minutos (respeta el rate limit de Discogs)...")
    print()

    encontrados = 0
    cambios_reales = 0

    for row in con_artista:
        track_id, artist, track, album, label, catalog, genre, style, country, year = row

        print(f"[{track_id}] {artist} - {track}", end=" ... ", flush=True)

        resultado = servicio.buscar_track(artist, track, album)

        if resultado is None:
            print("sin coincidencia")
            continue

        encontrados += 1

        propuesta = {}
        if not label and resultado["label"]:
            propuesta["label"] = resultado["label"]
        if not catalog and resultado["catalog"]:
            propuesta["catalog"] = resultado["catalog"]
        if not genre and resultado["genre"]:
            propuesta["genre"] = resultado["genre"]
        if not style and resultado["style"]:
            propuesta["style"] = resultado["style"]
        if not country and resultado["country"]:
            propuesta["country"] = resultado["country"]

        if propuesta:
            cambios_reales += 1
            print(f"MATCH -> {resultado['_fuente_titulo']}")
            for campo, valor in propuesta.items():
                print(f"       {campo}: '' -> {valor!r}")
        else:
            print(f"match ({resultado['_fuente_titulo']}) pero nada vacio que rellenar")

    print()
    print("=" * 60)
    print(f"Tracks con coincidencia fiable en Discogs: {encontrados}/{len(con_artista)}")
    print(f"Tracks con algun campo nuevo que rellenar:  {cambios_reales}")
    print()
    print("Simulacion solamente. No se ha escrito nada en la base de datos.")


if __name__ == "__main__":
    main()