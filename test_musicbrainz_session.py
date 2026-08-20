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
                print(f"    [503: limite de tasa, esperando {espera * 3}s...]")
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

    if r is None:
        print("ERROR: no se pudo conectar tras varios intentos")
        print()
        return

    print(f"status: {r.status_code}")
    if r.status_code == 200:
        data = r.json()
        print(f"resultados: {len(data.get('recordings', []))}")
    else:
        print("ERROR:", r.text[:300])
    print()


CASOS = [
    ("Max Underson", "Xterm"),
    ("BRYZ", "Suflet"),
]

for artist, track in CASOS:
    buscar(artist, track)

print("SCRIPT TERMINADO")
