"""
Tests para gui.main_window (MainWindow y la funcion suelta _estado_track).

Usa los fixtures compartidos `repo`, `make_track` y `qapp`. Los tracks
de prueba se guardan primero en `repo` (via save + set_tags_for_track)
y luego se construye la MainWindow para que los cargue de verdad desde
la base de datos temporal.
"""

from unittest.mock import Mock, patch

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox

from gui.main_window import MainWindow, _estado_track, _es_descargable


# ---------------------------------------------------------------------
# _estado_track() -- funcion de modulo suelta, facil de testear aislada
# ---------------------------------------------------------------------

def test_estado_track_descargado_tiene_prioridad(make_track):
    track = make_track(downloaded=True, label="Algun Label")
    assert _estado_track(track) == "Descargado"


def test_estado_track_enriquecido_si_tiene_label_pero_no_descargado(make_track):
    track = make_track(downloaded=False, label="Algun Label")
    assert _estado_track(track) == "Enriquecido"


def test_estado_track_pendiente_sin_label_ni_descarga(make_track):
    track = make_track(downloaded=False, label="")
    assert _estado_track(track) == "Pendiente"


# ---------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------

def _guardar(repo, track, tags=None):
    """
    Guarda un track en el repo y opcionalmente sus tags. repo.save()
    solo persiste los campos de identidad/metadatos (no rating,
    favorite ni downloaded), asi que aqui se completan aparte con
    guardar_ficha() (rating/favorite/notes) y enriquecer_campos()
    (downloaded, que no tiene un setter directo). Devuelve el id
    resultante.
    """
    repo.save(track)
    guardado = repo.find_existing(
        artist=track.artist, title=track.title,
        version=track.version, url=track.youtube_url,
    )
    repo.guardar_ficha(
        guardado.id, rating=track.rating, favorite=track.favorite,
        notes=track.notes or "",
    )
    if track.downloaded:
        repo.enriquecer_campos(guardado.id, {"downloaded": True})
    if tags:
        repo.set_tags_for_track(guardado.id, tags)
    return guardado.id


# ---------------------------------------------------------------------
# Carga inicial de la tabla
# ---------------------------------------------------------------------

def test_cargar_datos_rellena_la_tabla_con_el_numero_correcto_de_filas(qapp, repo, make_track):
    t1 = make_track(rating=4, favorite=True, downloaded=True)
    t2 = make_track(rating=None, favorite=False, downloaded=False, label="Un Label")
    t3 = make_track(rating=None, favorite=False, downloaded=False, label="")

    for t in (t1, t2, t3):
        _guardar(repo, t)

    ventana = MainWindow(repo)

    assert ventana.tabla.rowCount() == 3


def test_columnas_estrella_corazon_y_estado_se_muestran_correctamente(qapp, repo, make_track):
    t_top = make_track(rating=4, favorite=True, downloaded=True, label="Label X")
    t_enriquecido = make_track(rating=None, favorite=False, downloaded=False, label="Label Y")
    t_pendiente = make_track(rating=None, favorite=False, downloaded=False, label="")

    for t in (t_top, t_enriquecido, t_pendiente):
        _guardar(repo, t)

    ventana = MainWindow(repo)

    # COLUMNAS: 0 = "⬇"/_check, 1 = "★"/_rating, 2 = "❤"/_favorite,
    # 3 = "Artista", ..., 14 = "Estado"/_estado
    filas_por_artist = {}
    for fila in range(ventana.tabla.rowCount()):
        artist = ventana.tabla.item(fila, 3).text()
        filas_por_artist[artist] = fila

    fila_top = filas_por_artist[t_top.artist]
    assert ventana.tabla.item(fila_top, 1).text() == "★★★★"
    assert ventana.tabla.item(fila_top, 2).text() == "❤"
    assert ventana.tabla.item(fila_top, 14).text() == "Descargado"

    fila_enr = filas_por_artist[t_enriquecido.artist]
    assert ventana.tabla.item(fila_enr, 1).text() == ""
    assert ventana.tabla.item(fila_enr, 2).text() == ""
    assert ventana.tabla.item(fila_enr, 14).text() == "Enriquecido"

    fila_pend = filas_por_artist[t_pendiente.artist]
    assert ventana.tabla.item(fila_pend, 14).text() == "Pendiente"


