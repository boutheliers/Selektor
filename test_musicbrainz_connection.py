import time
import requests

HEADERS = {
    "User-Agent": "TrackCollectorApp/0.1 (contacto: enrique@example.com)",
}

BASE_URL = "https://musicbrainz.org/ws/2/recording"


def peticion_con_reintentos(params, intentos=3):
    espera = 2

    for intento in range(1, intentos + 1):
        try:
            r = requests.get(BASE_URL, params=params, headers=HEADERS, timeout=15)
            time.sleep(1.0)  # 1 peticion por segundo, sin excepciones

            if r.status_code == 503:
                print(f"    [503: limite de tasa activado, esperando {espera * 3}s...]")
                time.sleep(espera * 3)
                continue

            return r

        except requests.exceptions.RequestException as e:
            print(f"    [fallo de conexion (intento {intento}/{intentos}): {type(e).__name__}, reintentando en {espera}s...]")
            time.sleep(espera)
            espera *= 2

    return None


def buscar(artist, track):
    query = f'artist:"{artist}" AND recording:"{track}"'
    params = {"query": query, "fmt": "json", "limit": 5}

    print(f"--- {artist} - {track} ---")

    r = peticion_con_reintentos(params)

    if r is None:
        print("ERROR: no se pudo conectar tras varios intentos")
        print()
        return

    print(f"status: {r.status_code}")

    if r.status_code != 200:
        print("ERROR:", r.text[:300])
        print()
        return

    data = r.json()
    recordings = data.get("recordings", [])
    print(f"resultados: {len(recordings)}")

    for rec in recordings:
        artist_credit = rec.get("artist-credit", [])
        nombre_artista = artist_credit[0].get("name") if artist_credit else "?"
        print(f"  score={rec.get('score')} | {nombre_artista} - {rec.get('title')} | id={rec.get('id')}")
        releases = rec.get("releases", [])
        for rel in releases[:2]:
            print(f"      release: {rel.get('title')} | date={rel.get('date')} | country={rel.get('country')}")

    print()


CASOS = [
    ("Modern Process", "Superfilter"),
    ("Max Underson", "Xterm"),
    ("BRYZ", "Suflet"),
    ("Constratti", "Lost Paradise"),
]

for artist, track in CASOS:
    buscar(artist, track)