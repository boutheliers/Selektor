from models.tag import Tag


def test_valores_por_defecto():
    tag = Tag(name="dark")
    assert tag.category == ""
    assert tag.description == ""
    assert tag.active is True


def test_str_devuelve_el_nombre():
    tag = Tag(name="dark", category="mood")
    assert str(tag) == "dark"
