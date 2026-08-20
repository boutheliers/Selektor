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


def buscar(params, etiqueta):
    print(f"--- {etiqueta} ---")
    print(f"params: {params}")

    r = requests.get(
        "https://api.discogs.com/database/search",
        params=params,
        headers=headers,
    )

    data = r.json()
    resultados = data.get("results", [])
    print(f"resultados: {len(resultados)}")

    for res in resultados[:3]:
        print(f"  - {res.get('title')} | label={res.get('label')} | catno={res.get('catno')} | year={res.get('year')} | genre={res.get('genre')} | style={res.get('style')}")

    print()
    time.sleep(1.1)  # respetar el rate limit


# Caso 1: Snake Totem, buscando por catalogo real (GOSU12001)
buscar({"catno": "GOSU12001", "type": "release"}, "Snake Totem por catno GOSU12001")

# Caso 2: Orchestron, con parametros estructurados en vez de texto libre
buscar({"artist": "Pau Soler Medina", "release_title": "Orchestron", "type": "release"}, "Orchestron - artist+release_title")
buscar({"release_title": "Orchestron", "type": "release"}, "Orchestron - solo release_title")
buscar({"q": "Sau Poler", "type": "artist"}, "Sau Poler - busqueda de artista")

# Caso 3: un artista mas conocido, para tener un punto de referencia de "caso favorable"
buscar({"artist": "Jon Hopkins", "release_title": "Singularity", "type": "release"}, "Jon Hopkins - Singularity")

# Caso 4: otro caso mas underground, para contraste
buscar({"artist": "Cyspe", "release_title": "Nexus", "type": "release"}, "Cyspe - Nexus")