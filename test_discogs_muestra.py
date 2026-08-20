import os
import time
from dotenv import load_dotenv
import requests

load_dotenv()

token = os.getenv("DISCOGS_TOKEN")

headers = {
    "Authorization": f"Discogs token={token}",
    "User-Agent": "TrackCollectorApp/0.1",
}

# 12 tracks representativos de los distintos escenarios de tu biblioteca
MUESTRA = [
    {"id": 3, "artist": "Varhat", "track": "Khū", "album": "Vrht777"},
    {"id": 4, "artist": "Theo Muller", "track": "Attentifs ensemble", "album": "Finistère amer"},
    {"id": 14, "artist": "Cyspe", "track": "Nexus", "album": "After This World EP"},
    {"id": 22, "artist": "Max Underson", "track": "Xterm", "album": "Terra Brasilis"},
    {"id": 26, "artist": "BRYZ", "track": "Suflet", "album": "Gizeh"},
    {"id": 37, "artist": "DJ HMC", "track": "6 A.M.", "album": "6 A.M. / Marauder"},
    {"id": 46, "artist": "David Carretta", "track": "Shock Treatment", "album": ""},
    {"id": 47, "artist": "Legowelt", "track": "Disco Rout", "album": "Disco Rout Remixes"},
    {"id": 49, "artist": "Claro Intelecto", "track": "Peace of Mind", "album": "In Vitro - Volume One"},
    {"id": 5, "artist": "", "track": "Equinoxe", "album": ""},
    {"id": 8, "artist": "", "track": "The Universe", "album": ""},
    {"id": 7, "artist": "Cosmjn", "track": "Butterfly Drop", "album": ""},
]


def parece_catalogo(texto):
    if not texto:
        return False
    if " " in texto:
        return False
    if len(texto) > 15:
        return False
    tiene_letra = any(c.isalpha() for c in texto)
    tiene_numero = any(c.isdigit() for c in texto)
    return tiene_letra and tiene_numero


def buscar(params):
    r = requests.get(
        "https://api.discogs.com/database/search",
        params=params,
        headers=headers,
    )
    time.sleep(1.1)  # respetar el rate limit (60/min)
    if r.status_code != 200:
        return [], r.status_code
    return r.json().get("results", []), r.status_code


def probar_track(item):
    print("=" * 70)
    print(f"ID {item['id']}: {item['artist']!r} - {item['track']!r} | album={item['album']!r}")

    # Estrategia 1: catno, si el album parece un catalogo
    if parece_catalogo(item["album"]):
        resultados, status = buscar({"catno": item["album"], "type": "release"})
        print(f"  [1] catno={item['album']!r} -> {len(resultados)} resultado(s)")
        if resultados:
            r = resultados[0]
            print(f"      -> {r.get('title')} | label={r.get('label')} | genre={r.get('genre')} | style={r.get('style')}")
            return "catno", r

    # Estrategia 2: artist + release_title
    if item["artist"] and item["album"]:
        resultados, status = buscar({"artist": item["artist"], "release_title": item["album"], "type": "release"})
        print(f"  [2] artist+release_title -> {len(resultados)} resultado(s)")
        if resultados:
            r = resultados[0]
            print(f"      -> {r.get('title')} | label={r.get('label')} | genre={r.get('genre')} | style={r.get('style')}")
            return "artist+release_title", r

    # Estrategia 3: solo release_title (album si hay, si no el track)
    titulo_busqueda = item["album"] or item["track"]
    resultados, status = buscar({"release_title": titulo_busqueda, "type": "release"})
    print(f"  [3] release_title={titulo_busqueda!r} -> {len(resultados)} resultado(s)")
    if resultados:
        r = resultados[0]
        print(f"      -> {r.get('title')} | label={r.get('label')} | genre={r.get('genre')} | style={r.get('style')}")
        return "release_title", r

    # Estrategia 4: texto libre con artista + track
    consulta = f"{item['artist']} {item['track']}".strip()
    resultados, status = buscar({"q": consulta, "type": "release"})
    print(f"  [4] q={consulta!r} -> {len(resultados)} resultado(s)")
    if resultados:
        r = resultados[0]
        print(f"      -> {r.get('title')} | label={r.get('label')} | genre={r.get('genre')} | style={r.get('style')}")
        return "q libre", r

    print("  SIN COINCIDENCIA en ninguna estrategia")
    return None, None


resumen = {}

for item in MUESTRA:
    estrategia, resultado = probar_track(item)
    resumen[item["id"]] = estrategia

print()
print("=" * 70)
print("RESUMEN")
print("=" * 70)
aciertos = 0
for item in MUESTRA:
    estrategia = resumen[item["id"]]
    if estrategia:
        aciertos += 1
    print(f"  ID {item['id']:3} ({item['track']:25}): {estrategia or 'sin match'}")

print()
print(f"Aciertos: {aciertos}/{len(MUESTRA)}")