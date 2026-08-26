from PySide6.QtWidgets import QInputDialog, QLineEdit


def ask_discogs_token_gui() -> str:
    """
    Pide el token de Discogs mediante una ventana emergente, en vez de
    por consola (la consola no existe en el .exe empaquetado con
    --windowed).
    """
    texto, aceptado = QInputDialog.getText(
        None,
        "Token de Discogs necesario",
        "Para enriquecer con Discogs necesitas un token personal.\n"
        "Consíguelo gratis (tarda 1 minuto) en:\n"
        "https://www.discogs.com/settings/developers\n\n"
        "Pega aquí tu token:",
        QLineEdit.Normal,
        "",
    )
    if aceptado:
        return texto.strip()
    return ""
