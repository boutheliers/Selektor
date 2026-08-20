import os
import unicodedata
from dotenv import load_dotenv
import requests

load_dotenv()

token = os.getenv("DISCOGS_TOKEN")

headers = {
    "Authorization": f"Discogs token={token}",
    "User-Agent": "TrackCollectorApp/0.1",
}


def normalizar(texto):
    texto = texto.lower()
    texto = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in texto if not unicodedata.combining(c))


r = requests.get(
    "https://api.discogs.com/database/search",
    params={"q": "David Carretta Shock Treatment", "type": "release", "per_page": 50},
    headers=headers,
)
resultados = r.json().get("results", [])

objetivo = normalizar("Shock Treatment")

for res in resultados:
    if "david carretta" not in normalizar(res.get("title", "")):
        continue

    release_id = res.get("id")
    print(f"Release: {res.get('title')} (id={release_id})")

    detalle = requests.get(f"https://api.discogs.com/releases/{release_id}", headers=headers).json()

    print("Tracklist completa:")
    for pista in detalle.get("tracklist", []):
        titulo_pista = pista.get("title", "")
        titulo_norm = normalizar(titulo_pista)
        coincide = objetivo in titulo_norm or titulo_norm in objetivo
        marca = " <-- MATCH" if coincide else ""
        print(f"    {pista.get('position', ''):6} {titulo_pista!r}{marca}")

    print()