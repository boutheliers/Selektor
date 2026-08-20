from database.repository import TrackRepository
from core.tag_catalog import get_all_tags


repo = TrackRepository()

print("Inicializando base de datos...")

repo.initialize()

print("Guardando catálogo de tags...")

tags = get_all_tags()

nuevos = repo.save_tags(tags)

print(f"Tags nuevos guardados: {nuevos}")

print("\nTags almacenados en SQLite:")

for tag in repo.get_all_tags():
    print(
        f" - {tag.name} "
        f"[{tag.category}]"
    )