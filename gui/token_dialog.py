from PySide6.QtWidgets import QInputDialog, QLineEdit

from core.i18n import t


def ask_discogs_token_gui() -> str:
    """
    Pide el token de Discogs mediante una ventana emergente, en vez de
    por consola (la consola no existe en el .exe empaquetado con
    --windowed).
    """
    texto, aceptado = QInputDialog.getText(
        None,
        t('Token de Discogs necesario'),
        t('Para enriquecer con Discogs necesitas un token personal.\nConsíguelo gratis (tarda 1 minuto) en:\nhttps://www.discogs.com/settings/developers\n\nPega aquí tu token:'),
        QLineEdit.Normal,
        "",
    )
    if aceptado:
        return texto.strip()
    return ""
