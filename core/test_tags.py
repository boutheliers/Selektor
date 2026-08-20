from core.tag_catalog import (
    get_all_tags,
    get_tags_by_category,
    get_tag
)


print("TOTAL DE TAGS:", len(get_all_tags()))

print("\nTAGS DE MOOD:")

for tag in get_tags_by_category("mood"):
    print(f" - {tag.name}: {tag.description}")


print("\nBUSCANDO 'hypnotic':")

tag = get_tag("hypnotic")

if tag:
    print(tag)
    print("Categoría:", tag.category)
    print("Descripción:", tag.description)
else:
    print("Tag no encontrado")