"""
Tests de gui.sets_tab.SetsTab.

La pestaña persiste de verdad contra el repositorio (fixture `repo`),
igual que hacen los tests de WishlistTab. Los QMessageBox modales se
mockean para que no bloqueen.
"""

from unittest.mock import patch

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox

from models.set import Set, ESTADO_EN_CURSO, ESTADO_TOCADO
from models.venue import Venue
from gui.sets_tab import (
    SetsTab, SeleccionarTracksDialog,
    COL_SET_FECHA, COL_TL_PINCHADO, COL_TL_POSICION, COL_TL_ORIGEN,
)


@pytest.fixture
def tracks(repo, make_track):
    """Cuatro tracks guardados; devuelve la lista de objetos Track."""
    guardados = []
    for _ in range(4):
        t = make_track()
        repo.save(t)
        guardados.append(repo.find_existing(t.artist, t.title, t.version))
    return guardados


def _seleccionar_primer_set(tab):
    tab.tabla_sets.setCurrentCell(0, COL_SET_FECHA)


# ---------------------------------------------------------------------
# Lista de sets
# ---------------------------------------------------------------------

def test_la_pestana_arranca_vacia_y_con_los_botones_apagados(qapp, repo):
    tab = SetsTab(repo)

    assert tab.tabla_sets.rowCount() == 0
    assert tab.set_actual is None
    assert tab.boton_guardar.isEnabled() is False
    assert tab.boton_anadir_tracks.isEnabled() is False


def test_sin_set_seleccionado_la_ficha_no_se_puede_editar(qapp, repo):
    """
    Un formulario editable promete que lo escrito se puede guardar. Sin
    set seleccionado no hay dónde guardarlo, así que la ficha y la
    tracklist se apagan enteras: si no, se rellena el bolo completo,
    se pulsa un "Guardar" gris y no pasa nada ni se explica por qué.
    """
    tab = SetsTab(repo)

    assert tab.vistas.isEnabled() is False
    assert tab.grupo_tracklist.isEnabled() is False
    assert "Nuevo set" in tab.etiqueta_titulo.text()


def test_crear_un_set_enciende_la_ficha(qapp, repo):
    tab = SetsTab(repo)

    tab.nuevo_set()

    assert tab.vistas.isEnabled() is True
    assert tab.grupo_tracklist.isEnabled() is True


def test_eliminar_el_ultimo_set_vuelve_a_apagar_la_ficha(qapp, repo):
    repo.save_set(Set(name="Bolo"))
    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)

    with patch("gui.sets_tab.QMessageBox.question", return_value=QMessageBox.Yes):
        tab.eliminar_set_seleccionado()

    assert tab.vistas.isEnabled() is False
    assert tab.grupo_tracklist.isEnabled() is False


def test_nuevo_set_lo_crea_lo_lista_y_lo_deja_seleccionado(qapp, repo):
    tab = SetsTab(repo)

    tab.nuevo_set()

    assert tab.tabla_sets.rowCount() == 1
    assert tab.set_actual is not None
    assert tab.boton_guardar.isEnabled() is True
    assert len(repo.get_all_sets()) == 1


def test_los_sets_se_listan_del_mas_reciente_al_mas_antiguo(qapp, repo):
    repo.save_set(Set(name="Viejo", date="2025-01-10"))
    repo.save_set(Set(name="Reciente", date="2026-06-20"))

    tab = SetsTab(repo)

    nombres = [tab.tabla_sets.item(f, 1).text() for f in range(tab.tabla_sets.rowCount())]
    assert nombres == ["Reciente", "Viejo"]


def test_seleccionar_un_set_carga_su_ficha(qapp, repo):
    venue_id = repo.get_or_create_venue("Sala Apolo", city="Barcelona")
    repo.save_set(Set(
        venue_id=venue_id, name="Nitsa", date="2026-09-12",
        start_time="02:00", end_time="06:00", promoter="Nitsa Club",
        expected_attendance=600,
    ))

    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)

    assert tab.campo_nombre.text() == "Nitsa"
    assert tab.campo_lugar.text() == "Sala Apolo"
    assert tab.campo_ciudad.text() == "Barcelona"
    assert tab.campo_promotor.text() == "Nitsa Club"
    assert tab.campo_aforo_esperado.value() == 600
    assert "4.0 h" in tab.etiqueta_duracion.text()


