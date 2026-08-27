"""
Tests para gui.wishlist_tab.WishlistTab.

Usa el fixture `repo` (WishlistTab persiste de verdad en el repositorio)
y `qapp`. Los QMessageBox modales se mockean para no bloquear el test.
"""

from unittest.mock import patch

from PySide6.QtWidgets import QMessageBox

from gui.wishlist_tab import WishlistTab


def test_anadir_item_sin_artista_ni_titulo_avisa_y_no_inserta(qapp, repo):
    tab = WishlistTab(repo)

    with patch("gui.wishlist_tab.QMessageBox.warning") as warning_mock:
        tab.anadir_item()

    warning_mock.assert_called_once()
    assert repo.get_wishlist() == []


def test_anadir_item_con_artista_relleno_inserta_y_limpia_campos(qapp, repo):
    tab = WishlistTab(repo)

    tab.campo_artista.setText("Boris Brejcha")
    tab.campo_titulo.setText("")
    tab.campo_notas.setText("buscar en vinilo")

    tab.anadir_item()

    wishlist = repo.get_wishlist()
    assert len(wishlist) == 1
    assert wishlist[0]["artist"] == "Boris Brejcha"

    assert tab.campo_artista.text() == ""
    assert tab.campo_titulo.text() == ""
    assert tab.campo_notas.text() == ""


def test_anadir_item_con_solo_titulo_relleno_tambien_inserta(qapp, repo):
    tab = WishlistTab(repo)

    tab.campo_artista.setText("")
    tab.campo_titulo.setText("Purple Noise")

    tab.anadir_item()

    assert len(repo.get_wishlist()) == 1


def test_marcar_adquirido_sin_seleccion_avisa_y_no_falla(qapp, repo):
    tab = WishlistTab(repo)
    assert tab.tabla.currentRow() == -1

    with patch("gui.wishlist_tab.QMessageBox.information") as info_mock:
        tab.marcar_adquirido_seleccionado()

    info_mock.assert_called_once()


def test_marcar_adquirido_con_fila_seleccionada_lo_marca_en_el_repo(qapp, repo):
    repo.anadir_a_wishlist("Ann Clue", "Perfect Symphony", "vinyl")

    tab = WishlistTab(repo)
    tab.cargar_datos()
    tab.tabla.setCurrentCell(0, 0)

    tab.marcar_adquirido_seleccionado()

    assert repo.get_wishlist(solo_pendientes=True) == []
    completa = repo.get_wishlist()
    assert len(completa) == 1
    assert completa[0]["acquired"] is True


def test_eliminar_seleccionado_con_confirmacion_yes_elimina_de_verdad(qapp, repo):
    repo.anadir_a_wishlist("Marika Rossa", "Purple Rain", "digital")

    tab = WishlistTab(repo)
    tab.cargar_datos()
    tab.tabla.setCurrentCell(0, 0)

    with patch("gui.wishlist_tab.QMessageBox.question", return_value=QMessageBox.Yes):
        tab.eliminar_seleccionado()

    assert repo.get_wishlist() == []


def test_eliminar_seleccionado_sin_confirmar_no_elimina(qapp, repo):
    repo.anadir_a_wishlist("Marika Rossa", "Purple Rain", "digital")

    tab = WishlistTab(repo)
    tab.cargar_datos()
    tab.tabla.setCurrentCell(0, 0)

    with patch("gui.wishlist_tab.QMessageBox.question", return_value=QMessageBox.No):
        tab.eliminar_seleccionado()

    assert len(repo.get_wishlist()) == 1


def test_eliminar_seleccionado_sin_fila_seleccionada_avisa_y_no_falla(qapp, repo):
    tab = WishlistTab(repo)

    with patch("gui.wishlist_tab.QMessageBox.information") as info_mock:
        tab.eliminar_seleccionado()

    info_mock.assert_called_once()
