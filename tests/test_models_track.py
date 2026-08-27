from models.track import Track


# --- display_name() ---------------------------------------------------

def test_display_name_solo_titulo():
    track = Track(title="Tema Uno")
    assert track.display_name() == "Tema Uno"


def test_display_name_artista_y_titulo():
    track = Track(artist="Artista Uno", title="Tema Uno")
    assert track.display_name() == "Artista Uno - Tema Uno"


def test_display_name_incluye_version_entre_parentesis():
    track = Track(artist="Artista Uno", title="Tema Uno", version="Radio Edit")
    assert track.display_name() == "Artista Uno - Tema Uno (Radio Edit)"


def test_display_name_sin_artista_ni_titulo():
    track = Track()
    assert track.display_name() == ""


def test_display_name_solo_version_sin_artista_ni_titulo():
    track = Track(version="Extended Mix")
    assert track.display_name() == " (Extended Mix)"


# --- add_tag / remove_tag / has_tag ------------------------------------

def test_add_tag_agrega_nueva_etiqueta():
    track = Track()
    track.add_tag("dark")
    assert track.tags == ["dark"]


def test_add_tag_no_duplica_si_ya_existe():
    track = Track()
    track.add_tag("dark")
    track.add_tag("dark")
    assert track.tags == ["dark"]


def test_remove_tag_elimina_etiqueta_existente():
    track = Track()
    track.add_tag("dark")
    track.remove_tag("dark")
    assert track.tags == []


def test_remove_tag_que_no_existe_no_falla():
    track = Track()
    track.remove_tag("no-existe")
    assert track.tags == []


def test_has_tag_true_para_etiqueta_presente():
    track = Track()
    track.add_tag("dark")
    assert track.has_tag("dark") is True


def test_has_tag_false_para_etiqueta_ausente():
    track = Track()
    assert track.has_tag("dark") is False


# --- has_audio() --------------------------------------------------------

def test_has_audio_false_con_file_path_vacio():
    track = Track(file_path="")
    assert track.has_audio() is False


def test_has_audio_false_con_archivo_inexistente(tmp_path):
    ruta = tmp_path / "no_existe.mp3"
    track = Track(file_path=str(ruta))
    assert track.has_audio() is False


def test_has_audio_true_con_archivo_real(tmp_path):
    ruta = tmp_path / "existe.mp3"
    ruta.write_bytes(b"contenido de prueba")
    track = Track(file_path=str(ruta))
    assert track.has_audio() is True


# --- valores por defecto -------------------------------------------------

def test_id_por_defecto_es_none():
    track = Track()
    assert track.id is None


def test_tags_por_defecto_es_lista_vacia():
    track = Track()
    assert track.tags == []


def test_tags_por_defecto_no_comparten_la_misma_lista():
    track1 = Track()
    track2 = Track()
    assert track1.tags is not track2.tags

    track1.add_tag("dark")
    assert track2.tags == []