def test_eliminar_un_set_sin_seleccion_avisa(qapp, repo):
    tab = SetsTab(repo)

    with patch("gui.sets_tab.QMessageBox.information") as info_mock:
        tab.eliminar_set_seleccionado()

    info_mock.assert_called_once()


def test_eliminar_un_set_confirmado_lo_borra_y_limpia_la_ficha(qapp, repo):
    repo.save_set(Set(name="Bolo", date="2026-01-01"))

    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)

    with patch("gui.sets_tab.QMessageBox.question", return_value=QMessageBox.Yes):
        tab.eliminar_set_seleccionado()

    assert repo.get_all_sets() == []
    assert tab.set_actual is None
    assert tab.tabla_sets.rowCount() == 0
    assert tab.campo_nombre.text() == ""


def test_eliminar_un_set_sin_confirmar_no_borra_nada(qapp, repo):
    repo.save_set(Set(name="Bolo"))

    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)

    with patch("gui.sets_tab.QMessageBox.question", return_value=QMessageBox.No):
        tab.eliminar_set_seleccionado()

    assert len(repo.get_all_sets()) == 1


# ---------------------------------------------------------------------
# Guardar la ficha
# ---------------------------------------------------------------------

def test_guardar_persiste_los_campos_del_formulario(qapp, repo):
    tab = SetsTab(repo)
    tab.nuevo_set()

    tab.campo_nombre.setText("Nitsa")
    tab.campo_fecha.setText("2026-09-12")
    tab.campo_inicio.setText("02:00")
    tab.campo_fin.setText("06:00")
    tab.campo_promotor.setText("Nitsa Club")
    tab.campo_publico.setText("Habitual del club")
    tab.campo_dj_anterior.setText("Un b2b de house")
    tab.campo_aforo_esperado.setValue(600)
    tab.campo_expectativas.setPlainText("Que suba desde donde lo dejen")

    tab.guardar_ficha()

    guardado = repo.get_all_sets()[0]
    assert guardado.name == "Nitsa"
    assert guardado.date == "2026-09-12"
    assert guardado.promoter == "Nitsa Club"
    assert guardado.previous_dj == "Un b2b de house"
    assert guardado.expected_attendance == 600
    assert guardado.duracion_horas() == 4.0


def test_guardar_crea_el_lugar_si_no_existia(qapp, repo):
    tab = SetsTab(repo)
    tab.nuevo_set()

    tab.campo_lugar.setText("Moog")
    tab.campo_ciudad.setText("Barcelona")
    tab.guardar_ficha()

    venue = repo.find_venue_by_name("moog")
    assert venue is not None
    assert venue.city == "Barcelona"
    assert repo.get_all_sets()[0].venue_id == venue.id


def test_guardar_reutiliza_el_lugar_aunque_se_escriba_distinto(qapp, repo):
    """
    Escribirlo con otras mayúsculas no puede crear una sala nueva: eso
    partiría el histórico.
    """
    repo.save_venue(Venue(name="Razzmatazz", city="Barcelona"))

    tab = SetsTab(repo)
    tab.nuevo_set()
    tab.campo_lugar.setText("  RAZZMATAZZ ")
    tab.guardar_ficha()

    assert len(repo.get_all_venues()) == 1


def test_guardar_confirma_en_pantalla_que_se_ha_guardado(qapp, repo):
    """
    Sin aviso hay que fiarse de que el botón ha hecho algo, y en cabina
    con prisa eso no basta.
    """
    tab = SetsTab(repo)
    tab.nuevo_set()

    tab.campo_nombre.setText("Nitsa")
    tab.guardar_ficha()

    assert "Guardado" in tab.etiqueta_guardado.text()
    assert tab._hay_cambios is False
    # Y el título de la ficha refleja ya lo guardado.
    assert "Nitsa" in tab.etiqueta_titulo.text()


def test_tocar_un_campo_avisa_de_que_hay_cambios_sin_guardar(qapp, repo):
    tab = SetsTab(repo)
    tab.nuevo_set()
    tab.guardar_ficha()

    tab.campo_promotor.setText("Nitsa Club")

    assert tab._hay_cambios is True
    assert "sin guardar" in tab.etiqueta_guardado.text()


def test_cargar_un_set_no_lo_marca_como_modificado(qapp, repo):
    """
    Rellenar los campos desde la base de datos dispara las señales de
    cambio. Sin la bandera de repintado, un set recién abierto
    aparecería como si tuviera cambios pendientes.
    """
    repo.save_set(Set(name="Bolo", promoter="Alguien", date="2026-01-01"))

    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)

    assert tab._hay_cambios is False
    assert tab.etiqueta_guardado.text() == ""