# ---------------------------------------------------------------------
# Filtro de texto
# ---------------------------------------------------------------------

def test_filtro_texto_deja_solo_los_tracks_que_coinciden_case_insensitive(qapp, repo, make_track):
    t1 = make_track(artist="Boris Brejcha", title="Purple Noise")
    t2 = make_track(artist="Ann Clue", title="Perfect Symphony")
    t3 = make_track(artist="Marika Rossa", title="Purple Rain")

    for t in (t1, t2, t3):
        _guardar(repo, t)

    ventana = MainWindow(repo)

    ventana.campo_busqueda.setText("PURPLE")
    qapp.processEvents()

    artistas_mostrados = {t.artist for t in ventana.tracks_mostrados}
    assert artistas_mostrados == {t1.artist, t3.artist}
    assert ventana.tabla.rowCount() == 2


def test_filtro_texto_vacio_muestra_todos(qapp, repo, make_track):
    t1 = make_track()
    t2 = make_track()
    for t in (t1, t2):
        _guardar(repo, t)

    ventana = MainWindow(repo)
    ventana.campo_busqueda.setText("algo que no existe")
    qapp.processEvents()
    assert ventana.tabla.rowCount() == 0

    ventana.campo_busqueda.setText("")
    qapp.processEvents()
    assert ventana.tabla.rowCount() == 2


# ---------------------------------------------------------------------
# Filtro de genero
# ---------------------------------------------------------------------

def test_filtro_genero_deja_solo_los_del_genero_elegido(qapp, repo, make_track):
    t1 = make_track(genre="Techno")
    t2 = make_track(genre="House")
    t3 = make_track(genre="Techno")

    for t in (t1, t2, t3):
        _guardar(repo, t)

    ventana = MainWindow(repo)

    indice = ventana.filtro_genero.findText("Techno")
    assert indice >= 0
    ventana.filtro_genero.setCurrentIndex(indice)
    qapp.processEvents()

    assert ventana.tabla.rowCount() == 2
    generos_mostrados = {t.genre for t in ventana.tracks_mostrados}
    assert generos_mostrados == {"Techno"}


def test_filtro_todos_los_generos_no_filtra_nada(qapp, repo, make_track):
    t1 = make_track(genre="Techno")
    t2 = make_track(genre="House")
    for t in (t1, t2):
        _guardar(repo, t)

    ventana = MainWindow(repo)

    indice_todos = ventana.filtro_genero.findText("Todos los géneros")
    ventana.filtro_genero.setCurrentIndex(indice_todos)
    qapp.processEvents()

    assert ventana.tabla.rowCount() == 2


# ---------------------------------------------------------------------
# Chips de tags
# ---------------------------------------------------------------------

def test_chip_de_tag_unico_filtra_solo_los_tracks_con_ese_tag(qapp, repo, make_track):
    t1 = make_track()
    t2 = make_track()
    t3 = make_track()

    _guardar(repo, t1, tags=["dark"])
    _guardar(repo, t2, tags=[])
    _guardar(repo, t3, tags=["dark", "peak-time"])

    ventana = MainWindow(repo)

    ventana.chips_tags["dark"].setChecked(True)
    qapp.processEvents()

    artistas = {t.artist for t in ventana.tracks_mostrados}
    assert artistas == {t1.artist, t3.artist}


