from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFrame, QLabel, QSizePolicy,
)
from PySide6.QtCore import Qt

from core.i18n import t


class _TarjetaEstadistica(QFrame):
    """
    Caja simple con un numero grande y una descripcion debajo (ej.
    "127" / "Temas en la biblioteca"). Cada pestaña de Inicio esta
    hecha de varias de estas, en fila.
    """

    def __init__(self, titulo, parent=None):
        super().__init__(parent)
        self.setObjectName("tarjetaEstadistica")
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

        layout = QVBoxLayout(self)

        self.etiqueta_numero = QLabel("0")
        self.etiqueta_numero.setObjectName("numeroEstadistica")
        self.etiqueta_numero.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.etiqueta_numero)

        etiqueta_titulo = QLabel(titulo)
        etiqueta_titulo.setObjectName("tituloEstadistica")
        etiqueta_titulo.setAlignment(Qt.AlignCenter)
        etiqueta_titulo.setWordWrap(True)
        layout.addWidget(etiqueta_titulo)

    def set_valor(self, valor):
        self.etiqueta_numero.setText(str(valor))


class InicioTab(QWidget):
    """
    Primera pantalla que se ve al abrir Selektor: un vistazo rapido
    al estado de la biblioteca (cuantos temas hay, cuantos faltan por
    enriquecer o descargar, cuantos favoritos) y los ultimos temas
    añadidos. Es la pantalla que ya se imaginaba en las primeras
    conversaciones del proyecto y que hasta ahora no se habia hecho.

    No consulta la base de datos por su cuenta: recibe la lista de
    tracks ya cargada por la ventana principal (actualizar_datos),
    para no duplicar consultas ni arriesgarse a desincronizarse de lo
    que se ve en la pestaña de Biblioteca.
    """

    MAX_ULTIMOS_MOSTRADOS = 8

    def __init__(self, parent=None):
        super().__init__(parent)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)

        titulo = QLabel(t('Selektor'))
        titulo.setStyleSheet("font-size: 22px; font-weight: bold;")
        layout.addWidget(titulo)

        subtitulo = QLabel(t('Tu biblioteca musical, de un vistazo.'))
        subtitulo.setStyleSheet("color: palette(mid);")
        layout.addWidget(subtitulo)

        fila_tarjetas = QHBoxLayout()
        fila_tarjetas.setSpacing(14)

        self.tarjeta_total = _TarjetaEstadistica(t("Temas en la biblioteca"))
        self.tarjeta_pendientes_enriquecer = _TarjetaEstadistica(t("Pendientes de enriquecer"))
        self.tarjeta_pendientes_descargar = _TarjetaEstadistica(t("Pendientes de descargar"))
        self.tarjeta_favoritos = _TarjetaEstadistica(t("Favoritos"))

        for tarjeta in (
            self.tarjeta_total, self.tarjeta_pendientes_enriquecer,
            self.tarjeta_pendientes_descargar, self.tarjeta_favoritos,
        ):
            fila_tarjetas.addWidget(tarjeta)

        layout.addLayout(fila_tarjetas)

        etiqueta_ultimos = QLabel(t('Últimos añadidos'))
        etiqueta_ultimos.setStyleSheet("font-size: 15px; font-weight: bold; margin-top: 8px;")
        layout.addWidget(etiqueta_ultimos)

        self.contenedor_ultimos = QVBoxLayout()
        self.contenedor_ultimos.setSpacing(2)
        layout.addLayout(self.contenedor_ultimos)

        self.etiqueta_vacio = QLabel(t('Todavía no hay tracks en la biblioteca. Importa una playlist para empezar.'))
        self.etiqueta_vacio.setStyleSheet("color: palette(mid);")
        layout.addWidget(self.etiqueta_vacio)

        layout.addStretch()

        self._filas_ultimos = []

    def actualizar(self, tracks):
        total = len(tracks)
        pendientes_enriquecer = sum(1 for t in tracks if not t.label)
        pendientes_descargar = sum(1 for t in tracks if t.youtube_url and not t.downloaded)
        favoritos = sum(1 for t in tracks if t.favorite)

        self.tarjeta_total.set_valor(total)
        self.tarjeta_pendientes_enriquecer.set_valor(pendientes_enriquecer)
        self.tarjeta_pendientes_descargar.set_valor(pendientes_descargar)
        self.tarjeta_favoritos.set_valor(favoritos)

        for fila in self._filas_ultimos:
            fila.deleteLater()
        self._filas_ultimos = []

        # Los tracks llegan ordenados por id ascendente (asi es como
        # los devuelve el repositorio): los ultimos anadidos son el
        # final de la lista, en orden inverso.
        ultimos = list(reversed(tracks[-self.MAX_ULTIMOS_MOSTRADOS:]))

        self.etiqueta_vacio.setVisible(not ultimos)

        for track in ultimos:
            texto = track.display_name() or t("(sin título)")
            if track.album:
                texto += f" — {track.album}"
            etiqueta = QLabel(f"•  {texto}")
            etiqueta.setStyleSheet("padding: 2px 0;")
            self.contenedor_ultimos.addWidget(etiqueta)
            self._filas_ultimos.append(etiqueta)
