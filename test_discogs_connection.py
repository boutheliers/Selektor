import os
from dotenv import load_dotenv
import requests

load_dotenv()

token = os.getenv("DISCOGS_TOKEN")

if not token:
    raise Exception("No se encontro DISCOGS_TOKEN. Revisa el archivo .env")

headers = {
    "Authorization": f"Discogs token={token}",
    "User-Agent": "TrackCollectorApp/0.1",
}

respuesta = requests.get(
    "https://api.discogs.com/database/search",
    params={"q": "Pau Soler Medina Orchestron", "type": "release"},
    headers=headers,
)

print("Status:", respuesta.status_code)
print("Rate limit restante:", respuesta.headers.get("X-Discogs-Ratelimit-Remaining"))
print()

if respuesta.status_code != 200:
    print("ERROR:", respuesta.text)
else:
    data = respuesta.json()
    print(f"Resultados encontrados: {len(data.get('results', []))}")
    print()
    for r in data.get("results", [])[:5]:
        print(f"- {r.get('title')}")
        print(f"    label: {r.get('label')}")
        print(f"    catno: {r.get('catno')}")
        print(f"    year:  {r.get('year')}")
        print(f"    genre: {r.get('genre')}")
        print(f"    style: {r.get('style')}")
        print()