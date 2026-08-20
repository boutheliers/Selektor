from services.youtube import YouTubeService


url = input("Pega la URL de la playlist:\n")

youtube = YouTubeService()

tracks = youtube.get_playlist(url)

print()
print("=" * 70)
print(f"TRACKS ENCONTRADOS: {len(tracks)}")
print("=" * 70)

for i, track in enumerate(tracks[:10], start=1):

    print()
    print(f"{i}.")
    print(f"Artista: {track.artist}")
    print(f"Tema: {track.title}")
    print(f"Versión: {track.version}")
    print(f"Álbum: {track.album}")
    print(f"Año: {track.year}")
    print(f"Fecha: {track.release_date}")
    print(f"Canal: {track.channel}")