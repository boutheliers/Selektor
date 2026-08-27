"""
Tests para gui.token_dialog.ask_discogs_token_gui.
"""

from unittest.mock import patch

from gui.token_dialog import ask_discogs_token_gui


def test_devuelve_el_token_recortado_cuando_el_usuario_acepta(qapp):
    with patch("gui.token_dialog.QInputDialog.getText", return_value=("  mi-token-123  ", True)):
        resultado = ask_discogs_token_gui()

    assert resultado == "mi-token-123"


def test_devuelve_cadena_vacia_cuando_el_usuario_cancela(qapp):
    with patch("gui.token_dialog.QInputDialog.getText", return_value=("cualquier cosa", False)):
        resultado = ask_discogs_token_gui()

    assert resultado == ""
