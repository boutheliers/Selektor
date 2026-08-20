import time
import requests

HEADERS = {
    "User-Agent": "TrackCollectorApp/0.1 (contacto: enrique@example.com)",
}

BASE_URL = "https://musicbrainz.org/ws/2/recording"


def peticion_con_reintentos(params, intentos=6):
    espera = 2

    for intento in range(1, intentos + 1):
        sesion = requests.Session()
        sesion.headers.update(HEADERS)

        try:
            r = sesion.get(BASE_URL, params=params, timeout=20)
            time.sleep(1.0)

            if r.status_code == 503:
                print(f"    [503, esperando {espera * 3}s...]")
                time.sleep(espera * 3)
                continue

            return r

        except requests.exceptions.RequestException as e:
            print(f"    [fallo (intento {intento}/{intentos}): {type(e).__name__}, sesion nueva, esperando {espera}s...]")
            time.sleep(espera)
            espera = min(espera * 2, 30)

        finally:
            sesion.close()

    return None


def buscar(artist, track):
    query = f'artist:"{artist}" AND recording:"{track}"'
    params = {"query": query, "fmt": "json", "limit": 5}

    print(f"--- {artist} - {track} ---")

    r = peticion_con_reintentos(params)

    if r is None:
        print("SIN CONEXION tras todos los reintentos (esto NO significa que no haya match)")
        print()
        return

    data = r.json()
    recordings = data.get("recordings", [])
    print(f"resultados: {len(recordings)}")

    for rec in recordings[:3]:
        artist_credit = rec.get("artist-credit", [])
        nombre = artist_credit[0].get("name") if artist_credit else "?"
        print(f"  score={rec.get('score')} | {nombre} - {rec.get('title')}")

    print()


buscar("Jon Hopkins", "Singularity")
print("SCRIPT TERMINADO")
