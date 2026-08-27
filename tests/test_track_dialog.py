"""
Tests para gui.track_dialog: _SelectorEstrellas y TrackDetailDialog.

Usa los fixtures compartidos `repo`, `make_track` y `qapp`.
"""

from gui.track_dialog import _SelectorEstrellas, TrackDetailDialog


# ---------------------------------------------------------------------
# _SelectorEstrellas
# ---------------------------------------------------------------------

def test_selector_estrellas_sin_valor_inicial_todas_vacias(qapp):
    selector = _SelectorEstrellas(valor_inicial=None)

    assert selector.valor_actual() is None
    assert all(boton.text() == "☆" for boton in selector.botones)


def test_selector_estrellas_con_valor_inicial_muestra_llenas_y_vacias(qapp):
    selector = _SelectorEstrellas(valor_inicial=3)

    assert selector.valor_actual() == 3
    textos = [boton.text() for boton in selector.botones]
    assert textos == ["★", "★", "★", "☆", "☆"]


def test_click_en_boton_de_estrella_actualiza_valor_y_repinta(qapp):
    selector = _SelectorEstrellas(valor_inicial=None)

    selector.botones[3].click()  # estrella numero 4

    assert selector.valor_actual() == 4
    textos = [boton.text() for boton in selector.botones]
    assert textos == ["★", "★", "★", "★", "☆"]


def test_quitar_valoracion_deja_valor_en_none_y_todas_vacias(qapp):
    selector = _SelectorEstrellas(valor_inicial=5)

    selector.boton_quitar.click()

    assert selector.valor_actual() is None
    assert all(boton.text() == "☆" for boton in selector.botones)


# ---------------------------------------------------------------------
# TrackDetailDialog -- construccion con datos existentes
# ---------------------------------------------------------------------

def _crear_track_con_ficha(repo, make_track, tags=None, rating=3, favorite=True, notes="hola"):
    track = make_track()
    repo.save(track)
    guardado = repo.find_existing(
        artist=track.artist, title=track.title,
        version=track.version, url=track.youtube_url,
    )
    repo.guardar_ficha(guardado.id, rating=rating, favorite=favorite, notes=notes)
    if tags is not None:
        repo.set_tags_for_track(guardado.id, tags)
    return repo.get_track_with_tags(guardado.id)


def test_dialogo_carga_valores_existentes_del_track(qapp, repo, make_track):
    track = _crear_track_con_ficha(
        repo, make_track, tags=["dark", "peak-time"], rating=3, favorite=True, notes="hola",
    )

    dialogo = TrackDetailDialog(track, repo)

    assert dialogo.selector_estrellas.valor_actual() == 3
    assert dialogo.check_favorito.isChecked() is True
    assert dialogo.campo_notas.toPlainText() == "hola"
    assert dialogo.checks_tags["dark"].isChecked() is True
    assert dialogo.checks_tags["peak-time"].isChecked() is True


def test_dialogo_no_marca_tags_que_el_track_no_tiene(qapp, repo, make_track):
    track = _crear_track_con_ficha(
        repo, make_track, tags=["dark"], rating=None, favorite=False, notes="",
    )

    dialogo = TrackDetailDialog(track, repo)

    assert dialogo.checks_tags["dark"].isChecked() is True
    assert dialogo.checks_tags["peak-time"].isChecked() is False


# ---------------------------------------------------------------------
# Anadir tag personalizado
# ---------------------------------------------------------------------

def test_anadir_tag_personalizado_nuevo_crea_checkbox_marcado_y_limpia_campo(qapp, repo, make_track):
    track = _crear_track_con_ficha(repo, make_track, tags=[])
    dialogo = TrackDetailDialog(track, repo)

    dialogo.campo_tag_nuevo.setText("mi-tag-random")
    dialogo._anadir_tag_personalizado()

    assert "mi-tag-random" in dialogo.checks_tags
    assert dialogo.checks_tags["mi-tag-random"].isChecked() is True
    assert dialogo.campo_tag_nuevo.text() == ""


def test_anadir_tag_personalizado_ya_existente_no_duplica_checkbox(qapp, repo, make_track):
    track = _crear_track_con_ficha(repo, make_track, tags=["dark"])
    dialogo = TrackDetailDialog(track, repo)

    # "dark" ya existe (viene del catalogo) y esta desmarcado si no
    # estuviera en tags; aqui esta marcado. Desmarcarlo primero para
    # comprobar que anadirlo de nuevo simplemente lo vuelve a marcar.
    dialogo.checks_tags["dark"].setChecked(False)

    dialogo.campo_tag_nuevo.setText("dark")
    dialogo._anadir_tag_personalizado()

    assert dialogo.checks_tags["dark"].isChecked() is True
    # Sigue habiendo una unica entrada en el diccionario para "dark".
    assert list(dialogo.checks_tags.keys()).count("dark") == 1


# ---------------------------------------------------------------------
# _guardar() persiste todo en el repo
# ---------------------------------------------------------------------

def test_guardar_persiste_rating_favorito_notas_y_tags(qapp, repo, make_track):
    track = _crear_track_con_ficha(
        repo, make_track, tags=["dark"], rating=1, favorite=False, notes="nota vieja",
    )

    dialogo = TrackDetailDialog(track, repo)

    dialogo.selector_estrellas.botones[4].click()  # 5 estrellas
    dialogo.check_favorito.setChecked(True)
    dialogo.campo_notas.setPlainText("nota nueva")
    dialogo.checks_tags["dark"].setChecked(False)
    dialogo.checks_tags["peak-time"].setChecked(True)

    dialogo._guardar()

    releido = repo.get_track_with_tags(track.id)

    assert releido.rating == 5
    assert releido.favorite is True
    assert releido.notes == "nota nueva"
    assert set(releido.tags) == {"peak-time"}


def test_guardar_con_quitar_valoracion_persiste_rating_none(qapp, repo, make_track):
    track = _crear_track_con_ficha(repo, make_track, tags=[], rating=3)
    dialogo = TrackDetailDialog(track, repo)

    dialogo.selector_estrellas.boton_quitar.click()
    dialogo._guardar()

    releido = repo.get_track_with_tags(track.id)
    assert releido.rating is None
