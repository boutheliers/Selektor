"""
Tests exhaustivos para database.repository.TrackRepository.

Usa los fixtures compartidos definidos en conftest.py: `repo` (ya
inicializado sobre una BD temporal vacía), `tmp_data_dir` y
`make_track` (fábrica de Track únicos por llamada).
"""

import pytest

from models.tag import Tag


# ---------------------------------------------------------------------
# save() / identidad / duplicados
# ---------------------------------------------------------------------

def test_guardar_track_nuevo_devuelve_true_y_queda_persistido(repo, make_track):
    track = make_track()

    assert repo.save(track) is True

    todos = repo.get_all()
    assert len(todos) == 1
    assert todos[0].id is not None
    assert todos[0].artist == track.artist
    assert todos[0].title == track.title


def test_guardar_mismo_track_por_artist_title_version_devuelve_false_y_no_duplica(repo, make_track):
    original = make_track(artist="DOM", title="Snake Totem", youtube_url="https://youtube.com/watch?v=orig")
    assert repo.save(original) is True

    # Misma identidad (artist+title+version) pero url distinta (vacía,
    # para no disparar el camino de coincidencia por url).
    duplicado = make_track(artist="DOM", title="Snake Totem", youtube_url="")
    assert repo.save(duplicado) is False

    todos = repo.get_all()
    assert len(todos) == 1


def test_guardar_mismo_track_con_espacios_y_mayusculas_distintas_se_detecta_como_duplicado(repo, make_track):
    original = make_track(artist="Dom", title="Snake Totem", youtube_url="https://youtube.com/watch?v=orig2")
    assert repo.save(original) is True

    duplicado = make_track(artist="  dom  ", title="  SNAKE TOTEM  ", youtube_url="")
    assert repo.save(duplicado) is False

    assert len(repo.get_all()) == 1


def test_guardar_track_con_misma_url_pero_distinto_artist_title_se_detecta_por_url(repo, make_track):
    original = make_track(youtube_url="https://youtube.com/watch?v=xyz")
    assert repo.save(original) is True

    duplicado = make_track(
        artist="Artista Completamente Distinto",
        title="Titulo Completamente Distinto",
        youtube_url="https://youtube.com/watch?v=xyz",
    )
    assert repo.save(duplicado) is False

    todos = repo.get_all()
    assert len(todos) == 1
    # La fila conserva los datos originales, no los del "duplicado".
    assert todos[0].artist == original.artist


def test_guardar_dos_tracks_distintos_con_url_vacia_no_colisionan(repo, make_track):
    t1 = make_track(artist="Uno", title="Cancion Uno", youtube_url="")
    t2 = make_track(artist="Dos", title="Cancion Dos", youtube_url="")

    assert repo.save(t1) is True
    assert repo.save(t2) is True
    assert len(repo.get_all()) == 2


def test_guardar_duplicado_rellena_campo_vacio_pero_no_sobreescribe_campo_relleno(repo, make_track):
    original = make_track(artist="DOM", title="Snake Totem", label="", youtube_url="https://youtube.com/watch?v=lab1")
    assert repo.save(original) is True

    # El duplicado trae un label que en la fila existente esta vacio -> se rellena.
    dup_rellena = make_track(artist="DOM", title="Snake Totem", label="Gosu", youtube_url="")
    assert repo.save(dup_rellena) is False

    fila = repo.find_existing("DOM", "Snake Totem")
    assert fila.label == "Gosu"

    # Otro duplicado trae un label distinto, pero la fila ya no esta vacia -> no se sobreescribe.
    dup_no_sobreescribe = make_track(artist="DOM", title="Snake Totem", label="OtroLabel", youtube_url="")
    assert repo.save(dup_no_sobreescribe) is False

    fila = repo.find_existing("DOM", "Snake Totem")
    assert fila.label == "Gosu"