def test_cambiar_de_set_limpia_el_aviso(qapp, repo):
    repo.save_set(Set(name="Uno", date="2026-01-01"))
    repo.save_set(Set(name="Dos", date="2026-02-01"))

    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)
    tab.campo_promotor.setText("Cambio")
    assert "sin guardar" in tab.etiqueta_guardado.text()

    # Cambiar de set con la ficha a medias abre el aviso; aquí se
    # descarta para comprobar solo que el indicador se limpia.
    with patch("gui.sets_tab.QMessageBox.question", return_value=QMessageBox.Discard):
        tab.tabla_sets.setCurrentCell(1, COL_SET_FECHA)

    assert tab.etiqueta_guardado.text() == ""
    assert tab._hay_cambios is False


# ---------------------------------------------------------------------
# Aviso al cambiar de set con cambios pendientes
# ---------------------------------------------------------------------

@pytest.fixture
def dos_sets(repo):
    repo.save_set(Set(name="Uno", date="2026-02-01"))
    repo.save_set(Set(name="Dos", date="2026-01-01"))
    return repo.get_all_sets()


def test_cambiar_de_set_con_cambios_pendientes_pregunta(qapp, repo, dos_sets):
    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)
    tab.campo_promotor.setText("A medias")

    with patch("gui.sets_tab.QMessageBox.question",
               return_value=QMessageBox.Discard) as pregunta:
        tab.tabla_sets.setCurrentCell(1, COL_SET_FECHA)

    pregunta.assert_called_once()


def test_descartar_cambia_de_set_y_pierde_lo_escrito(qapp, repo, dos_sets):
    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)
    tab.campo_promotor.setText("A medias")

    with patch("gui.sets_tab.QMessageBox.question", return_value=QMessageBox.Discard):
        tab.tabla_sets.setCurrentCell(1, COL_SET_FECHA)

    assert tab.set_actual.name == "Dos"
    # El primero sigue sin promotor en la base de datos.
    assert repo.get_set(dos_sets[0].id).promoter == ""


def test_guardar_desde_el_aviso_conserva_lo_escrito_y_cambia_de_set(qapp, repo, dos_sets):
    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)
    tab.campo_promotor.setText("Nitsa Club")

    with patch("gui.sets_tab.QMessageBox.question", return_value=QMessageBox.Save):
        tab.tabla_sets.setCurrentCell(1, COL_SET_FECHA)

    assert tab.set_actual.name == "Dos"
    assert repo.get_set(dos_sets[0].id).promoter == "Nitsa Club"


def test_cancelar_el_aviso_se_queda_donde_estaba(qapp, repo, dos_sets):
    """
    Cancelar tiene que deshacer también el cambio de selección: si la
    lista se quedara marcando otro set, la ficha y la lista estarían
    diciendo cosas distintas.
    """
    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)
    tab.campo_promotor.setText("A medias")

    with patch("gui.sets_tab.QMessageBox.question", return_value=QMessageBox.Cancel):
        tab.tabla_sets.setCurrentCell(1, COL_SET_FECHA)

    assert tab.set_actual.name == "Uno"
    assert tab.tabla_sets.currentRow() == 0
    assert tab.campo_promotor.text() == "A medias"
    assert tab._hay_cambios is True


def test_sin_cambios_pendientes_no_pregunta_nada(qapp, repo, dos_sets):
    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)

    with patch("gui.sets_tab.QMessageBox.question") as pregunta:
        tab.tabla_sets.setCurrentCell(1, COL_SET_FECHA)

    pregunta.assert_not_called()
    assert tab.set_actual.name == "Dos"


def test_nuevo_set_con_cambios_pendientes_tambien_pregunta(qapp, repo, dos_sets):
    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)
    tab.campo_promotor.setText("A medias")

    with patch("gui.sets_tab.QMessageBox.question", return_value=QMessageBox.Cancel):
        tab.nuevo_set()

    # Cancelado: no se ha creado ningún set nuevo.
    assert len(repo.get_all_sets()) == 2
    assert tab.set_actual.name == "Uno"