def test_dos_chips_marcados_exige_ambos_tags_logica_and(qapp, repo, make_track):
    ninguno = make_track()
    solo_dark = make_track()
    ambos = make_track()

    _guardar(repo, ninguno, tags=[])
    _guardar(repo, solo_dark, tags=["dark"])
    _guardar(repo, ambos, tags=["dark", "peak-time"])

    ventana = MainWindow(repo)

    ventana.chips_tags["dark"].setChecked(True)
    ventana.chips_tags["peak-time"].setChecked(True)
    qapp.processEvents()

    artistas = {t.artist for t in ventana.tracks_mostrados}
    assert artistas == {ambos.artist}


def test_limpiar_chips_tags_desmarca_todo_y_vuelve_a_mostrar_todo(qapp, repo, make_track):
    t1 = make_track()
    t2 = make_track()
    _guardar(repo, t1, tags=["dark"])
    _guardar(repo, t2, tags=[])

    ventana = MainWindow(repo)

    ventana.chips_tags["dark"].setChecked(True)
    qapp.processEvents()
    assert ventana.tabla.rowCount() == 1

    ventana._limpiar_chips_tags()
    qapp.processEvents()

    assert all(not boton.isChecked() for boton in ventana.chips_tags.values())
    assert ventana.tabla.rowCount() == 2


# ---------------------------------------------------------------------
# Doble clic -> abrir ficha
# ---------------------------------------------------------------------

def test_doble_clic_abre_ficha_del_track_correcto_y_recarga_si_se_acepta(qapp, repo, make_track):
    t1 = make_track()
    t2 = make_track()
    for t in (t1, t2):
        _guardar(repo, t)

    ventana = MainWindow(repo)

    fila_objetivo = next(
        fila for fila, t in enumerate(ventana.tracks_mostrados) if t.artist == t2.artist
    )

    instancia_mock = Mock()
    instancia_mock.exec.return_value = 1  # QDialog.Accepted

    with patch("gui.main_window.TrackDetailDialog", return_value=instancia_mock) as ClaseMock:
        ventana.cargar_datos = Mock()
        ventana.abrir_ficha_track(fila_objetivo, 0)

    track_pasado = ClaseMock.call_args[0][0]
    assert track_pasado.artist == t2.artist
    instancia_mock.exec.assert_called_once()
    ventana.cargar_datos.assert_called_once()


def test_doble_clic_no_recarga_si_el_dialogo_se_cancela(qapp, repo, make_track):
    t1 = make_track()
    _guardar(repo, t1)

    ventana = MainWindow(repo)

    instancia_mock = Mock()
    instancia_mock.exec.return_value = 0  # QDialog.Rejected

    with patch("gui.main_window.TrackDetailDialog", return_value=instancia_mock):
        ventana.cargar_datos = Mock()
        ventana.abrir_ficha_track(0, 0)

    ventana.cargar_datos.assert_not_called()


def test_doble_clic_abre_la_ficha_correcta_con_la_tabla_ORDENADA(qapp, repo, make_track):
    """
    Con la tabla ordenada por una columna, el numero de fila deja de
    coincidir con la posicion en tracks_mostrados. La fila debe
    resolverse por el id guardado en la celda, no por el indice.
    """
    primero = make_track(artist="AAA Primero")
    ultimo = make_track(artist="ZZZ Ultimo")

    for t in (primero, ultimo):
        _guardar(repo, t)

    ventana = MainWindow(repo)

    # Orden descendente por artista: "ZZZ Ultimo" pasa a la fila 0,
    # mientras que en tracks_mostrados sigue estando el segundo.
    ventana.tabla.sortItems(COL_ARTISTA, Qt.DescendingOrder)
    qapp.processEvents()

    assert ventana.tabla.item(0, COL_ARTISTA).text() == ultimo.artist
    assert ventana.tracks_mostrados[0].artist == primero.artist

    instancia_mock = Mock()
    instancia_mock.exec.return_value = 0  # cancelado, no recarga

    with patch("gui.main_window.TrackDetailDialog", return_value=instancia_mock) as ClaseMock:
        ventana.abrir_ficha_track(0, COL_ARTISTA)

    track_pasado = ClaseMock.call_args[0][0]
    assert track_pasado.artist == ultimo.artist


