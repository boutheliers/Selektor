from models.tag import Tag
from core.tag_catalog import get_all_tags, get_tags_by_category, get_tag


def test_get_all_tags_devuelve_lista_no_vacia_de_tags():
    tags = get_all_tags()
    assert len(tags) > 0
    assert all(isinstance(tag, Tag) for tag in tags)


def test_get_tags_by_category_mood_devuelve_solo_esa_categoria():
    tags = get_tags_by_category("mood")
    assert len(tags) > 0
    assert all(tag.category == "mood" for tag in tags)


def test_get_tags_by_category_inexistente_devuelve_lista_vacia():
    assert get_tags_by_category("no-existe-esta-categoria") == []


def test_get_tag_encuentra_el_tag_correcto():
    tag = get_tag("dark")
    assert tag is not None
    assert tag.name == "dark"
    assert tag.category == "mood"


def test_get_tag_inexistente_devuelve_none():
    assert get_tag("no-existe-esto") is None