def test_guardar_con_el_boton_no_dispara_el_aviso(qapp, repo, dos_sets):
    """
    Guardar refresca la lista y mueve la selección. Eso no puede
    interpretarse como que el usuario se va a otro set.
    """
    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)
    tab.campo_promotor.setText("Nitsa Club")

    with patch("gui.sets_tab.QMessageBox.question") as pregunta:
        tab.guardar_ficha()

    pregunta.assert_not_called()
    assert repo.get_set(dos_sets[0].id).promoter == "Nitsa Club"
    assert "Guardado" in tab.etiqueta_guardado.text()


def test_eliminar_no_pregunta_por_cambios_del_set_que_se_borra(qapp, repo, dos_sets):
    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)
    tab.campo_promotor.setText("A medias")

    with patch("gui.sets_tab.QMessageBox.question", return_value=QMessageBox.Yes):
        tab.eliminar_set_seleccionado()

    assert len(repo.get_all_sets()) == 1


def test_guardar_sin_set_seleccionado_avisa(qapp, repo):
    tab = SetsTab(repo)

    with patch("gui.sets_tab.QMessageBox.information") as info_mock:
        tab.guardar_ficha()

    info_mock.assert_called_once()


# ---------------------------------------------------------------------
# Modo directo
# ---------------------------------------------------------------------

def test_alternar_modo_directo_va_y_vuelve(qapp, repo):
    repo.save_set(Set(name="Bolo"))
    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)

    assert tab.en_modo_directo() is False

    tab.alternar_modo_directo()
    assert tab.en_modo_directo() is True
    assert "planificación" in tab.boton_modo.text()

    tab.alternar_modo_directo()
    assert tab.en_modo_directo() is False
    assert "directo" in tab.boton_modo.text()


def test_entrar_en_directo_pone_el_set_en_curso(qapp, repo):
    """
    En cabina nadie quiere acordarse de cambiar un desplegable: entrar
    en modo directo ES empezar a pinchar.
    """
    repo.save_set(Set(name="Bolo"))
    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)

    tab.alternar_modo_directo()

    assert tab.campo_estado.currentText() == ESTADO_EN_CURSO

    tab.guardar_ficha()
    assert repo.get_all_sets()[0].status == ESTADO_EN_CURSO


def test_entrar_en_directo_no_pisa_un_estado_ya_avanzado(qapp, repo):
    repo.save_set(Set(name="Bolo", status=ESTADO_TOCADO))
    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)

    tab.alternar_modo_directo()

    assert tab.campo_estado.currentText() == ESTADO_TOCADO


def test_en_directo_se_guardan_el_aforo_real_y_las_notas_rapidas(qapp, repo):
    """
    Las dos vistas escriben sobre el mismo registro: lo editado en
    directo no se pierde, y lo planificado no se machaca.
    """
    repo.save_set(Set(
        name="Bolo", expected_attendance=600,
        end_time="06:00", notes="Nota de planificación",
    ))

    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)
    tab.alternar_modo_directo()

    tab.campo_aforo_real.setValue(380)
    tab.campo_fin_directo.setText("07:30")
    tab.campo_notas_directo.setPlainText("El promotor me alarga media hora")
    tab.guardar_ficha()

    guardado = repo.get_all_sets()[0]
    assert guardado.real_attendance == 380
    assert guardado.end_time == "07:30"
    assert guardado.notes == "El promotor me alarga media hora"
    # Lo planificado sigue ahí.
    assert guardado.expected_attendance == 600


# ---------------------------------------------------------------------
# Histórico por lugar
# ---------------------------------------------------------------------

def test_el_historico_esta_oculto_en_un_lugar_nuevo(qapp, repo):
    tab = SetsTab(repo)
    tab.nuevo_set()

    tab.campo_lugar.setText("Sala que no existe")
    tab._on_lugar_cambiado()

    assert tab.grupo_historico.isVisible() is False


def test_el_historico_muestra_los_sets_anteriores_de_esa_sala(qapp, repo):
    venue_id = repo.get_or_create_venue("Apolo")
    repo.save_set(Set(venue_id=venue_id, name="Anterior 1", date="2025-05-01",
                      start_time="02:00", end_time="06:00", real_attendance=420))
    repo.save_set(Set(venue_id=venue_id, name="Anterior 2", date="2026-02-01"))

    otro = repo.get_or_create_venue("Razzmatazz")
    repo.save_set(Set(venue_id=otro, name="De otra sala", date="2026-03-01"))

    tab = SetsTab(repo)
    tab.nuevo_set()
    tab.campo_lugar.setText("Apolo")
    tab._on_lugar_cambiado()

    assert tab.tabla_historico.rowCount() == 2
    nombres = {tab.tabla_historico.item(f, 1).text() for f in range(2)}
    assert nombres == {"Anterior 1", "Anterior 2"}
    assert "De otra sala" not in nombres


