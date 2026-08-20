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
    r = requests.get("https://api.discogs.com/database/search", params=params, headers=headers)
    time.sleep(1.1)
    if r.status_code != 200:
        return []
    return r.json().get("results", [])


def track_en_tracklist(release_id, track_conocido):
    """
    Pide el detalle de una release y comprueba si el track buscado
    aparece de verdad en su tracklist. Esta es la unica forma fiable
    de confirmar un match cuando llegamos por un camino "suelto".
    """
    r = requests.get(f"https://api.discogs.com/releases/{release_id}", headers=headers)
    time.sleep(1.1)
    if r.status_code != 200:
        return False

    data = r.json()
    objetivo = normalizar(track_conocido)

    for pista in data.get("tracklist", []):
        titulo_pista = normalizar(pista.get("title", ""))
        if not titulo_pista:
            continue
        if objetivo in titulo_pista or titulo_pista in objetivo:
            return True

    return False


def primero_verificado_con_tracklist(resultados, item):
    """
    Para caminos sueltos: exige artista Y presencia real en la
    tracklist antes de aceptar.
    """
    for r in resultados:
        if not artista_coincide(item["artist"], r):
            continue
        release_id = r.get("id")
        if not release_id:
            continue
        if track_en_tracklist(release_id, item["track"]):
            return r
    return None


def probar_track(item):
    print("=" * 70)
    print(f"ID {item['id']}: {item['artist']!r} - {item['track']!r} | album={item['album']!r}")

    if parece_catalogo(item["album"]):
        resultados = buscar({"catno": item["album"], "type": "release"})
        print(f"  [1] catno -> {len(resultados)} resultado(s)")
        if resultados:
            r = resultados[0]
            print(f"      OK (confianza alta, catno) -> {r.get('title')} | genre={r.get('genre')}")
            return "catno", r

    if item["artist"] and item["album"]:
        resultados = buscar({"artist": item["artist"], "release_title": item["album"], "type": "release"})
        print(f"  [2] artist+release_title -> {len(resultados)} resultado(s)")
        if resultados:
            r = resultados[0]
            print(f"      OK (confianza alta, Discogs filtro por artista+titulo) -> {r.get('title')} | genre={r.get('genre')}")
            return "artist+release_title", r

    if not item["artist"]:
        print("  Sin artista conocido: no se intenta busqueda suelta")
        print("  SIN COINCIDENCIA FIABLE")
        return None, None

    titulo_busqueda = item["album"] or item["track"]
    resultados = buscar({"release_title": titulo_busqueda, "type": "release"})
    r = primero_verificado_con_tracklist(resultados, item)
    print(f"  [3] release_title -> {len(resultados)} candidatos, verificado con tracklist: {'si' if r else 'NINGUNO'}")
    if r:
        print(f"      OK (verificado en tracklist) -> {r.get('title')} | genre={r.get('genre')}")
        return "release_title + tracklist", r

    consulta = f"{item['artist']} {item['track']}".strip()
    resultados = buscar({"q": consulta, "type": "release"})
    r = primero_verificado_con_tracklist(resultados, item)
    print(f"  [4] q libre -> {len(resultados)} candidatos, verificado con tracklist: {'si' if r else 'NINGUNO'}")
    if r:
        print(f"      OK (verificado en tracklist) -> {r.get('title')} | genre={r.get('genre')}")
        return "q libre + tracklist", r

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