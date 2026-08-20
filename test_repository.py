from database.repository import TrackRepository


repository = TrackRepository()

tracks = repository.get_all()

print(f"Tracks encontrados: {len(tracks)}")

for track in tracks[:5]:

    print(
        f"{track.artist} - "
        f"{track.title} "
        f"({track.version})"
    )