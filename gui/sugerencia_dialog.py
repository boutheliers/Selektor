"""
Revisión de la tracklist propuesta por el motor de sugerencia.

La propuesta es un punto de partida, no una orden. Por eso cada track
se puede desmarcar, y cada fila enseña **por qué** está ahí: si no se
puede discutir el criterio, no se puede corregir.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QDialogButtonBox,
    QAbstractItemView,
)

from core.i18n import t

COL_INCLUIR = 0
COL_FASE = 1
COL_ARTISTA = 2
COL_TEMA = 3
COL_MOTIVOS = 4

COLUMNAS = ["Incluir", "Tramo", "Artista", "Tema", "Por qué"]


class SugerenciaDialog(QDialog):

    def __init__(self, sugerencias, set_obj, parent=None):
        super().__init__(parent)

        self.setWindowTitle(t('Tracklist propuesta'))
        self.resize(880, 620)

        self.sugerencias = list(sugerencias)

        layout = QVBoxLayout(self)

        horas = set_obj.duracion_horas()
        layout.addWidget(QLabel(
            t("Propuesta para {nombre} — {horas} h desde las {inicio}.",
              nombre=set_obj.display_name(), horas=horas,
              inicio=set_obj.start_time)
        ))

        explicacion = QLabel(
            t('Los tramos salen de la hora a la que empiezas y de cuánto dura el set. Dentro de cada uno se eligen los tracks que mejor encajan, penalizando lo que ya sonó hace poco en esta misma sala.\n\nEs un punto de partida: desmarca lo que no te convenza y reordénalo después a mano.')
        )
        explicacion.setWordWrap(True)
        layout.addWidget(explicacion)

        self.tabla = QTableWidget()
        self.tabla.setColumnCount(len(COLUMNAS))
        self.tabla.setHorizontalHeaderLabels([t(c) for c in COLUMNAS])
        self.tabla.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tabla.setSelectionBehavior(QTableWidget.SelectRows)
        self.tabla.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tabla.setAlternatingRowColors(True)
        self.tabla.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        layout.addWidget(self.tabla)

        barra = QHBoxLayout()

        self.boton_marcar = QPushButton(t('☑ Marcar todo'))
        self.boton_marcar.clicked.connect(lambda: self._marcar_todo(True))
        barra.addWidget(self.boton_marcar)

        self.boton_desmarcar = QPushButton(t('☐ Desmarcar todo'))
        self.boton_desmarcar.clicked.connect(lambda: self._marcar_todo(False))
        barra.addWidget(self.boton_desmarcar)

        barra.addStretch()

        self.etiqueta_resumen = QLabel()
        barra.addWidget(self.etiqueta_resumen)

        layout.addLayout(barra)

        botones = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        botones.button(QDialogButtonBox.Ok).setText(t('Usar esta tracklist'))
        botones.accepted.connect(self.accept)
        botones.rejected.connect(self.reject)
        layout.addWidget(botones)

        self._pintar()

    def _pintar(self):
        self.tabla.blockSignals(True)
        self.tabla.setRowCount(len(self.sugerencias))

        for fila, sugerencia in enumerate(self.sugerencias):
            item = QTableWidgetItem()
            item.setFlags(
                Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsUserCheckable
            )
            item.setCheckState(Qt.Checked)
            self.tabla.setItem(fila, COL_INCLUIR, item)

            self.tabla.setItem(fila, COL_FASE, QTableWidgetItem(sugerencia.fase))
            self.tabla.setItem(
                fila, COL_ARTISTA, QTableWidgetItem(sugerencia.track.artist)
            )
            self.tabla.setItem(
                fila, COL_TEMA, QTableWidgetItem(sugerencia.track.title)
            )

            item_motivos = QTableWidgetItem(", ".join(sugerencia.motivos))
            item_motivos.setToolTip(
                t("Puntuación: {p}", p=sugerencia.puntuacion)
            )
            self.tabla.setItem(fila, COL_MOTIVOS, item_motivos)

        self.tabla.blockSignals(False)
        self.tabla.itemChanged.connect(self._actualizar_resumen)
        self._actualizar_resumen()

    def _marcar_todo(self, marcar):
        estado = Qt.Checked if marcar else Qt.Unchecked
        for fila in range(self.tabla.rowCount()):
            self.tabla.item(fila, COL_INCLUIR).setCheckState(estado)

    def _actualizar_resumen(self, *_):
        self.etiqueta_resumen.setText(t(
            "{n} de {total} tracks",
            n=len(self.sugerencias_aceptadas()), total=len(self.sugerencias),
        ))

    def sugerencias_aceptadas(self):
        aceptadas = []
        for fila, sugerencia in enumerate(self.sugerencias):
            item = self.tabla.item(fila, COL_INCLUIR)
            if item is not None and item.checkState() == Qt.Checked:
                aceptadas.append(sugerencia)
        return aceptadas

    def ids_aceptados(self):
        return [s.track.id for s in self.sugerencias_aceptadas()]