def test_marcar_una_casilla_con_la_tabla_ordenada_marca_el_track_correcto(qapp, repo, make_track):
    primero = make_track(artist="AAA Primero")
    ultimo = make_track(artist="ZZZ Ultimo")

    _guardar(repo, primero)
    id_ultimo = _guardar(repo, ultimo)

    ventana = MainWindow(repo)

    ventana.tabla.sortItems(COL_ARTISTA, Qt.DescendingOrder)
    qapp.processEvents()

    ventana.tabla.item(0, COL_CHECK).setCheckState(Qt.Checked)

    assert ventana.ids_seleccionados == {id_ultimo}


def test_doble_clic_con_fila_fuera_de_rango_no_hace_nada(qapp, repo, make_track):
    t1 = make_track()
    _guardar(repo, t1)

    ventana = MainWindow(repo)
    ventana.cargar_datos = Mock()

    with patch("gui.main_window.TrackDetailDialog") as ClaseMock:
        ventana.abrir_ficha_track(99, 0)
        ventana.abrir_ficha_track(-1, 0)

    ClaseMock.assert_not_called()
    ventana.cargar_datos.assert_not_called()


# ---------------------------------------------------------------------
# _formatear_resumen()
# ---------------------------------------------------------------------

def test_formatear_resumen_con_varias_claves_excluye_tipo(qapp):
    resultado = {"tipo": "Importación", "nuevos": 5, "duplicados": 2}
    texto = MainWindow._formatear_resumen(resultado)

    lineas = texto.split("\n")
    assert "tipo: Importación" not in texto
    assert "nuevos: 5" in lineas
    assert "duplicados: 2" in lineas


def test_formatear_resumen_solo_con_tipo_devuelve_completado(qapp):
    resultado = {"tipo": "Importación"}
    assert MainWindow._formatear_resumen(resultado) == "Completado."


# ---------------------------------------------------------------------
# cargar_datos() tambien actualiza inicio_tab
# ---------------------------------------------------------------------

def test_cargar_datos_actualiza_las_tarjetas_de_inicio_tab(qapp, repo, make_track):
    t1 = make_track()
    t2 = make_track()
    t3 = make_track()
    for t in (t1, t2, t3):
        _guardar(repo, t)

    ventana = MainWindow(repo)

    assert ventana.inicio_tab.tarjeta_total.etiqueta_numero.text() == str(len(ventana.todos_los_tracks))
    assert ventana.inicio_tab.tarjeta_total.etiqueta_numero.text() == "3"


# ---------------------------------------------------------------------
# _es_descargable() -- criterio de que tracks pueden marcarse
# ---------------------------------------------------------------------

def test_es_descargable_solo_con_url_y_sin_descargar(make_track):
    assert _es_descargable(make_track(downloaded=False)) is True
    assert _es_descargable(make_track(downloaded=True)) is False
    assert _es_descargable(make_track(downloaded=False, youtube_url="")) is False


# ---------------------------------------------------------------------
# Columna de checkbox: seleccion de tracks para descargar
# ---------------------------------------------------------------------

COL_CHECK = 0
COL_ARTISTA = 3


def _fila_de(ventana, track):
    """Numero de fila que ocupa un track en la tabla, por su artista."""
    for fila in range(ventana.tabla.rowCount()):
        if ventana.tabla.item(fila, COL_ARTISTA).text() == track.artist:
            return fila
    raise AssertionError(f"{track.artist} no aparece en la tabla")


def test_la_casilla_solo_se_ofrece_en_los_tracks_descargables(qapp, repo, make_track):
    pendiente = make_track(downloaded=False)
    ya_descargado = make_track(downloaded=True)
    sin_url = make_track(downloaded=False, youtube_url="")

    for t in (pendiente, ya_descargado, sin_url):
        _guardar(repo, t)

    ventana = MainWindow(repo)

    item_pendiente = ventana.tabla.item(_fila_de(ventana, pendiente), COL_CHECK)
    assert bool(item_pendiente.flags() & Qt.ItemIsUserCheckable)
    assert item_pendiente.checkState() == Qt.Unchecked

    for t in (ya_descargado, sin_url):
        item = ventana.tabla.item(_fila_de(ventana, t), COL_CHECK)
        assert not (item.flags() & Qt.ItemIsUserCheckable)


