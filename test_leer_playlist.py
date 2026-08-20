from dotenv import load_dotenv
from services.spotify import SpotifyService

load_dotenv()

servicio = SpotifyService()

# Cambia estos dos IDs por los que quieras probar (los tienes en la
# salida de test_mis_playlists.py)
ID_PROPIA = "4z8XOQ2ypILNksH0GEkevl"
ID_AJENA = "4i9oNCxV8s3890uZ4WQUvu"

print("=== Playlist propia ===")
try:
    tracks = servicio.get_playlist_tracks(ID_PROPIA)
    print(f"{len(tracks)} tracks encontrados")
    for t in tracks[:10]:
        print(f"  {t['artist']} - {t['title']} ({t['album']})")
except Exception as e:
    print(f"ERROR: {e}")

print()
print("=== Playlist ajena (esperamos el mensaje de 403 claro) ===")
try:
    tracks = servicio.get_playlist_tracks(ID_AJENA)
    print(f"{len(tracks)} tracks encontrados")
except Exception as e:
    print(f"ERROR (esperado): {e}")