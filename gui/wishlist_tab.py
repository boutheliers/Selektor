from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QComboBox, QPushButton,
    QTableWidget, QTableWidgetItem, QCheckBox, QMessageBox, QHeaderView,
)

from core.i18n import t

COLUMNAS = ["Artista", "Título", "Formato", "Adquirido", "Notas", "Añadido"]


class WishlistTab(QWidget):
    """
    Pestaña de deseos: cosas que quieres conseguir en vinilo, CD o
    digital. No depende de que el track ya exista en la biblioteca
    (puedes anadir algo que ni siquiera has importado todavia).
    """

    def __init__(self, repository):
        super().__init__()

        self.repository = repository
        self.items_actuales = []

        layout = QVBoxLayout(self)

        # --- Formulario para anadir ---
        formulario = QHBoxLayout()

        self.campo_artista = QLineEdit()
        self.campo_artista.setPlaceholderText(t('Artista'))
        formulario.addWidget(self.campo_artista, stretch=2)

        self.campo_titulo = QLineEdit()
        self.campo_titulo.setPlaceholderText(t('Título'))
        formulario.addWidget(self.campo_titulo, stretch=2)

        self.combo_formato = QComboBox()
        self.combo_formato.addItems(["vinyl", "cd", "digital"])
        formulario.addWidget(self.combo_formato, stretch=1)

        self.campo_notas = QLineEdit()
        self.campo_notas.setPlaceholderText(t('Notas (opcional)'))
        formulario.addWidget(self.campo_notas, stretch=2)

        self.boton_anadir = QPushButton(t('Añadir'))
        self.boton_anadir.clicked.connect(self.anadir_item)
        formulario.addWidget(self.boton_anadir)

        layout.addLayout(formulario)

        # --- Filtro ---
        barra_filtro = QHBoxLayout()

        self.check_solo_pendientes = QCheckBox(t('Solo pendientes'))
        self.check_solo_pendientes.setChecked(True)
        self.check_solo_pendientes.stateChanged.connect(self.cargar_datos)
        barra_filtro.addWidget(self.check_solo_pendientes)
        barra_filtro.addStretch()

        layout.addLayout(barra_filtro)

        # --- Tabla ---
        self.tabla = QTableWidget()
        self.tabla.setColumnCount(len(COLUMNAS))
        self.tabla.setHorizontalHeaderLabels([t(c) for c in COLUMNAS])
        self.tabla.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tabla.setSelectionBehavior(QTableWidget.SelectRows)
        self.tabla.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        layout.addWidget(self.tabla)

        # --- Acciones sobre la fila seleccionada ---
        barra_acciones = QHBoxLayout()

        self.boton_marcar_adquirido = QPushButton(t('Marcar como adquirido'))
        self.boton_marcar_adquirido.clicked.connect(self.marcar_adquirido_seleccionado)
        barra_acciones.addWidget(self.boton_marcar_adquirido)

        self.boton_eliminar = QPushButton(t('Eliminar'))
        self.boton_eliminar.clicked.connect(self.eliminar_seleccionado)
        barra_acciones.addWidget(self.boton_eliminar)

        barra_acciones.addStretch()
        layout.addLayout(barra_acciones)

        self.cargar_datos()

    def anadir_item(self):
        artist = self.campo_artista.text().strip()
        title = self.campo_titulo.text().strip()
        formato = self.combo_formato.currentText()
        notas = self.campo_notas.text().strip()

        if not artist and not title:
            QMessageBox.warning(self, t('Falta información'), t('Escribe al menos artista o título.'))
            return

        self.repository.anadir_a_wishlist(artist, title, formato, notes=notas)

        self.campo_artista.clear()
        self.campo_titulo.clear()
        self.campo_notas.clear()

        self.cargar_datos()

    def cargar_datos(self):
        solo_pendientes = self.check_solo_pendientes.isChecked()
        self.items_actuales = self.repository.get_wishlist(solo_pendientes=solo_pendientes)

        self.tabla.setRowCount(len(self.items_actuales))

        for fila, item in enumerate(self.items_actuales):
            self.tabla.setItem(fila, 0, QTableWidgetItem(item["artist"]))
            self.tabla.setItem(fila, 1, QTableWidgetItem(item["title"]))
            self.tabla.setItem(fila, 2, QTableWidgetItem(item["format"]))
            self.tabla.setItem(fila, 3, QTableWidgetItem("Sí" if item["acquired"] else "No"))
            self.tabla.setItem(fila, 4, QTableWidgetItem(item["notes"]))
            self.tabla.setItem(fila, 5, QTableWidgetItem(item["added_at"]))

    def _id_seleccionado(self):
        fila = self.tabla.currentRow()
        if fila < 0 or fila >= len(self.items_actuales):
            return None
        return self.items_actuales[fila]["id"]

    def marcar_adquirido_seleccionado(self):
        wishlist_id = self._id_seleccionado()

        if wishlist_id is None:
            QMessageBox.information(self, t('Nada seleccionado'), t('Selecciona un item de la lista primero.'))
            return

        self.repository.marcar_adquirido(wishlist_id)
        self.cargar_datos()

    def eliminar_seleccionado(self):
        wishlist_id = self._id_seleccionado()

        if wishlist_id is None:
            QMessageBox.information(self, t('Nada seleccionado'), t('Selecciona un item de la lista primero.'))
            return

        respuesta = QMessageBox.question(
            self, t('Eliminar'), t('¿Seguro que quieres eliminar este item de la wishlist?')
        )
        if respuesta == QMessageBox.Yes:
            self.repository.eliminar_de_wishlist(wishlist_id)
            self.cargar_datos()