def test_find_existing_por_artist_title_version_normalizado(repo, make_track):
    track = make_track(artist="Aphex Twin", title="Windowlicker", version="Remix")
    repo.save(track)

    encontrado = repo.find_existing("  APHEX TWIN ", " windowlicker ", " remix ")
    assert encontrado is not None
    assert encontrado.artist == "Aphex Twin"


def test_find_existing_por_url(repo, make_track):
    track = make_track(youtube_url="https://youtube.com/watch?v=find_by_url")
    repo.save(track)

    encontrado = repo.find_existing("cualquier cosa", "cualquier titulo", url="https://youtube.com/watch?v=find_by_url")
    assert encontrado is not None
    assert encontrado.youtube_url == "https://youtube.com/watch?v=find_by_url"


def test_find_existing_devuelve_none_si_no_hay_coincidencia(repo, make_track):
    track = make_track()
    repo.save(track)

    assert repo.find_existing("No Existe", "Tampoco Existe") is None


def test_save_many_cuenta_solo_los_realmente_nuevos(repo, make_track):
    t1 = make_track(artist="A", title="Uno")
    t2 = make_track(artist="B", title="Dos")
    dup_de_t1 = make_track(artist="A", title="Uno", youtube_url="")
    t3 = make_track(artist="C", title="Tres")

    nuevos = repo.save_many([t1, t2, dup_de_t1, t3])

    assert nuevos == 3
    assert len(repo.get_all()) == 3


# ---------------------------------------------------------------------
# get_all_with_tags
# ---------------------------------------------------------------------

def test_get_all_with_tags_track_sin_tags_trae_lista_vacia(repo, make_track):
    repo.save(make_track())

    tracks = repo.get_all_with_tags()

    assert len(tracks) == 1
    assert tracks[0].tags == []


def test_get_all_with_tags_track_con_tags_los_trae_ordenados_por_category_name(repo, make_track):
    track = make_track()
    repo.save(track)
    track_id = repo.get_all()[0].id

    repo.save_tag(Tag(name="Peak", category="energy"))
    repo.save_tag(Tag(name="Chill", category="mood"))
    repo.add_tag_to_track(track_id, "Peak")
    repo.add_tag_to_track(track_id, "Chill")

    tracks = repo.get_all_with_tags()

    assert len(tracks) == 1
    # "energy" < "mood" alfabeticamente -> Peak antes que Chill.
    assert tracks[0].tags == ["Peak", "Chill"]


# ---------------------------------------------------------------------
# enriquecer_campos
# ---------------------------------------------------------------------

def test_enriquecer_campos_solo_rellena_huecos(repo, make_track):
    track = make_track(label="", genre="Techno")
    repo.save(track)
    track_id = repo.get_all()[0].id

    cambiados = repo.enriquecer_campos(track_id, {"label": "NuevoLabel", "genre": "House"})

    assert cambiados == ["label"]

    actualizado = repo.get_all()[0]
    assert actualizado.label == "NuevoLabel"
    # genre ya tenia valor -> no se sobreescribe.
    assert actualizado.genre == "Techno"


def test_enriquecer_campos_booleano_downloaded_pasa_de_0_a_1(repo, make_track):
    track = make_track()
    repo.save(track)
    track_id = repo.get_all()[0].id

    assert repo.get_all()[0].downloaded is False

    cambiados = repo.enriquecer_campos(track_id, {"downloaded": 1})

    assert cambiados == ["downloaded"]
    assert repo.get_all()[0].downloaded is True


def test_enriquecer_campos_booleano_ya_en_1_no_se_sobreescribe_con_0(repo, make_track):
    track = make_track()
    repo.save(track)
    track_id = repo.get_all()[0].id

    repo.enriquecer_campos(track_id, {"downloaded": 1})
    cambiados = repo.enriquecer_campos(track_id, {"downloaded": 0})

    # 0 no es "vacio" que se pueda seguir rellenando (el vacio es 0, el
    # valor ya presente es 1) asi que no debe cambiar nada... pero ojo:
    # 0 SI se considera valor "no vacio" a insertar segun el filtro de
    # entrada (0 not in (None, "")), lo relevante es si el actual (1)
    # se considera vacio: no lo es, asi que no se actualiza.
    assert cambiados == []
    assert repo.get_all()[0].downloaded is True


