import os
from dotenv import load_dotenv
import requests

load_dotenv()

token = os.getenv("DISCOGS_TOKEN")
headers = {
    "Authorization": f"Discogs token={token}",
    "User-Agent": "TrackCollectorApp/0.1",
}

ids = [128805, 9459153, 563676, 4711176, 13733270, 16212336]

for release_id in ids:
    r = requests.get(f"https://api.discogs.com/releases/{release_id}", headers=headers).json()
    print(f"id={release_id:9} year={r.get('year')!r:6} title={r.get('title')} | label={r.get('labels', [{}])[0].get('name') if r.get('labels') else None} | catno={r.get('labels', [{}])[0].get('catno') if r.get('labels') else None}")