def test_el_historico_no_se_incluye_a_si_mismo(qapp, repo):
    venue_id = repo.get_or_create_venue("Apolo")
    repo.save_set(Set(venue_id=venue_id, name="El de ahora", date="2026-05-01"))

    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)

    assert tab.tabla_historico.rowCount() == 0


def test_el_historico_ensena_las_notas_de_la_sala(qapp, repo):
    repo.save_venue(Venue(name="Apolo", notes="La cabina no tiene monitores"))
    venue = repo.find_venue_by_name("Apolo")
    repo.save_set(Set(venue_id=venue.id, name="Uno", date="2025-01-01"))

    tab = SetsTab(repo)
    tab.nuevo_set()
    tab.campo_lugar.setText("Apolo")
    tab._on_lugar_cambiado()

    assert "monitores" in tab.etiqueta_notas_lugar.text()


# ---------------------------------------------------------------------
# Tracklist
# ---------------------------------------------------------------------

def _anadir(tab, ids):
    """Simula el diálogo de selección devolviendo esos ids."""
    with patch("gui.sets_tab.SeleccionarTracksDialog") as DialogoMock:
        instancia = DialogoMock.return_value
        instancia.exec.return_value = 1
        instancia.ids_seleccionados.return_value = ids
        tab.anadir_tracks()


def test_anadir_tracks_los_pinta_en_orden(qapp, repo, tracks):
    repo.save_set(Set(name="Bolo"))
    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)

    _anadir(tab, [tracks[2].id, tracks[0].id])

    assert tab.tabla_tracklist.rowCount() == 2
    assert [st.track_id for st in tab.tracklist_actual] == [tracks[2].id, tracks[0].id]
    assert tab.tabla_tracklist.item(0, COL_TL_POSICION).text() == "1"
    assert tab.tabla_tracklist.item(1, COL_TL_POSICION).text() == "2"


def test_anadir_tracks_sin_set_avisa(qapp, repo):
    tab = SetsTab(repo)

    with patch("gui.sets_tab.QMessageBox.information") as info_mock:
        tab.anadir_tracks()

    info_mock.assert_called_once()


def test_lo_anadido_con_el_set_en_curso_queda_como_improvisado(qapp, repo, tracks):
    """
    El caso de cabina: algo que no estaba en el plan y lo metes sobre
    la marcha.
    """
    repo.save_set(Set(name="Bolo", status=ESTADO_EN_CURSO))
    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)

    _anadir(tab, [tracks[0].id])

    assert tab.tracklist_actual[0].improvised is True
    assert tab.tabla_tracklist.item(0, COL_TL_ORIGEN).text() == "improvisado"


def test_lo_anadido_planificando_no_es_improvisado(qapp, repo, tracks):
    repo.save_set(Set(name="Bolo"))
    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)

    _anadir(tab, [tracks[0].id])

    assert tab.tracklist_actual[0].improvised is False
    assert tab.tabla_tracklist.item(0, COL_TL_ORIGEN).text() == "planificado"


def test_marcar_la_casilla_guarda_que_el_track_sono(qapp, repo, tracks):
    repo.save_set(Set(name="Bolo"))
    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)
    _anadir(tab, [tracks[0].id, tracks[1].id])

    tab.tabla_tracklist.item(0, COL_TL_PINCHADO).setCheckState(Qt.Checked)

    guardado = repo.get_tracklist(tab.set_actual.id)
    assert guardado[0].played is True
    assert guardado[0].played_at != ""
    assert guardado[1].played is False
    assert "1 de 2 pinchados" in tab.etiqueta_tracklist.text()


def test_desmarcar_la_casilla_lo_deshace(qapp, repo, tracks):
    repo.save_set(Set(name="Bolo"))
    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)
    _anadir(tab, [tracks[0].id])

    item = tab.tabla_tracklist.item(0, COL_TL_PINCHADO)
    item.setCheckState(Qt.Checked)
    item.setCheckState(Qt.Unchecked)

    assert repo.get_tracklist(tab.set_actual.id)[0].played is False


