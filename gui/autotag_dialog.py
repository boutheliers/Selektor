"""
Revisión de las etiquetas propuestas a partir del BPM.

El pre-etiquetado es una aproximación, no una verdad: acierta bastante
con la energía y bastante menos con el momento de la noche. Por eso
nada se aplica sin pasar por aquí, y cada fila se puede desmarcar.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QDialogButtonBox,
    QAbstractItemView,
)

from core.i18n import t

COL_APLICAR = 0
COL_ARTISTA = 1
COL_TEMA = 2
COL_BPM = 3
COL_TAGS = 4

COLUMNAS = ["Aplicar", "Artista", "Tema", "BPM", "Etiquetas propuestas"]


class PropuestaTagsDialog(QDialog):
    """
    Lista las propuestas para que el usuario las revise antes de que se
    escriba nada en la biblioteca.
    """

    def __init__(self, propuestas, parent=None):
        super().__init__(parent)

        self.setWindowTitle(t('Etiquetar por BPM'))
        self.resize(760, 560)

        self.propuestas = list(propuestas)

        layout = QVBoxLayout(self)

        explicacion = QLabel(
            t('Estas etiquetas se deducen del BPM de cada track. La energía suele acertar; el momento de la noche es más discutible, así que en la zona intermedia no se propone nada.\n\nNada se aplica hasta que aceptes, y lo que ya tuvieras etiquetado a mano no se toca.')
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

        self.botones = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        self.botones.button(QDialogButtonBox.Ok).setText(t('Aplicar'))
        self.botones.accepted.connect(self.accept)
        self.botones.rejected.connect(self.reject)
        layout.addWidget(self.botones)

        self._pintar()

    def _pintar(self):
        self.tabla.blockSignals(True)
        self.tabla.setRowCount(len(self.propuestas))

        for fila, propuesta in enumerate(self.propuestas):
            item_aplicar = QTableWidgetItem()
            item_aplicar.setFlags(
                Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsUserCheckable
            )
            item_aplicar.setCheckState(Qt.Checked)
            self.tabla.setItem(fila, COL_APLICAR, item_aplicar)

            self.tabla.setItem(fila, COL_ARTISTA, QTableWidgetItem(propuesta.artist))
            self.tabla.setItem(fila, COL_TEMA, QTableWidgetItem(propuesta.title))

            item_bpm = QTableWidgetItem(propuesta.descripcion_bpm())
            if propuesta.bpm_corregido:
                item_bpm.setToolTip(
                    t('El análisis detectó la mitad del tempo real (un error habitual). Para etiquetar se usa el valor corregido; el BPM guardado del track no se modifica.')
                )
            self.tabla.setItem(fila, COL_BPM, item_bpm)

            self.tabla.setItem(
                fila, COL_TAGS, QTableWidgetItem(", ".join(propuesta.tags))
            )

        self.tabla.blockSignals(False)

        self.tabla.itemChanged.connect(self._actualizar_resumen)
        self._actualizar_resumen()

    def _marcar_todo(self, marcar):
        estado = Qt.Checked if marcar else Qt.Unchecked

        for fila in range(self.tabla.rowCount()):
            self.tabla.item(fila, COL_APLICAR).setCheckState(estado)

    def _actualizar_resumen(self, *_):
        marcadas = len(self.propuestas_aceptadas())
        total = len(self.propuestas)
        self.etiqueta_resumen.setText(
            t("{marcadas} de {total} seleccionadas", marcadas=marcadas, total=total)
        )

    def propuestas_aceptadas(self):
        """Solo las filas que el usuario ha dejado marcadas."""

        aceptadas = []

        for fila, propuesta in enumerate(self.propuestas):
            item = self.tabla.item(fila, COL_APLICAR)
            if item is not None and item.checkState() == Qt.Checked:
                aceptadas.append(propuesta)

        return aceptadas
