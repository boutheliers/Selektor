import sqlite3
from services.musicbrainz import MusicBrainzService, ConexionFallida

DB_PATH = "database/tracks.db"


def cargar_tracks_sin_label():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        SELECT id, artist, track, version, label, catalog, country, year
        FROM tracks
        WHERE artist IS NOT NULL AND artist != ''
          AND (label IS NULL OR label = '')
        ORDER BY id
    """)
    rows = cur.fetchall()
    conn.close()
    return rows


def main():
    servicio = MusicBrainzService()
    tracks = cargar_tracks_sin_label()

    print(f"Tracks con artista conocido y sin label todavia: {len(tracks)}")
    print("Esto puede tardar varios minutos (1 peticion/segundo + reintentos si hace falta)...")
    print()

    encontrados = 0
    fallos_conexion = []

    for row in tracks:
        track_id, artist, track, version, label, catalog, country, year = row

        etiqueta = f"{artist} - {track}" + (f" ({version})" if version else "")
        print(f"[{track_id}] {etiqueta}", end=" ... ", flush=True)

        try:
            resultado = servicio.buscar_track(artist, track, version)
        except ConexionFallida as e:
            print(f"SIN CONEXION ({e}) - reintentar mas tarde")
            fallos_conexion.append(track_id)
            continue

        if resultado is None:
            print("sin coincidencia")
            continue

        encontrados += 1

        propuesta = {}
        if not label and resultado["label"]:
            propuesta["label"] = resultado["label"]
        if not catalog and resultado["catalog"]:
            propuesta["catalog"] = resultado["catalog"]
        if not country and resultado["country"]:
            propuesta["country"] = resultado["country"]
        if not year and resultado["year"]:
            propuesta["year"] = resultado["year"]

        if propuesta:
            print(f"MATCH (score={resultado['_fuente_score']}) -> {resultado['_fuente_titulo']}")
            for campo, valor in propuesta.items():
                print(f"       {campo}: '' -> {valor!r}")
        else:
            print(f"match (score={resultado['_fuente_score']}) pero nada vacio que rellenar")

    print()
    print("=" * 60)
    print(f"Coincidencias en MusicBrainz: {encontrados}/{len(tracks)}")
    print(f"Fallos de conexion (no evaluados de verdad): {len(fallos_conexion)} -> {fallos_conexion}")
    print()
    print("Simulacion solamente. No se ha escrito nada en la base de datos.")


if __name__ == "__main__":
    main()