def test_repintar_la_tracklist_no_marca_ni_desmarca_nada(qapp, repo, tracks):
    """
    El repintado escribe casillas con setCheckState, que dispara
    itemChanged. Sin la bandera _repintando, cada recarga se comería
    lo que el usuario acaba de marcar.
    """
    repo.save_set(Set(name="Bolo"))
    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)
    _anadir(tab, [tracks[0].id, tracks[1].id])

    tab.tabla_tracklist.item(0, COL_TL_PINCHADO).setCheckState(Qt.Checked)
    tab._cargar_tracklist()

    assert repo.get_tracklist(tab.set_actual.id)[0].played is True
    assert tab.tabla_tracklist.item(0, COL_TL_PINCHADO).checkState() == Qt.Checked


def test_quitar_un_track_de_la_tracklist(qapp, repo, tracks):
    repo.save_set(Set(name="Bolo"))
    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)
    _anadir(tab, [tracks[0].id, tracks[1].id])

    tab.tabla_tracklist.setCurrentCell(0, COL_TL_PINCHADO)
    tab.quitar_track_seleccionado()

    assert tab.tabla_tracklist.rowCount() == 1
    assert tab.tracklist_actual[0].track_id == tracks[1].id


def test_quitar_sin_seleccion_avisa(qapp, repo, tracks):
    repo.save_set(Set(name="Bolo"))
    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)

    with patch("gui.sets_tab.QMessageBox.information") as info_mock:
        tab.quitar_track_seleccionado()

    info_mock.assert_called_once()


def test_subir_y_bajar_reordenan_y_persisten(qapp, repo, tracks):
    repo.save_set(Set(name="Bolo"))
    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)
    _anadir(tab, [tracks[0].id, tracks[1].id, tracks[2].id])

    tab.tabla_tracklist.setCurrentCell(2, COL_TL_PINCHADO)
    tab._mover_track(-1)

    esperado = [tracks[0].id, tracks[2].id, tracks[1].id]
    assert [st.track_id for st in tab.tracklist_actual] == esperado
    assert [st.track_id for st in repo.get_tracklist(tab.set_actual.id)] == esperado

    tab._mover_track(1)
    assert [st.track_id for st in tab.tracklist_actual] == [
        tracks[0].id, tracks[1].id, tracks[2].id
    ]


def test_mover_en_los_extremos_no_hace_nada(qapp, repo, tracks):
    repo.save_set(Set(name="Bolo"))
    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)
    _anadir(tab, [tracks[0].id, tracks[1].id])

    tab.tabla_tracklist.setCurrentCell(0, COL_TL_PINCHADO)
    tab._mover_track(-1)

    tab.tabla_tracklist.setCurrentCell(1, COL_TL_PINCHADO)
    tab._mover_track(1)

    assert [st.track_id for st in tab.tracklist_actual] == [tracks[0].id, tracks[1].id]


def test_reordenar_no_borra_lo_ya_pinchado(qapp, repo, tracks):
    repo.save_set(Set(name="Bolo"))
    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)
    _anadir(tab, [tracks[0].id, tracks[1].id])

    tab.tabla_tracklist.item(0, COL_TL_PINCHADO).setCheckState(Qt.Checked)

    tab.tabla_tracklist.setCurrentCell(0, COL_TL_PINCHADO)
    tab._mover_track(1)

    guardado = {st.track_id: st for st in repo.get_tracklist(tab.set_actual.id)}
    assert guardado[tracks[0].id].played is True


# ---------------------------------------------------------------------
# Diálogo de selección de tracks
# ---------------------------------------------------------------------

def test_el_dialogo_filtra_por_texto(qapp, repo, make_track):
    a = make_track(artist="Boris Brejcha", title="Purple Noise")
    b = make_track(artist="Ann Clue", title="Perfect Symphony")

    dialogo = SeleccionarTracksDialog([a, b])
    assert dialogo.tabla.rowCount() == 2

    dialogo.campo_busqueda.setText("boris")
    assert dialogo.tabla.rowCount() == 1
    assert dialogo.tabla.item(0, 0).text() == "Boris Brejcha"


def test_el_dialogo_devuelve_los_ids_seleccionados(qapp, repo, tracks):
    dialogo = SeleccionarTracksDialog(tracks)

    dialogo.tabla.selectRow(1)

    assert dialogo.ids_seleccionados() == [tracks[1].id]


# ---------------------------------------------------------------------
# Flujo completo: planificar, pinchar, cerrar, ver en el histórico
# ---------------------------------------------------------------------