def test_marcar_una_casilla_guarda_el_id_del_track(qapp, repo, make_track):
    t1 = make_track()
    t2 = make_track()
    id1 = _guardar(repo, t1)
    _guardar(repo, t2)

    ventana = MainWindow(repo)

    ventana.tabla.item(_fila_de(ventana, t1), COL_CHECK).setCheckState(Qt.Checked)

    assert ventana.ids_seleccionados == {id1}
    assert ventana._ids_para_descargar() == [id1]


def test_desmarcar_una_casilla_quita_el_id(qapp, repo, make_track):
    t1 = make_track()
    id1 = _guardar(repo, t1)

    ventana = MainWindow(repo)
    item = ventana.tabla.item(_fila_de(ventana, t1), COL_CHECK)

    item.setCheckState(Qt.Checked)
    assert ventana.ids_seleccionados == {id1}

    item.setCheckState(Qt.Unchecked)
    assert ventana.ids_seleccionados == set()
    assert ventana._ids_para_descargar() is None


def test_repintar_la_tabla_no_altera_la_seleccion(qapp, repo, make_track):
    """
    El repintado escribe casillas via setCheckState, que dispara
    itemChanged. Si la bandera _repintando no funcionara, cada
    recarga se comeria la seleccion del usuario.
    """
    t1 = make_track()
    id1 = _guardar(repo, t1)

    ventana = MainWindow(repo)
    ventana.tabla.item(_fila_de(ventana, t1), COL_CHECK).setCheckState(Qt.Checked)

    ventana.cargar_datos()

    assert ventana.ids_seleccionados == {id1}
    assert ventana.tabla.item(_fila_de(ventana, t1), COL_CHECK).checkState() == Qt.Checked


def test_marcar_visibles_solo_marca_lo_que_deja_ver_el_filtro(qapp, repo, make_track):
    dark = make_track()
    otro_dark = make_track()
    fuera = make_track()

    id_dark = _guardar(repo, dark, tags=["dark"])
    id_otro = _guardar(repo, otro_dark, tags=["dark"])
    _guardar(repo, fuera, tags=[])

    ventana = MainWindow(repo)

    ventana.chips_tags["dark"].setChecked(True)
    qapp.processEvents()
    assert ventana.tabla.rowCount() == 2

    ventana._marcar_visibles()

    assert ventana.ids_seleccionados == {id_dark, id_otro}


def test_marcar_visibles_ignora_los_ya_descargados(qapp, repo, make_track):
    pendiente = make_track(downloaded=False)
    descargado = make_track(downloaded=True)

    id_pendiente = _guardar(repo, pendiente)
    _guardar(repo, descargado)

    ventana = MainWindow(repo)
    ventana._marcar_visibles()

    assert ventana.ids_seleccionados == {id_pendiente}


def test_la_seleccion_sobrevive_a_cambiar_el_filtro(qapp, repo, make_track):
    dark = make_track()
    otro = make_track()

    id_dark = _guardar(repo, dark, tags=["dark"])
    _guardar(repo, otro, tags=[])

    ventana = MainWindow(repo)
    ventana.tabla.item(_fila_de(ventana, dark), COL_CHECK).setCheckState(Qt.Checked)

    # Filtramos hasta esconder el track marcado y volvemos atras.
    ventana.campo_busqueda.setText(otro.artist)
    qapp.processEvents()
    assert ventana.ids_seleccionados == {id_dark}

    ventana.campo_busqueda.setText("")
    qapp.processEvents()

    assert ventana.ids_seleccionados == {id_dark}
    assert ventana.tabla.item(_fila_de(ventana, dark), COL_CHECK).checkState() == Qt.Checked


