from database.repository import TrackRepository


repo = TrackRepository()

track_id = 50

track = repo.get_track_with_tags(track_id)


if track is None:

    print("Track no encontrado.")

else:

    print("TRACK")
    print("=" * 40)

    print(f"Artista: {track.artist}")
    print(f"Tema: {track.title}")
    print(f"Versión: {track.version}")

    print("\nTAGS")

    for tag in track.tags:
        print(f" - {tag}")