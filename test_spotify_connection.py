from dotenv import load_dotenv
from services.spotify import SpotifyService

load_dotenv()

# Playlist publica de ejemplo (Spotify: "Today's Top Hits"). Puedes
# cambiarla por cualquier URL de playlist publica tuya.
URL = "https://open.spotify.com/playlist/4z8XOQ2ypILNksH0GEkevl"

servicio = SpotifyService()
tracks = servicio.get_playlist_tracks(URL)

print(f"Tracks encontrados: {len(tracks)}")
print()
for t in tracks[:10]:
    print(f"  {t['artist']} - {t['title']} ({t['album']})")