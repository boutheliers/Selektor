"""
La capa que dibuja el tutorial por encima de la ventana.

Oscurece todo menos el elemento del que se está hablando, y pone al lado
un globo con la explicación y los botones. Son unas pocas decenas de
líneas de Qt y ninguna dependencia nueva: menos que integrar una
librería de terceros, y se testea como cualquier otro widget.
"""

from PySide6.QtCore import Qt, QRect, QEvent
from PySide6.QtGui import QPainter, QColor, QPainterPath, QFont
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame,
)

from core.i18n import t
from core.tutorial import marcar_visto

# Cuánto se oscurece lo que no es el objetivo.
OPACIDAD_FONDO = 190

# Margen entre el recorte y el widget resaltado, para que el borde no
# quede pegado y se vea que es él y no el de al lado.
MARGEN_RECORTE = 6

ANCHO_GLOBO = 380
SEPARACION_GLOBO = 14


class TutorialOverlay(QWidget):
    """
    Se crea sobre la ventana principal, recorre los pasos y desaparece.

    No es modal a propósito: bloquear la app durante la explicación
    impediría lo único que de verdad enseña, que es tocar las cosas
    mientras te las cuentan.
    """

    def __init__(self, ventana, recorrido, pasos, al_terminar=None):
        super().__init__(ventana)

        self.ventana = ventana
        self.recorrido = recorrido
        self.pasos = list(pasos)
        self.al_terminar = al_terminar
        self.indice = 0

        self.setAttribute(Qt.WA_StyledBackground, False)
        self.setFocusPolicy(Qt.StrongFocus)

        self._construir_globo()

        self.ventana.installEventFilter(self)
        self.setGeometry(self.ventana.rect())

        self.mostrar_paso(0)

    # ------------------------------------------------------------------
    # Interfaz
    # ------------------------------------------------------------------

    def _construir_globo(self):
        self.globo = QFrame(self)
        self.globo.setObjectName("globoTutorial")
        self.globo.setFixedWidth(ANCHO_GLOBO)
        self.globo.setStyleSheet(
            "#globoTutorial {"
            "  background-color: palette(window);"
            "  border: 2px solid palette(highlight);"
            "  border-radius: 10px;"
            "}"
        )

        layout = QVBoxLayout(self.globo)
        layout.setContentsMargins(16, 14, 16, 12)

        self.etiqueta_titulo = QLabel()
        fuente = QFont()
        fuente.setPointSize(12)
        fuente.setBold(True)
        self.etiqueta_titulo.setFont(fuente)
        self.etiqueta_titulo.setWordWrap(True)
        layout.addWidget(self.etiqueta_titulo)

        self.etiqueta_texto = QLabel()
        self.etiqueta_texto.setWordWrap(True)
        layout.addWidget(self.etiqueta_texto)

        barra = QHBoxLayout()

        self.etiqueta_progreso = QLabel()
        barra.addWidget(self.etiqueta_progreso)
        barra.addStretch()

        self.boton_saltar = QPushButton(t("Saltar"))
        self.boton_saltar.clicked.connect(self.saltar)
        barra.addWidget(self.boton_saltar)

        self.boton_anterior = QPushButton(t("Anterior"))
        self.boton_anterior.clicked.connect(self.anterior)
        barra.addWidget(self.boton_anterior)

        self.boton_siguiente = QPushButton(t("Siguiente"))
        self.boton_siguiente.setObjectName("botonPrincipal")
        self.boton_siguiente.clicked.connect(self.siguiente)
        barra.addWidget(self.boton_siguiente)

        layout.addLayout(barra)

    # ------------------------------------------------------------------
    # Navegación
    # ------------------------------------------------------------------

    @property
    def paso_actual(self):
        return self.pasos[self.indice] if self.pasos else None

    def mostrar_paso(self, indice):
        if not self.pasos:
            self.terminar()
            return

        self.indice = max(0, min(indice, len(self.pasos) - 1))
        paso = self.pasos[self.indice]

        self.etiqueta_titulo.setText(paso.titulo)
        self.etiqueta_texto.setText(paso.texto)
        self.etiqueta_progreso.setText(
            t("{actual} de {total}", actual=self.indice + 1, total=len(self.pasos))
        )

        self.boton_anterior.setEnabled(self.indice > 0)
        self.boton_siguiente.setText(
            t("Entendido") if self.indice == len(self.pasos) - 1 else t("Siguiente")
        )

        self._recolocar()
        self.update()

    def siguiente(self):
        if self.indice >= len(self.pasos) - 1:
            self.terminar()
            return
        self.mostrar_paso(self.indice + 1)

    def anterior(self):
        self.mostrar_paso(self.indice - 1)

    def saltar(self):
        """
        Saltar cuenta como visto. Es una respuesta válida —"ya sé cómo va
        esto"— y volver a sacarlo en el siguiente arranque sería no haber
        escuchado.
        """
        self.terminar()

    def terminar(self):
        marcar_visto(self.recorrido)

        self.ventana.removeEventFilter(self)
        self.ventana = None
        self.hide()

        if self.al_terminar:
            self.al_terminar(self.recorrido)

        # Lo último: a partir de aquí el objeto de C++ puede desaparecer
        # en cualquier momento, así que no debe quedar nada que hacer.
        self.deleteLater()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.saltar()
        elif event.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Right):
            self.siguiente()
        elif event.key() == Qt.Key_Left:
            self.anterior()
        else:
            super().keyPressEvent(event)

    # ------------------------------------------------------------------
    # Colocación y dibujo
    # ------------------------------------------------------------------

    def widget_objetivo(self):
        """
        El widget del paso actual, o None si el paso no señala ninguno o
        la ruta ya no existe.

        Que no exista no debe romper el tutorial: si algún día se renombra
        un botón, el paso se enseña centrado en vez de reventar la app.
        """

        paso = self.paso_actual

        if paso is None or not paso.objetivo:
            return None

        objeto = self.ventana

        for parte in paso.objetivo.split("."):
            objeto = getattr(objeto, parte, None)
            if objeto is None:
                return None

        return objeto if isinstance(objeto, QWidget) else None

    def rect_objetivo(self):
        """Zona a recortar, en coordenadas de esta capa."""

        widget = self.widget_objetivo()

        if widget is None or not widget.isVisible():
            return None

        esquina = widget.mapTo(self.ventana, widget.rect().topLeft())
        rect = QRect(esquina, widget.size())

        return rect.adjusted(
            -MARGEN_RECORTE, -MARGEN_RECORTE, MARGEN_RECORTE, MARGEN_RECORTE
        )

    def _recolocar(self):
        """
        Pone el globo debajo del elemento resaltado, o encima si abajo no
        cabe. Sin objetivo, centrado.
        """

        self.globo.adjustSize()
        alto = self.globo.height()
        ancho = self.globo.width()

        rect = self.rect_objetivo()

        if rect is None:
            self.globo.move(
                (self.width() - ancho) // 2, (self.height() - alto) // 2
            )
            return

        x = min(max(0, rect.left()), max(0, self.width() - ancho))
        y = rect.bottom() + SEPARACION_GLOBO

        if y + alto > self.height():
            y = rect.top() - alto - SEPARACION_GLOBO

        y = max(0, min(y, max(0, self.height() - alto)))

        self.globo.move(x, y)

    def paintEvent(self, event):
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.Antialiasing)

        camino = QPainterPath()
        camino.addRect(self.rect().toRectF() if hasattr(self.rect(), "toRectF")
                       else self.rect())

        rect = self.rect_objetivo()

        if rect is not None:
            hueco = QPainterPath()
            hueco.addRoundedRect(rect.toRectF() if hasattr(rect, "toRectF") else rect, 8, 8)
            camino = camino.subtracted(hueco)

        pintor.fillPath(camino, QColor(0, 0, 0, OPACIDAD_FONDO))

        if rect is not None:
            pluma = self.palette().highlight().color()
            pintor.setPen(pluma)
            pintor.drawRoundedRect(rect, 8, 8)

    def eventFilter(self, objeto, evento):
        # Qt puede seguir entregando eventos DESPUÉS de deleteLater(),
        # cuando los atributos de Python ya no están. Sin esta guarda,
        # cerrar el tutorial deja un reguero de AttributeError en la
        # consola (que Qt se traga, así que ni siquiera rompe nada de
        # forma visible: solo ensucia).
        ventana = getattr(self, "ventana", None)

        if ventana is None:
            return False

        if objeto is ventana and evento.type() in (
            QEvent.Resize, QEvent.Move, QEvent.Show,
        ):
            self.setGeometry(ventana.rect())
            self._recolocar()

        return super().eventFilter(objeto, evento)