def test_desmarcar_todo_limpia_tambien_los_ocultos_por_un_filtro(qapp, repo, make_track):
    dark = make_track()
    otro = make_track()
    _guardar(repo, dark, tags=["dark"])
    _guardar(repo, otro, tags=[])

    ventana = MainWindow(repo)
    ventana._marcar_visibles()
    assert len(ventana.ids_seleccionados) == 2

    ventana.chips_tags["dark"].setChecked(True)
    qapp.processEvents()
    assert ventana.tabla.rowCount() == 1

    ventana._desmarcar_todo()

    assert ventana.ids_seleccionados == set()


def test_cargar_datos_descarta_las_marcas_de_lo_que_ya_se_descargo(qapp, repo, make_track):
    """
    Tras una descarga la ventana recarga. Los tracks que acaban de
    bajarse ya no son candidatos, asi que su marca debe desaparecer
    sola en vez de quedarse senalando trabajo hecho.
    """
    t1 = make_track()
    t2 = make_track()
    id1 = _guardar(repo, t1)
    id2 = _guardar(repo, t2)

    ventana = MainWindow(repo)
    ventana._marcar_visibles()
    assert ventana.ids_seleccionados == {id1, id2}

    repo.enriquecer_campos(id1, {"downloaded": True})
    ventana.cargar_datos()

    assert ventana.ids_seleccionados == {id2}


def test_el_contador_muestra_cuantos_hay_marcados(qapp, repo, make_track):
    t1 = make_track()
    t2 = make_track()
    _guardar(repo, t1)
    _guardar(repo, t2)

    ventana = MainWindow(repo)
    assert "marcados" not in ventana.etiqueta_contador.text()

    ventana.tabla.item(_fila_de(ventana, t1), COL_CHECK).setCheckState(Qt.Checked)

    assert "1 marcados para descargar" in ventana.etiqueta_contador.text()


# ---------------------------------------------------------------------
# Las acciones de descarga reciben la seleccion
# ---------------------------------------------------------------------

def test_accion_descargar_pasa_los_ids_marcados(qapp, repo, make_track):
    t1 = make_track()
    t2 = make_track()
    id1 = _guardar(repo, t1)
    _guardar(repo, t2)

    ventana = MainWindow(repo)
    ventana.tabla.item(_fila_de(ventana, t1), COL_CHECK).setCheckState(Qt.Checked)
    ventana._lanzar_worker = Mock()

    with patch.object(QMessageBox, "question", return_value=QMessageBox.Yes):
        ventana.accion_descargar()

    _, kwargs = ventana._lanzar_worker.call_args
    assert kwargs["ids"] == [id1]


def test_accion_descargar_sin_nada_marcado_pasa_none(qapp, repo, make_track):
    """
    Sin seleccion, ids=None: es lo que gui/acciones.py interpreta
    como "descarga todos los pendientes", el comportamiento de la V2.
    """
    _guardar(repo, make_track())

    ventana = MainWindow(repo)
    ventana._lanzar_worker = Mock()

    with patch.object(QMessageBox, "question", return_value=QMessageBox.Yes):
        ventana.accion_descargar()

    _, kwargs = ventana._lanzar_worker.call_args
    assert kwargs["ids"] is None


def test_actualizar_biblioteca_reenvia_la_seleccion_como_ids_descarga(qapp, repo, make_track):
    t1 = make_track()
    id1 = _guardar(repo, t1)

    ventana = MainWindow(repo)
    ventana.tabla.item(_fila_de(ventana, t1), COL_CHECK).setCheckState(Qt.Checked)
    ventana._lanzar_worker = Mock()

    with patch("gui.main_window.get_discogs_token", return_value="fake-token"), \
         patch.object(QMessageBox, "question", return_value=QMessageBox.Yes):
        ventana.accion_actualizar_biblioteca()

    _, kwargs = ventana._lanzar_worker.call_args
    assert kwargs["ids_descarga"] == [id1]
    assert kwargs["descargar"] is True