def test_enriquecer_campos_ignora_clave_que_no_es_columna_valida(repo, make_track):
    track = make_track(label="")
    repo.save(track)
    track_id = repo.get_all()[0].id

    cambiados = repo.enriquecer_campos(track_id, {"columna_inexistente": "valor", "label": "Si Valido"})

    assert cambiados == ["label"]
    assert repo.get_all()[0].label == "Si Valido"


def test_enriquecer_campos_devuelve_lista_vacia_si_no_hay_cambios(repo, make_track):
    track = make_track(label="YaTieneValor")
    repo.save(track)
    track_id = repo.get_all()[0].id

    cambiados = repo.enriquecer_campos(track_id, {"label": "OtroValor"})

    assert cambiados == []
    assert repo.get_all()[0].label == "YaTieneValor"


def test_enriquecer_campos_con_track_id_inexistente_devuelve_lista_vacia(repo):
    cambiados = repo.enriquecer_campos(999999, {"label": "Lo Que Sea"})
    assert cambiados == []


def test_enriquecer_campos_ignora_valores_none_o_cadena_vacia_en_entrada(repo, make_track):
    track = make_track(label="")
    repo.save(track)
    track_id = repo.get_all()[0].id

    cambiados = repo.enriquecer_campos(track_id, {"label": "", "genre": None})

    assert cambiados == []


# ---------------------------------------------------------------------
# Tags: get_tags_for_track / add_tag_to_track / remove_tag_from_track /
# get_or_create_tag
# ---------------------------------------------------------------------

def test_get_tags_for_track_vacio_por_defecto(repo, make_track):
    repo.save(make_track())
    track_id = repo.get_all()[0].id

    assert repo.get_tags_for_track(track_id) == []


def test_add_tag_to_track_con_tag_inexistente_en_catalogo_devuelve_false(repo, make_track):
    repo.save(make_track())
    track_id = repo.get_all()[0].id

    assert repo.add_tag_to_track(track_id, "NoExisteEnCatalogo") is False
    assert repo.get_tags_for_track(track_id) == []


def test_add_tag_to_track_con_tag_existente_devuelve_true_y_asocia(repo, make_track):
    repo.save(make_track())
    track_id = repo.get_all()[0].id
    repo.save_tag(Tag(name="Vinyl Only"))

    assert repo.add_tag_to_track(track_id, "Vinyl Only") is True
    assert repo.get_tags_for_track(track_id) == ["Vinyl Only"]


def test_add_tag_to_track_dos_veces_no_falla_ni_duplica(repo, make_track):
    repo.save(make_track())
    track_id = repo.get_all()[0].id
    repo.save_tag(Tag(name="Favorito"))

    assert repo.add_tag_to_track(track_id, "Favorito") is True
    assert repo.add_tag_to_track(track_id, "Favorito") is True
    assert repo.get_tags_for_track(track_id) == ["Favorito"]


def test_remove_tag_from_track_no_asociado_no_falla_y_devuelve_true(repo, make_track):
    repo.save(make_track())
    track_id = repo.get_all()[0].id
    repo.save_tag(Tag(name="NuncaAsociado"))

    assert repo.remove_tag_from_track(track_id, "NuncaAsociado") is True
    assert repo.get_tags_for_track(track_id) == []


def test_remove_tag_from_track_quita_la_asociacion(repo, make_track):
    repo.save(make_track())
    track_id = repo.get_all()[0].id
    repo.save_tag(Tag(name="Quitame"))
    repo.add_tag_to_track(track_id, "Quitame")

    assert repo.remove_tag_from_track(track_id, "Quitame") is True
    assert repo.get_tags_for_track(track_id) == []


