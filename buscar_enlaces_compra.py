import sqlite3
import urllib.parse
import unicodedata
import re
import os

DB_PATH = "database/tracks.db"


def limpiar_label(label):
    """
    Descarta labels que son en realidad placeholders de Discogs
    ('Not On Label...') y quita sufijos de desambiguacion tipo
    ' (2)', que no forman parte del nombre real del sello.
    """
    if not label:
        return ""
    if label.strip().lower().startswith("not on label"):
        return ""
    return re.sub(r"\s*\(\d+\)\s*$", "", label).strip()


def cargar_tracks():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        SELECT id, artist, track, version, label
        FROM tracks
        WHERE artist IS NOT NULL AND artist != ''
        ORDER BY id
    """)
    rows = cur.fetchall()
    conn.close()
    return rows


def generar_enlaces(artist, track, version, label):
    titulo = f"{track} ({version})" if version else track
    label_limpio = limpiar_label(label)

    consulta_base = unicodedata.normalize("NFC", f"{artist} {titulo}".strip())
    consulta_bandcamp = unicodedata.normalize(
        "NFC",
        f"{artist} {titulo} {label_limpio}".strip() if label_limpio else consulta_base
    )

    return {
        "bandcamp": f"https://bandcamp.com/search?q={urllib.parse.quote(consulta_bandcamp)}",
        "beatport": f"https://www.beatport.com/search/tracks?q={urllib.parse.quote(consulta_base)}",
    }


def main():
    tracks = cargar_tracks()

    print(f"Generando enlaces de busqueda para {len(tracks)} tracks...")
    print()

    os.makedirs("output", exist_ok=True)
    lineas = ["id\tartista\ttrack\tbandcamp\tbeatport"]

    for track_id, artist, title, version, label in tracks:
        enlaces = generar_enlaces(artist, title, version, label)
        etiqueta = f"{artist} - {title}" + (f" ({version})" if version else "")

        print(f"[{track_id}] {etiqueta}")
        print(f"    Bandcamp: {enlaces['bandcamp']}")
        print(f"    Beatport: {enlaces['beatport']}")
        print()

        lineas.append(f"{track_id}\t{artist}\t{title}\t{enlaces['bandcamp']}\t{enlaces['beatport']}")

    ruta = "output/enlaces_compra.tsv"
    with open(ruta, "w", encoding="utf-8") as f:
        f.write("\n".join(lineas))

    print(f"Guardado en: {ruta} (abrible con Excel)")


if __name__ == "__main__":
    main()