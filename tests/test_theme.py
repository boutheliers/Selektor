from PySide6.QtGui import QPalette

from gui.theme import construir_paleta, HOJA_DE_ESTILOS


def test_construir_paleta_devuelve_qpalette(qapp):
    paleta = construir_paleta()
    assert isinstance(paleta, QPalette)


def test_hoja_de_estilos_es_string_no_vacio():
    assert isinstance(HOJA_DE_ESTILOS, str)
    assert len(HOJA_DE_ESTILOS.strip()) > 0


def test_hoja_de_estilos_contiene_selectores_clave():
    assert "QPushButton" in HOJA_DE_ESTILOS
    assert "QTableWidget" in HOJA_DE_ESTILOS
    assert "#botonPrincipal" in HOJA_DE_ESTILOS
