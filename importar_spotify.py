from dotenv import load_dotenv
from services.spotify import SpotifyService
from services.youtube import YouTubeService
from database.repository import TrackRepository

load_dotenv()


def importar_playlist_spotify(url_o_id, refresh_token=None):
    spotify = SpotifyService(refresh_token=refresh_token)
    youtube = YouTubeService()
    repo = TrackRepository()
    repo.initialize()

    print("Leyendo playlist de Spotify...")
    tracks_spotify = spotify.get_playlist_tracks(url_o_id)
    print(f"{len(tracks_spotify)} tracks en la playlist de Spotify")
    print()

    nuevos = 0
    sin_match = []

    for t in tracks_spotify:
        consulta = f"{t['artist']} {t['title']}"
        print(f"Buscando en YouTube: {consulta} ...", end=" ", flush=True)

        candidatos = youtube.buscar_track(consulta, num_resultados=1)

        if not candidatos:
            print("SIN RESULTADOS")
            sin_match.append(t)
            continue

        track = candidatos[0]

        if t["artist"]:
            track.artist = t["artist"]
        if t["album"] and not track.album:
            track.album = t["album"]

        if repo.save(track):
            nuevos += 1
            print(f"OK (nuevo) -> {track.youtube_url}")
        else:
            print(f"OK (ya existia / enriquecido) -> {track.youtube_url}")

    print()
    print("=" * 60)
    print(f"Tracks de Spotify: {len(tracks_spotify)}")
    print(f"Nuevos en la BD: {nuevos}")
    print(f"Sin resultado en YouTube: {len(sin_match)}")
    for t in sin_match:
        print(f"  - {t['artist']} - {t['title']}")


if __name__ == "__main__":
    url = input("Pega la URL o ID de la playlist de Spotify:\n")
    importar_playlist_spotify(url)
