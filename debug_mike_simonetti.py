import os
from dotenv import load_dotenv
import requests

load_dotenv()

token = os.getenv("DISCOGS_TOKEN")
headers = {
    "Authorization": f"Discogs token={token}",
    "User-Agent": "TrackCollectorApp/0.1",
}

r = requests.get(
    "https://api.discogs.com/database/search",
    params={"q": "Mike Simonetti No Gods No Masters", "type": "release", "per_page": 10},
    headers=headers,
)
resultados = r.json().get("results", [])

for res in resultados[:3]:
    release_id = res.get("id")
    print(f"Release: {res.get('title')} (id={release_id})")
    detalle = requests.get(f"https://api.discogs.com/releases/{release_id}", headers=headers).json()
    print("Tracklist:")
    for pista in detalle.get("tracklist", []):
        print(f"    {pista.get('position', ''):6} {pista.get('title')!r}")
    print()