def test_get_or_create_tag_crea_si_no_existe(repo):
    tag_id = repo.get_or_create_tag("NuevoTag")

    assert tag_id is not None
    nombres = [t.name for t in repo.get_all_tags()]
    assert "NuevoTag" in nombres


def test_get_or_create_tag_reutiliza_id_si_ya_existe(repo):
    id1 = repo.get_or_create_tag("Repetido")
    id2 = repo.get_or_create_tag("Repetido")

    assert id1 == id2
    assert len([t for t in repo.get_all_tags() if t.name == "Repetido"]) == 1


def test_get_or_create_tag_usa_categoria_indicada(repo):
    repo.get_or_create_tag("ConCategoria", category="mood")

    tag = next(t for t in repo.get_all_tags() if t.name == "ConCategoria")
    assert tag.category == "mood"


def test_get_or_create_tag_categoria_por_defecto_es_custom(repo):
    repo.get_or_create_tag("SinCategoriaExplicita")

    tag = next(t for t in repo.get_all_tags() if t.name == "SinCategoriaExplicita")
    assert tag.category == "custom"


# ---------------------------------------------------------------------
# set_tags_for_track
# ---------------------------------------------------------------------

def test_set_tags_for_track_deja_exactamente_los_tags_pedidos(repo, make_track):
    repo.save(make_track())
    track_id = repo.get_all()[0].id

    repo.set_tags_for_track(track_id, ["a", "b"])
    assert set(repo.get_tags_for_track(track_id)) == {"a", "b"}

    repo.set_tags_for_track(track_id, ["b", "c"])
    assert set(repo.get_tags_for_track(track_id)) == {"b", "c"}


def test_set_tags_for_track_crea_tags_nuevos_en_el_catalogo(repo, make_track):
    repo.save(make_track())
    track_id = repo.get_all()[0].id

    repo.set_tags_for_track(track_id, ["tag-totalmente-nuevo"])

    nombres_catalogo = [t.name for t in repo.get_all_tags()]
    assert "tag-totalmente-nuevo" in nombres_catalogo


def test_set_tags_for_track_lista_vacia_quita_todos_los_tags(repo, make_track):
    repo.save(make_track())
    track_id = repo.get_all()[0].id
    repo.set_tags_for_track(track_id, ["x", "y"])

    repo.set_tags_for_track(track_id, [])

    assert repo.get_tags_for_track(track_id) == []


def test_set_tags_for_track_es_idempotente(repo, make_track):
    repo.save(make_track())
    track_id = repo.get_all()[0].id

    repo.set_tags_for_track(track_id, ["idem1", "idem2"])
    repo.set_tags_for_track(track_id, ["idem1", "idem2"])

    assert set(repo.get_tags_for_track(track_id)) == {"idem1", "idem2"}


# ---------------------------------------------------------------------
# guardar_ficha
# ---------------------------------------------------------------------

def test_guardar_ficha_sobreescribe_siempre_aunque_ya_hubiera_valor(repo, make_track):
    track = make_track()
    repo.save(track)
    track_id = repo.get_all()[0].id

    repo.guardar_ficha(track_id, rating=3, favorite=True, notes="Primera nota")
    repo.guardar_ficha(track_id, rating=5, favorite=False, notes="Nota final")

    actualizado = repo.get_all()[0]
    assert actualizado.rating == 5
    assert actualizado.favorite is False
    assert actualizado.notes == "Nota final"


def test_guardar_ficha_acepta_rating_none(repo, make_track):
    track = make_track()
    repo.save(track)
    track_id = repo.get_all()[0].id

    repo.guardar_ficha(track_id, rating=4, favorite=True, notes="algo")
    repo.guardar_ficha(track_id, rating=None, favorite=True, notes="algo")

    assert repo.get_all()[0].rating is None


