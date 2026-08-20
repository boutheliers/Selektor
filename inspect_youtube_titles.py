from services.youtube import YouTubeService


url = input("Pega la URL de la playlist:\n")

youtube = YouTubeService()

tracks = youtube.get_playlist(url)

print()
print("=" * 80)
print("TÍTULOS OBTENIDOS DE YOUTUBE")
print("=" * 80)

for i, track in enumerate(tracks, start=1):
    print(f"{i:02d}. {track.title}")