def test_flujo_completo_de_un_bolo(qapp, repo, tracks):
    """
    El ensayo que pide la checklist de QA, en versión automática.
    """
    tab = SetsTab(repo)

    # 1. Planificar
    tab.nuevo_set()
    tab.campo_nombre.setText("Nitsa")
    tab.campo_lugar.setText("Sala Apolo")
    tab.campo_fecha.setText("2026-09-12")
    tab.campo_inicio.setText("02:00")
    tab.campo_fin.setText("06:00")
    tab.guardar_ficha()

    _anadir(tab, [tracks[0].id, tracks[1].id])

    # 2. En directo: se pincha lo planificado y algo improvisado
    tab.alternar_modo_directo()
    tab.tabla_tracklist.item(0, COL_TL_PINCHADO).setCheckState(Qt.Checked)
    _anadir(tab, [tracks[3].id])
    tab.tabla_tracklist.item(2, COL_TL_PINCHADO).setCheckState(Qt.Checked)

    tab.campo_aforo_real.setValue(410)
    tab.campo_estado.setCurrentText(ESTADO_TOCADO)
    tab.guardar_ficha()

    # 3. El set queda cerrado y con sus datos
    guardado = repo.get_all_sets()[0]
    assert guardado.status == ESTADO_TOCADO
    assert guardado.real_attendance == 410

    # 4. Solo cuenta como pinchado lo que se marcó
    pinchados = repo.get_tracks_pinchados_en_lugar(guardado.venue_id)
    assert set(pinchados) == {tracks[0].id, tracks[3].id}
    assert pinchados[tracks[0].id] == "2026-09-12"

    # 5. Y aparece en el histórico del siguiente bolo en esa sala
    tab.nuevo_set()
    tab.campo_lugar.setText("sala apolo")
    tab._on_lugar_cambiado()

    assert tab.tabla_historico.rowCount() == 1
    assert tab.tabla_historico.item(0, 1).text() == "Nitsa"


# ---------------------------------------------------------------------
# Propuesta automática de tracklist
# ---------------------------------------------------------------------

def _tracks_etiquetados(repo, make_track, n=30):
    """Biblioteca variada y con duración, para que el motor tenga material."""
    plantillas = [
        (["warm-up", "low-energy"], 360),
        (["warm-up", "medium-energy"], 380),
        (["peak-time", "high-energy"], 400),
        (["peak-time", "medium-energy"], 420),
        (["closing", "medium-energy"], 440),
    ]
    ids = []
    for i in range(n):
        tags, dur = plantillas[i % len(plantillas)]
        t = make_track()
        repo.save(t)
        guardado = repo.find_existing(t.artist, t.title, t.version)
        repo.enriquecer_campos(guardado.id, {"duration": dur, "downloaded": True})
        repo.set_tags_for_track(guardado.id, tags)
        ids.append(guardado.id)
    return ids


def test_proponer_sin_set_avisa(qapp, repo):
    tab = SetsTab(repo)

    with patch("gui.sets_tab.QMessageBox.information") as info_mock:
        tab.proponer_tracklist()

    info_mock.assert_called_once()


def test_proponer_sin_horario_explica_que_falta(qapp, repo, make_track):
    """
    Los tramos salen de la hora y la duración: sin eso no hay nada que
    repartir, y conviene decirlo en vez de devolver una lista vacía.
    """
    _tracks_etiquetados(repo, make_track, n=10)
    repo.save_set(Set(name="Bolo", date="2026-09-12"))

    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)

    with patch("gui.sets_tab.QMessageBox.information") as info_mock:
        tab.proponer_tracklist()

    mensaje = info_mock.call_args[0][2]
    assert "hora" in mensaje.lower()


def test_proponer_rellena_la_tracklist_vacia_sin_preguntar(qapp, repo, make_track):
    _tracks_etiquetados(repo, make_track, n=30)
    repo.save_set(Set(name="Bolo", date="2026-09-12",
                      start_time="02:00", end_time="04:00"))

    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)

    with patch("gui.sets_tab.SugerenciaDialog") as DialogoMock, \
         patch("gui.sets_tab.QMessageBox.question") as pregunta:
        instancia = DialogoMock.return_value
        instancia.exec.return_value = 1
        instancia.ids_aceptados.return_value = [1, 2, 3]
        tab.proponer_tracklist()

    pregunta.assert_not_called()
    assert [st.track_id for st in repo.get_tracklist(tab.set_actual.id)] == [1, 2, 3]
    assert tab.tabla_tracklist.rowCount() == 3


