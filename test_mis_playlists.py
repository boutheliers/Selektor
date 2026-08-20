from dotenv import load_dotenv
from services.spotify import SpotifyService

load_dotenv()

servicio = SpotifyService()

print("Tus playlists:")
for p in servicio.get_my_playlists():
    print(f"  {p['id']} | {p['name']} ({p['total']} tracks) | dueño: {p['owner']}")