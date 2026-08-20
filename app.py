from services.youtube import YouTubeService
from export.excel import save_playlist, save_library
from database.repository import TrackRepository
from core.tag_catalog import get_all_tags
from core.utils import header

header()

repository = TrackRepository()
repository.initialize()
repository.save_tags(get_all_tags())

url = input("Pega la URL de la playlist:\n")

print("\nLeyendo playlist...\n")

youtube = YouTubeService()

tracks = youtube.get_playlist(url)

nuevos = repository.save_many(tracks)

print(f"\n{nuevos} canciones nuevas guardadas en la base de datos.\n")

print(f"Se han encontrado {len(tracks)} tracks.\n")

for i, track in enumerate(tracks[:10], start=1):
    print(
        f"{i}. "
        f"Artista: {track.artist} | "
        f"Tema: {track.title} | "
        f"Versión: {track.version}"
    )

biblioteca = repository.get_all_with_tags()

urls_de_esta_playlist = {t.youtube_url for t in tracks if t.youtube_url}
tracks_de_esta_playlist = [
    t for t in biblioteca if t.youtube_url in urls_de_esta_playlist
]

archivo_playlist = save_playlist(tracks_de_esta_playlist)
archivo_biblioteca = save_library(biblioteca)

print()
print(f"Excel de esta playlist: {archivo_playlist}")
print(f"Excel de la biblioteca completa: {archivo_biblioteca}")