from database.repository import TrackRepository
from models.track import Track


repo = TrackRepository()

track = Track(
    artist="",
    title="Singularity",
    version="Original Mix",
    source="test",
    youtube_url="https://test.local/singularity-original-mix"
)

print("Intentando guardar:")
print(f"Tema: {track.title}")
print(f"Versión: {track.version}")
print()

resultado = repo.save(track)

print(f"¿Guardado?: {resultado}")