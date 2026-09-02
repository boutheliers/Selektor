"""
Tests del diálogo de revisión de etiquetas por BPM y de su enganche en
la ventana principal.
"""

from unittest.mock import Mock, patch

from PySide6.QtCore import Qt

from core.autotag import PropuestaTags
from gui.autotag_dialog import PropuestaTagsDialog, COL_APLICAR, COL_BPM, COL_TAGS
from gui.main_window import MainWindow


def _propuesta(track_id=1, bpm=132.0, bpm_norm=132.0, tags=None):
    return PropuestaTags(
        track_id=track_id, artist=f"Artista {track_id}", title=f"Tema {track_id}",
        bpm_original=bpm, bpm_normalizado=bpm_norm,
        tags=tags or ["high-energy", "peak-time"],
    )


# ---------------------------------------------------------------------
# Diálogo
# ---------------------------------------------------------------------

def test_el_dialogo_lista_todas_las_propuestas_marcadas(qapp):
    dialogo = PropuestaTagsDialog([_propuesta(1), _propuesta(2)])

    assert dialogo.tabla.rowCount() == 2
    assert dialogo.tabla.item(0, COL_APLICAR).checkState() == Qt.Checked
    assert len(dialogo.propuestas_aceptadas()) == 2
    assert "2 de 2" in dialogo.etiqueta_resumen.text()


def test_desmarcar_una_fila_la_deja_fuera(qapp):
    dialogo = PropuestaTagsDialog([_propuesta(1), _propuesta(2)])

    dialogo.tabla.item(0, COL_APLICAR).setCheckState(Qt.Unchecked)

    aceptadas = dialogo.propuestas_aceptadas()
    assert [p.track_id for p in aceptadas] == [2]
    assert "1 de 2" in dialogo.etiqueta_resumen.text()


def test_marcar_y_desmarcar_todo(qapp):
    dialogo = PropuestaTagsDialog([_propuesta(1), _propuesta(2), _propuesta(3)])

    dialogo._marcar_todo(False)
    assert dialogo.propuestas_aceptadas() == []

    dialogo._marcar_todo(True)
    assert len(dialogo.propuestas_aceptadas()) == 3


def test_el_bpm_corregido_se_muestra_con_la_flecha_y_su_explicacion(qapp):
    dialogo = PropuestaTagsDialog([_propuesta(1, bpm=63.0, bpm_norm=126.0)])

    item = dialogo.tabla.item(0, COL_BPM)
    assert item.text() == "63 → 126"
    assert "mitad del tempo" in item.toolTip()


def test_un_bpm_sin_corregir_se_muestra_a_secas(qapp):
    dialogo = PropuestaTagsDialog([_propuesta(1, bpm=126.0, bpm_norm=126.0)])

    assert dialogo.tabla.item(0, COL_BPM).text() == "126"


def test_los_tags_propuestos_se_ven_en_la_fila(qapp):
    dialogo = PropuestaTagsDialog([_propuesta(1, tags=["medium-energy"])])

    assert dialogo.tabla.item(0, COL_TAGS).text() == "medium-energy"


# ---------------------------------------------------------------------
# Enganche en la ventana principal
# ---------------------------------------------------------------------

def _guardar(repo, track):
    """
    Guarda un track con su BPM.

    repo.save() solo persiste identidad y metadatos de lanzamiento: el
    bpm es un campo de análisis y se escribe con enriquecer_campos,
    igual que hacen los tests de la V2 con 'downloaded'.
    """
    repo.save(track)
    guardado = repo.find_existing(track.artist, track.title, track.version)
    if track.bpm is not None:
        repo.enriquecer_campos(guardado.id, {"bpm": track.bpm})
    return guardado.id


def test_sin_nada_que_proponer_avisa_y_no_abre_el_dialogo(qapp, repo, make_track):
    _guardar(repo, make_track(bpm=None))

    ventana = MainWindow(repo)

    with patch("gui.main_window.QMessageBox.information") as info_mock, \
         patch("gui.main_window.PropuestaTagsDialog") as DialogoMock:
        ventana.accion_etiquetar_por_bpm()

    info_mock.assert_called_once()
    DialogoMock.assert_not_called()


def test_aceptar_el_dialogo_escribe_los_tags_en_la_biblioteca(qapp, repo, make_track):
    track_id = _guardar(repo, make_track(bpm=132.0))

    ventana = MainWindow(repo)

    instancia = Mock()
    instancia.exec.return_value = 1
    instancia.propuestas_aceptadas.return_value = [
        PropuestaTags(track_id=track_id, tags=["high-energy", "peak-time"])
    ]

    with patch("gui.main_window.PropuestaTagsDialog", return_value=instancia), \
         patch("gui.main_window.QMessageBox.information"):
        ventana.accion_etiquetar_por_bpm()

    assert set(repo.get_tags_for_track(track_id)) == {"high-energy", "peak-time"}


def test_cancelar_el_dialogo_no_escribe_nada(qapp, repo, make_track):
    track_id = _guardar(repo, make_track(bpm=132.0))

    ventana = MainWindow(repo)

    instancia = Mock()
    instancia.exec.return_value = 0

    with patch("gui.main_window.PropuestaTagsDialog", return_value=instancia):
        ventana.accion_etiquetar_por_bpm()

    assert repo.get_tags_for_track(track_id) == []


def test_tras_etiquetar_la_tabla_refleja_los_tags_nuevos(qapp, repo, make_track):
    """
    Etiquetar sin recargar dejaría la tabla mintiendo hasta el siguiente
    refresco.
    """
    track_id = _guardar(repo, make_track(bpm=132.0))

    ventana = MainWindow(repo)

    instancia = Mock()
    instancia.exec.return_value = 1
    instancia.propuestas_aceptadas.return_value = [
        PropuestaTags(track_id=track_id, tags=["high-energy"])
    ]

    with patch("gui.main_window.PropuestaTagsDialog", return_value=instancia), \
         patch("gui.main_window.QMessageBox.information"):
        ventana.accion_etiquetar_por_bpm()

    assert "high-energy" in ventana.todos_los_tracks[0].tags
