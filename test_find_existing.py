from database.repository import TrackRepository


repo = TrackRepository()


print("BUSCANDO SINGULARITY - ANNA REMIX")
print("=" * 50)

track = repo.find_existing(
    artist="",
    title="Singularity",
    version="ANNA Remix"
)

if track:
    print("Encontrado:")
    print(f"Artista: {track.artist}")
    print(f"Tema: {track.title}")
    print(f"Versión: {track.version}")
    print(f"Fuente: {track.source}")
else:
    print("No encontrado")


print()
print("BUSCANDO SINGULARITY SIN VERSIÓN")
print("=" * 50)

track = repo.find_existing(
    artist="",
    title="Singularity",
    version=""
)

if track:
    print("Encontrado:")
    print(f"Artista: {track.artist}")
    print(f"Tema: {track.title}")
    print(f"Versión: {track.version}")
    print(f"Fuente: {track.source}")
else:
    print("No encontrado")