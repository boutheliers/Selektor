import os
import time
import unicodedata
from dotenv import load_dotenv
import requests

load_dotenv()

token = os.getenv("DISCOGS_TOKEN")

headers = {
    "Authorization": f"Discogs token={token}",
    "User-Agent": "TrackCollectorApp/0.1",
}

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


def normalizar(texto):
    texto = texto.lower()
    texto = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in texto if not unicodedata.combining(c))


def artista_coincide(artista_conocido, resultado):
    if not artista_conocido:
        return False
    titulo_resultado = normalizar(resultado.get("title", ""))
    return normalizar(artista_conocido) in titulo_resultado


def parece_catalogo(texto):
    if not texto or " " in texto or len(texto) > 15:
        return False
    return any(c.isalpha() for c in texto) and any(c.isdigit() for c in texto)


def buscar(params):
    params["per_page"] = 50
    r = requests.get(
        "https://api.discogs.com/database/search",
        params=params,
        headers=headers,
    )
    time.sleep(1.1)
    if r.status_code != 200:
        return []
    return r.json().get("results", [])


def primero_verificado(resultados, artista_conocido):
    for i, r in enumerate(resultados):
        if artista_coincide(artista_conocido, r):
            return i, r
    return None, None


def probar_track(item):
    print("=" * 70)
    print(f"ID {item['id']}: {item['artist']!r} - {item['track']!r} | album={item['album']!r}")

    if parece_catalogo(item["album"]):
        resultados = buscar({"catno": item["album"], "type": "release"})
        print(f"  [1] catno -> {len(resultados)} resultado(s) (sin verificar, catno es fiable de por si)")
        if resultados:
            r = resultados[0]
            print(f"      OK -> {r.get('title')} | genre={r.get('genre')} | style={r.get('style')}")
            return "catno", r

    if item["artist"] and item["album"]:
        resultados = buscar({"artist": item["artist"], "release_title": item["album"], "type": "release"})
        print(f"  [2] artist+release_title -> {len(resultados)} resultado(s) (Discogs ya filtra por artista)")
        if resultados:
            r = resultados[0]
            print(f"      OK -> {r.get('title')} | genre={r.get('genre')} | style={r.get('style')}")
            return "artist+release_title", r

    if not item["artist"]:
        print("  Sin artista conocido: no se intenta busqueda por titulo suelto (demasiado arriesgado)")
        print("  SIN COINCIDENCIA FIABLE")
        return None, None

    titulo_busqueda = item["album"] or item["track"]
    resultados = buscar({"release_title": titulo_busqueda, "type": "release"})
    pos, r = primero_verificado(resultados, item["artist"])
    print(f"  [3] release_title={titulo_busqueda!r} -> {len(resultados)} candidatos, verificado: {'si (#' + str(pos) + ')' if r else 'NINGUNO coincide con el artista'}")
    if r:
        print(f"      OK -> {r.get('title')} | genre={r.get('genre')} | style={r.get('style')}")
        return "release_title verificado", r

    consulta = f"{item['artist']} {item['track']}".strip()
    resultados = buscar({"q": consulta, "type": "release"})
    pos, r = primero_verificado(resultados, item["artist"])
    print(f"  [4] q={consulta!r} -> {len(resultados)} candidatos, verificado: {'si (#' + str(pos) + ')' if r else 'NINGUNO coincide con el artista'}")
    if r:
        print(f"      OK -> {r.get('title')} | genre={r.get('genre')} | style={r.get('style')}")
        return "q libre verificado", r

    print("  SIN COINCIDENCIA FIABLE")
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
    print(f"  ID {item['id']:3} ({item['track']:25}): {estrategia or 'sin match fiable'}")

print()
print(f"Coincidencias fiables: {aciertos}/{len(MUESTRA)}")