def test_cancelar_la_propuesta_no_toca_la_tracklist(qapp, repo, make_track):
    ids = _tracks_etiquetados(repo, make_track, n=10)
    repo.save_set(Set(name="Bolo", start_time="02:00", end_time="04:00"))

    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)
    _anadir(tab, ids[:2])

    with patch("gui.sets_tab.SugerenciaDialog") as DialogoMock:
        DialogoMock.return_value.exec.return_value = 0
        tab.proponer_tracklist()

    assert [st.track_id for st in repo.get_tracklist(tab.set_actual.id)] == ids[:2]


def test_con_tracklist_previa_puede_sustituirse(qapp, repo, make_track):
    ids = _tracks_etiquetados(repo, make_track, n=10)
    repo.save_set(Set(name="Bolo", start_time="02:00", end_time="04:00"))

    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)
    _anadir(tab, [ids[0], ids[1]])

    with patch("gui.sets_tab.SugerenciaDialog") as DialogoMock, \
         patch("gui.sets_tab.QMessageBox.question", return_value=QMessageBox.Yes):
        instancia = DialogoMock.return_value
        instancia.exec.return_value = 1
        instancia.ids_aceptados.return_value = [ids[5], ids[6]]
        tab.proponer_tracklist()

    assert [st.track_id for st in repo.get_tracklist(tab.set_actual.id)] == [ids[5], ids[6]]


def test_con_tracklist_previa_puede_anadirse_al_final(qapp, repo, make_track):
    """
    Una lista preparada a mano es trabajo que no se tira sin permiso.
    """
    ids = _tracks_etiquetados(repo, make_track, n=10)
    repo.save_set(Set(name="Bolo", start_time="02:00", end_time="04:00"))

    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)
    _anadir(tab, [ids[0], ids[1]])

    with patch("gui.sets_tab.SugerenciaDialog") as DialogoMock, \
         patch("gui.sets_tab.QMessageBox.question", return_value=QMessageBox.No):
        instancia = DialogoMock.return_value
        instancia.exec.return_value = 1
        instancia.ids_aceptados.return_value = [ids[1], ids[5]]
        tab.proponer_tracklist()

    guardada = [st.track_id for st in repo.get_tracklist(tab.set_actual.id)]
    assert guardada == [ids[0], ids[1], ids[5]]


def test_cancelar_el_aviso_de_reemplazo_deja_todo_igual(qapp, repo, make_track):
    ids = _tracks_etiquetados(repo, make_track, n=10)
    repo.save_set(Set(name="Bolo", start_time="02:00", end_time="04:00"))

    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)
    _anadir(tab, [ids[0], ids[1]])

    with patch("gui.sets_tab.SugerenciaDialog") as DialogoMock, \
         patch("gui.sets_tab.QMessageBox.question", return_value=QMessageBox.Cancel):
        instancia = DialogoMock.return_value
        instancia.exec.return_value = 1
        instancia.ids_aceptados.return_value = [ids[5]]
        tab.proponer_tracklist()

    assert [st.track_id for st in repo.get_tracklist(tab.set_actual.id)] == [ids[0], ids[1]]


def test_la_propuesta_pasa_al_motor_lo_pinchado_en_esa_sala(qapp, repo, make_track):
    """
    Es la razón de ser del histórico: no repetir en un sitio lo que ya
    sonó allí hace poco.
    """
    ids = _tracks_etiquetados(repo, make_track, n=10)
    venue_id = repo.get_or_create_venue("Apolo")

    anterior = repo.save_set(Set(venue_id=venue_id, name="Anterior", date="2026-08-01"))
    repo.set_tracklist(anterior, [ids[0]])
    repo.marcar_track_pinchado(anterior, ids[0])

    repo.save_set(Set(venue_id=venue_id, name="Nuevo", date="2026-09-12",
                      start_time="02:00", end_time="04:00"))

    tab = SetsTab(repo)
    _seleccionar_primer_set(tab)

    with patch("gui.sets_tab.sugerir_tracklist", return_value=[]) as motor, \
         patch("gui.sets_tab.QMessageBox.information"):
        tab.proponer_tracklist()

    _, kwargs = motor.call_args
    assert kwargs["pinchados"] == {ids[0]: "2026-08-01"}