# ---------------------------------------------------------------------
# save_tag / save_tags / get_all_tags
# ---------------------------------------------------------------------

def test_save_tag_nuevo_devuelve_true(repo):
    assert repo.save_tag(Tag(name="TagNuevo")) is True
    assert "TagNuevo" in [t.name for t in repo.get_all_tags()]


def test_save_tag_duplicado_devuelve_false(repo):
    repo.save_tag(Tag(name="Duplicado"))
    assert repo.save_tag(Tag(name="Duplicado")) is False


def test_save_tags_devuelve_cuantos_se_anadieron(repo):
    nuevos = repo.save_tags([Tag(name="T1"), Tag(name="T2"), Tag(name="T1")])
    assert nuevos == 2


def test_get_all_tags_excluye_los_inactivos(repo):
    repo.save_tag(Tag(name="Activo", active=True))
    repo.save_tag(Tag(name="Inactivo", active=False))

    nombres = [t.name for t in repo.get_all_tags()]

    assert "Activo" in nombres
    assert "Inactivo" not in nombres


# ---------------------------------------------------------------------
# Wishlist
# ---------------------------------------------------------------------

def test_anadir_a_wishlist_formato_invalido_lanza_valueerror(repo):
    with pytest.raises(ValueError):
        repo.anadir_a_wishlist("Artista", "Titulo", "cassette")


@pytest.mark.parametrize("formato", ["vinyl", "cd", "digital"])
def test_anadir_a_wishlist_formato_valido_devuelve_id(repo, formato):
    wishlist_id = repo.anadir_a_wishlist("Artista", "Titulo", formato)
    assert wishlist_id is not None

    items = repo.get_wishlist()
    assert any(i["id"] == wishlist_id and i["format"] == formato for i in items)


def test_get_wishlist_solo_pendientes_excluye_adquiridos(repo):
    id1 = repo.anadir_a_wishlist("A", "Uno", "vinyl")
    id2 = repo.anadir_a_wishlist("B", "Dos", "cd")

    repo.marcar_adquirido(id1, True)

    pendientes = repo.get_wishlist(solo_pendientes=True)
    ids_pendientes = [i["id"] for i in pendientes]

    assert id1 not in ids_pendientes
    assert id2 in ids_pendientes

    completa = repo.get_wishlist(solo_pendientes=False)
    assert len(completa) == 2


def test_marcar_adquirido_id_inexistente_devuelve_false(repo):
    assert repo.marcar_adquirido(999999) is False


def test_marcar_adquirido_id_existente_devuelve_true(repo):
    wishlist_id = repo.anadir_a_wishlist("A", "Uno", "vinyl")
    assert repo.marcar_adquirido(wishlist_id) is True


def test_marcar_adquirido_permite_desmarcar(repo):
    wishlist_id = repo.anadir_a_wishlist("A", "Uno", "vinyl")
    repo.marcar_adquirido(wishlist_id, True)
    repo.marcar_adquirido(wishlist_id, False)

    item = repo.get_wishlist()[0]
    assert item["acquired"] is False


def test_eliminar_de_wishlist_elimina_de_verdad(repo):
    wishlist_id = repo.anadir_a_wishlist("A", "Uno", "vinyl")

    assert repo.eliminar_de_wishlist(wishlist_id) is True
    assert repo.get_wishlist() == []


def test_eliminar_de_wishlist_id_inexistente_devuelve_false(repo):
    assert repo.eliminar_de_wishlist(999999) is False


# ---------------------------------------------------------------------
# initialize()
# ---------------------------------------------------------------------

def test_initialize_llamado_dos_veces_no_falla_ni_borra_datos(repo, make_track):
    repo.save(make_track())
    assert len(repo.get_all()) == 1

    # Segunda llamada a initialize sobre la misma BD (con datos ya
    # guardados en medio) no debe fallar ni perder los datos.
    repo.initialize()

    assert len(repo.get_all()) == 1
