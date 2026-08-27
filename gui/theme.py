"""
Tema visual de Selektor: paleta oscura + hoja de estilos (QSS).

Se aplica una sola vez al arrancar la app (ver gui/main_window.py,
lanzar_app()). Mantenerlo en su propio modulo permite tocar el
aspecto de toda la aplicacion sin tener que buscar estilos sueltos
repartidos por cada widget.
"""

from PySide6.QtGui import QPalette, QColor
from PySide6.QtCore import Qt

# Paleta de color: fondo oscuro tipo software de DJ, con un acento
# violeta/cian que se usa para lo interactivo (botones destacados,
# chips activos, barra de progreso, pestaña seleccionada).
FONDO = "#1c1c24"
FONDO_PANEL = "#252531"
FONDO_INPUT = "#2c2c3a"
BORDE = "#3c3c4c"
TEXTO = "#e8e8ee"
TEXTO_SECUNDARIO = "#9a9aab"
ACENTO = "#7c5cff"
ACENTO_HOVER = "#9179ff"
ACENTO_TEXTO = "#ffffff"
EXITO = "#3ecf8e"


def construir_paleta() -> QPalette:
    """
    Paleta base de Qt a juego con el QSS: hace que funciones como
    'palette(mid)' o 'palette(highlight)', usadas en estilos inline
    puntuales (ej. chips de tags), tambien salgan oscuras/coherentes
    en vez de quedarse con los colores claros del sistema.
    """

    paleta = QPalette()
    paleta.setColor(QPalette.Window, QColor(FONDO))
    paleta.setColor(QPalette.WindowText, QColor(TEXTO))
    paleta.setColor(QPalette.Base, QColor(FONDO_INPUT))
    paleta.setColor(QPalette.AlternateBase, QColor(FONDO_PANEL))
    paleta.setColor(QPalette.Text, QColor(TEXTO))
    paleta.setColor(QPalette.Button, QColor(FONDO_PANEL))
    paleta.setColor(QPalette.ButtonText, QColor(TEXTO))
    paleta.setColor(QPalette.Highlight, QColor(ACENTO))
    paleta.setColor(QPalette.HighlightedText, QColor(ACENTO_TEXTO))
    paleta.setColor(QPalette.Mid, QColor(BORDE))
    paleta.setColor(QPalette.PlaceholderText, QColor(TEXTO_SECUNDARIO))
    paleta.setColor(QPalette.ToolTipBase, QColor(FONDO_PANEL))
    paleta.setColor(QPalette.ToolTipText, QColor(TEXTO))
    paleta.setColor(QPalette.Disabled, QPalette.Text, QColor(TEXTO_SECUNDARIO))
    paleta.setColor(QPalette.Disabled, QPalette.ButtonText, QColor(TEXTO_SECUNDARIO))
    return paleta


HOJA_DE_ESTILOS = f"""
QWidget {{
    background-color: {FONDO};
    color: {TEXTO};
    font-size: 13px;
}}

QMainWindow, QDialog {{
    background-color: {FONDO};
}}

QLineEdit, QPlainTextEdit, QComboBox {{
    background-color: {FONDO_INPUT};
    border: 1px solid {BORDE};
    border-radius: 6px;
    padding: 5px 8px;
    selection-background-color: {ACENTO};
}}

QComboBox::drop-down {{
    border: none;
    width: 18px;
}}

QPushButton {{
    background-color: {FONDO_PANEL};
    border: 1px solid {BORDE};
    border-radius: 6px;
    padding: 6px 12px;
}}

QPushButton:hover {{
    background-color: {FONDO_INPUT};
    border-color: {ACENTO};
}}

QPushButton:pressed {{
    background-color: {ACENTO};
}}

QPushButton:disabled {{
    color: {TEXTO_SECUNDARIO};
}}

QPushButton#botonPrincipal {{
    background-color: {ACENTO};
    color: {ACENTO_TEXTO};
    font-weight: bold;
    border: none;
}}

QPushButton#botonPrincipal:hover {{
    background-color: {ACENTO_HOVER};
}}

QFrame#separadorVertical {{
    color: {BORDE};
}}

QTableWidget {{
    background-color: {FONDO_PANEL};
    alternate-background-color: {FONDO_INPUT};
    gridline-color: {BORDE};
    border: 1px solid {BORDE};
    border-radius: 6px;
    selection-background-color: {ACENTO};
    selection-color: {ACENTO_TEXTO};
}}

QTableWidget::item {{
    padding: 4px;
}}

QHeaderView::section {{
    background-color: {FONDO};
    color: {TEXTO_SECUNDARIO};
    padding: 6px;
    border: none;
    border-bottom: 2px solid {BORDE};
    font-weight: bold;
}}

QTabWidget::pane {{
    border: 1px solid {BORDE};
    border-radius: 6px;
    top: -1px;
}}

QTabBar::tab {{
    background-color: transparent;
    color: {TEXTO_SECUNDARIO};
    padding: 8px 18px;
    border-bottom: 2px solid transparent;
}}

QTabBar::tab:selected {{
    color: {TEXTO};
    border-bottom: 2px solid {ACENTO};
}}

QTabBar::tab:hover {{
    color: {TEXTO};
}}

QProgressBar {{
    background-color: {FONDO_INPUT};
    border: 1px solid {BORDE};
    border-radius: 6px;
    text-align: center;
    color: {TEXTO};
}}

QProgressBar::chunk {{
    background-color: {ACENTO};
    border-radius: 5px;
}}

QScrollBar:vertical, QScrollBar:horizontal {{
    background: {FONDO};
    border: none;
}}

QScrollBar::handle {{
    background: {BORDE};
    border-radius: 4px;
}}

QScrollBar::handle:hover {{
    background: {ACENTO};
}}

QToolTip {{
    background-color: {FONDO_PANEL};
    color: {TEXTO};
    border: 1px solid {BORDE};
}}

QFrame#tarjetaEstadistica {{
    background-color: {FONDO_PANEL};
    border: 1px solid {BORDE};
    border-radius: 10px;
}}

QLabel#numeroEstadistica {{
    font-size: 26px;
    font-weight: bold;
    color: {ACENTO};
}}

QLabel#tituloEstadistica {{
    color: {TEXTO_SECUNDARIO};
    font-size: 12px;
}}
"""
