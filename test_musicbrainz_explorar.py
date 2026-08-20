import time
import requests

HEADERS = {
    "User-Agent": "TrackCollectorApp/0.1 (contacto: enrique@example.com)",
}

BASE_URL = "https://musicbrainz.org/ws/2/recording"

sesion = requests.Session()
sesion.headers.update(HEADERS)


def peticion_con_reintentos(params, intentos=5):
    espera = 2
    for intento in range(1, intentos + 1):
        try:
            r = sesion.get(BASE_URL, params=params, timeout=20)
            time.sleep(1.0)
            if r.status_code == 503:
                print(f"    [503, esperando {espera * 3}s...]")
                time.sleep(espera * 3)
                continue
            return r
        except requests.exceptions.RequestException as e:
            print(f"    [fallo (intento {intento}/{intentos}): {type(e).__name__}, esperando {espera}s...]")
            time.sleep(espera)
            espera = min(espera * 2, 20)
    return None


def buscar(artist, track):
    query = f'artist:"{artist}" AND recording:"{track}"'
    params = {"query": query, "fmt": "json", "limit": 5}

    print(f"--- {artist} - {track} ---")

    r = peticion_con_reintentos(params)
    if r is None or r.status_code != 200:
        print("ERROR")
        print()
        return

    data = r.json()
    recordings = data.get("recordings", [])
    print(f"resultados: {len(recordings)}")

    for rec in recordings[:5]:
        artist_credit = rec.get("artist-credit", [])
        nombre_artista = artist_credit[0].get("name") if artist_credit else "?"
        releases = rec.get("releases", [])
        primera_release = releases[0] if releases else {}
        print(f"  score={rec.get('score')} | {nombre_artista} - {rec.get('title')}")
        print(f"      release: {primera_release.get('title')} | date={primera_release.get('date')} | country={primera_release.get('country')} | release_id={primera_release.get('id')}")

    print()


CASOS = [
    ("Jon Hopkins", "Singularity"),
    ("Squaremann", "345031"),
    ("Human Robot", "Cross The Rulez"),
    ("Paul Quzz", "0616"),
]

for artist, track in CASOS:
    buscar(artist, track)

print("SCRIPT TERMINADO")