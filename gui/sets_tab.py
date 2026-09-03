"""
Pestaña de sets: preparar un bolo y llevarlo en cabina.

La pieza central es que la ficha de un set NO es un formulario que se
cierra al guardar. El mismo registro se rellena antes (planificación) y
se sigue editando durante (aforo real, hora de fin, notas rápidas). Por
eso hay dos vistas sobre los mismos datos —planificación y directo— y
un botón para pasar de una a otra, en vez de dos pantallas distintas
que habría que mantener sincronizadas.
"""

from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QGridLayout,
    QLineEdit, QPlainTextEdit, QSpinBox, QComboBox, QPushButton, QLabel,
    QTableWidget, QTableWidgetItem, QHeaderView, QSplitter, QScrollArea,
    QStackedWidget, QMessageBox, QDialog, QDialogButtonBox, QGroupBox,
    QAbstractItemView,
)

from models.set import Set, ESTADOS, ESTADO_EN_CURSO
from models.venue import Venue
from core.sugerencia import sugerir_tracklist
from gui.sugerencia_dialog import SugerenciaDialog

from core.i18n import t

# Columnas de la lista de sets (izquierda)
COL_SET_FECHA = 0
COL_SET_NOMBRE = 1
COL_SET_LUGAR = 2
COL_SET_ESTADO = 3
COLUMNAS_SETS = ["Fecha", "Set", "Lugar", "Estado"]

# Columnas de la tracklist
COL_TL_PINCHADO = 0
COL_TL_POSICION = 1
COL_TL_ARTISTA = 2
COL_TL_TEMA = 3
COL_TL_ORIGEN = 4
COLUMNAS_TRACKLIST = ["✓", "#", "Artista", "Tema", "Origen"]

# Tamaño de letra de la vista de directo. Grande a propósito: en cabina
# se lee de reojo, con poca luz y sin tiempo de acercarse a la pantalla.
PUNTOS_DIRECTO = 15


class SeleccionarTracksDialog(QDialog):
    """
    Diálogo para elegir tracks de la biblioteca y añadirlos a un set.
    Filtra por texto y permite selección múltiple.
    """

    def __init__(self, tracks, parent=None):
        super().__init__(parent)

        self.setWindowTitle(t('Añadir tracks al set'))
        self.resize(600, 500)

        self.tracks = tracks

        layout = QVBoxLayout(self)

        self.campo_busqueda = QLineEdit()
        self.campo_busqueda.setPlaceholderText(t('Buscar por artista o título...'))
        self.campo_busqueda.textChanged.connect(self._filtrar)
        layout.addWidget(self.campo_busqueda)

        self.tabla = QTableWidget()
        self.tabla.setColumnCount(2)
        self.tabla.setHorizontalHeaderLabels([t("Artista"), t("Tema")])
        self.tabla.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tabla.setSelectionBehavior(QTableWidget.SelectRows)
        self.tabla.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.tabla.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.tabla)

        botones = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        botones.accepted.connect(self.accept)
        botones.rejected.connect(self.reject)
        layout.addWidget(botones)

        self._filtrar()

    def _filtrar(self):
        texto = self.campo_busqueda.text().strip().lower()

        self.mostrados = [
            t for t in self.tracks
            if not texto or texto in f"{t.artist} {t.title}".lower()
        ]

        self.tabla.setRowCount(len(self.mostrados))

        for fila, track in enumerate(self.mostrados):
            item_artista = QTableWidgetItem(track.artist)
            item_artista.setData(Qt.UserRole, track.id)
            self.tabla.setItem(fila, 0, item_artista)
            self.tabla.setItem(fila, 1, QTableWidgetItem(track.title))

    def ids_seleccionados(self):
        ids = []
        for indice in self.tabla.selectionModel().selectedRows():
            item = self.tabla.item(indice.row(), 0)
            if item is not None:
                ids.append(item.data(Qt.UserRole))
        return ids


class SetsTab(QWidget):
    """
    Pestaña "Sets": a la izquierda todos los bolos, a la derecha la
    ficha del seleccionado con su tracklist y el histórico del lugar.
    """

    def __init__(self, repository):
        super().__init__()

        self.repository = repository

        self.sets_mostrados = []
        self.set_actual = None
        self.tracks_biblioteca = []
        self.tracklist_actual = []

        # Igual que en la tabla de la biblioteca: al repintar escribimos
        # casillas nosotros, y sin esta bandera cada repintado parecería
        # que el usuario ha marcado y desmarcado tracks.
        self._repintando = False

        # Lo mismo para la ficha: rellenar los campos desde la base de
        # datos dispara las señales de "ha cambiado", y sin la bandera
        # un set recién cargado aparecería como si tuviera cambios sin
        # guardar.
        self._pintando_ficha = False
        self._hay_cambios = False

        # Cuando somos nosotros los que movemos la selección de la
        # lista (al guardar, o al deshacer un cambio de set cancelado)
        # no hay que volver a preguntar por los cambios pendientes.
        self._cambiando_seleccion = False

        layout = QVBoxLayout(self)

        splitter = QSplitter(Qt.Horizontal)

        splitter.addWidget(self._construir_panel_izquierdo())
        splitter.addWidget(self._construir_panel_derecho())

        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 3)

        layout.addWidget(splitter)

        self._conectar_deteccion_de_cambios()

        self.cargar_sets()
        self._actualizar_habilitados()

    def _conectar_deteccion_de_cambios(self):
        """
        Cualquier campo de la ficha que se toque marca el set como
        "sin guardar". Es la otra mitad del aviso de guardado: saber
        que se guardó sirve de poco si no se sabe cuándo hace falta.
        """

        for campo in (
            self.campo_nombre, self.campo_lugar, self.campo_ciudad,
            self.campo_fecha, self.campo_inicio, self.campo_fin,
            self.campo_promotor, self.campo_publico, self.campo_dj_anterior,
            self.campo_fin_directo,
        ):
            campo.textChanged.connect(self._marcar_cambios)

        for area in (
            self.campo_expectativas, self.campo_notas, self.campo_notas_directo,
        ):
            area.textChanged.connect(self._marcar_cambios)

        for spin in (self.campo_aforo_esperado, self.campo_aforo_real):
            spin.valueChanged.connect(self._marcar_cambios)

        for combo in (self.campo_tipo_fiesta, self.campo_estado):
            combo.currentTextChanged.connect(self._marcar_cambios)

    def _marcar_cambios(self, *_):
        if self._pintando_ficha or self.set_actual is None:
            return

        self._hay_cambios = True
        self.etiqueta_guardado.setText(t('● Cambios sin guardar'))

    def _marcar_guardado(self):
        self._hay_cambios = False
        self.etiqueta_guardado.setText(
            t("✓ Guardado a las {hora}", hora=datetime.now().strftime('%H:%M:%S'))
        )

    # ------------------------------------------------------------------
    # Construcción de la interfaz
    # ------------------------------------------------------------------

    def _construir_panel_izquierdo(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)

        barra = QHBoxLayout()

        self.boton_nuevo = QPushButton(t('＋ Nuevo set'))
        self.boton_nuevo.setToolTip(t('Crea un set en blanco para empezar a planificarlo'))
        self.boton_nuevo.clicked.connect(self.nuevo_set)
        barra.addWidget(self.boton_nuevo)

        self.boton_eliminar = QPushButton("🗑")
        self.boton_eliminar.setToolTip(t('Elimina el set seleccionado y su tracklist'))
        self.boton_eliminar.clicked.connect(self.eliminar_set_seleccionado)
        barra.addWidget(self.boton_eliminar)

        layout.addLayout(barra)

        self.tabla_sets = QTableWidget()
        self.tabla_sets.setColumnCount(len(COLUMNAS_SETS))
        self.tabla_sets.setHorizontalHeaderLabels([t(c) for c in COLUMNAS_SETS])
        self.tabla_sets.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tabla_sets.setSelectionBehavior(QTableWidget.SelectRows)
        self.tabla_sets.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tabla_sets.setAlternatingRowColors(True)
        self.tabla_sets.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.tabla_sets.itemSelectionChanged.connect(self._on_set_seleccionado)
        layout.addWidget(self.tabla_sets)

        return panel

    def _construir_panel_derecho(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)

        # --- Cabecera: título + cambio de vista + guardar ---
        cabecera = QHBoxLayout()

        self.etiqueta_titulo = QLabel()
        fuente_titulo = QFont()
        fuente_titulo.setPointSize(13)
        fuente_titulo.setBold(True)
        self.etiqueta_titulo.setFont(fuente_titulo)
        cabecera.addWidget(self.etiqueta_titulo, stretch=1)

        self.boton_modo = QPushButton(t('▶ Modo directo'))
        self.boton_modo.setToolTip(
            t('Cambia a la vista reducida y de letra grande, con solo lo que se toca en cabina. El set es el mismo: no se pierde nada de lo planificado.')
        )
        self.boton_modo.clicked.connect(self.alternar_modo_directo)
        cabecera.addWidget(self.boton_modo)

        self.boton_guardar = QPushButton(t('💾 Guardar'))
        self.boton_guardar.setObjectName("botonPrincipal")
        self.boton_guardar.clicked.connect(self.guardar_ficha)
        cabecera.addWidget(self.boton_guardar)

        layout.addLayout(cabecera)

        # Estado de guardado. Sin esto hay que fiarse de que el boton
        # ha hecho algo, que en cabina y con prisa no es suficiente.
        self.etiqueta_guardado = QLabel()
        self.etiqueta_guardado.setAlignment(Qt.AlignRight)
        layout.addWidget(self.etiqueta_guardado)

        # --- Las dos vistas sobre el mismo registro ---
        self.vistas = QStackedWidget()
        self.vistas.addWidget(self._construir_vista_planificacion())
        self.vistas.addWidget(self._construir_vista_directo())
        layout.addWidget(self.vistas)

        # --- Tracklist (visible en las dos vistas: es lo que se usa
        #     tanto al preparar como al pinchar) ---
        self.grupo_tracklist = self._construir_tracklist()
        layout.addWidget(self.grupo_tracklist)

        return panel

    def _construir_vista_planificacion(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)

        contenido = QWidget()
        formulario = QFormLayout(contenido)

        self.campo_nombre = QLineEdit()
        self.campo_nombre.setPlaceholderText(t('Nitsa, cierre de temporada...'))
        formulario.addRow(t('Set:'), self.campo_nombre)

        self.campo_lugar = QLineEdit()
        self.campo_lugar.setPlaceholderText(t('Sala Apolo'))
        self.campo_lugar.setToolTip(
            t('Si ya has pinchado aquí, aparecerá el histórico debajo. Da igual cómo lo escribas: mayúsculas y acentos no crean una sala nueva.')
        )
        self.campo_lugar.editingFinished.connect(self._on_lugar_cambiado)
        formulario.addRow(t('Lugar:'), self.campo_lugar)

        self.campo_ciudad = QLineEdit()
        formulario.addRow(t('Ciudad:'), self.campo_ciudad)

        self.campo_fecha = QLineEdit()
        self.campo_fecha.setPlaceholderText(t('2026-09-12'))
        formulario.addRow(t('Fecha:'), self.campo_fecha)

        horas = QHBoxLayout()
        self.campo_inicio = QLineEdit()
        self.campo_inicio.setPlaceholderText(t('02:00'))
        horas.addWidget(self.campo_inicio)
        horas.addWidget(QLabel("→"))
        self.campo_fin = QLineEdit()
        self.campo_fin.setPlaceholderText(t('06:00'))
        horas.addWidget(self.campo_fin)
        self.etiqueta_duracion = QLabel()
        horas.addWidget(self.etiqueta_duracion)
        horas.addStretch()
        self.campo_inicio.editingFinished.connect(self._actualizar_duracion)
        self.campo_fin.editingFinished.connect(self._actualizar_duracion)
        formulario.addRow(t('Horario:'), horas)

        self.campo_tipo_fiesta = QComboBox()
        self.campo_tipo_fiesta.setEditable(True)
        self.campo_tipo_fiesta.addItems(["", "semanal", "única", "festival", "privada"])
        formulario.addRow(t('Tipo de fiesta:'), self.campo_tipo_fiesta)

        self.campo_promotor = QLineEdit()
        formulario.addRow(t('Promotor:'), self.campo_promotor)

        self.campo_aforo_esperado = QSpinBox()
        self.campo_aforo_esperado.setRange(0, 200000)
        self.campo_aforo_esperado.setSpecialValueText("—")
        formulario.addRow(t('Aforo esperado:'), self.campo_aforo_esperado)

        self.campo_publico = QLineEdit()
        self.campo_publico.setPlaceholderText(t('Habitual del club, gente joven...'))
        formulario.addRow(t('Público:'), self.campo_publico)

        self.campo_dj_anterior = QLineEdit()
        self.campo_dj_anterior.setPlaceholderText(t('Qué pincharon antes de ti'))
        formulario.addRow(t('Antes de ti:'), self.campo_dj_anterior)

        self.campo_expectativas = QPlainTextEdit()
        self.campo_expectativas.setPlaceholderText(t('Qué te ha pedido el promotor'))
        self.campo_expectativas.setFixedHeight(60)
        formulario.addRow(t('Expectativas:'), self.campo_expectativas)

        self.campo_notas = QPlainTextEdit()
        self.campo_notas.setFixedHeight(80)
        formulario.addRow(t('Notas:'), self.campo_notas)

        # --- Histórico del lugar ---
        self.grupo_historico = QGroupBox(t('Sets anteriores en este lugar'))
        layout_historico = QVBoxLayout(self.grupo_historico)

        self.etiqueta_notas_lugar = QLabel()
        self.etiqueta_notas_lugar.setWordWrap(True)
        layout_historico.addWidget(self.etiqueta_notas_lugar)

        self.tabla_historico = QTableWidget()
        self.tabla_historico.setColumnCount(4)
        self.tabla_historico.setHorizontalHeaderLabels(
            [t("Fecha"), t("Set"), t("Duración"), t("Aforo real")]
        )
        self.tabla_historico.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tabla_historico.setSelectionBehavior(QTableWidget.SelectRows)
        self.tabla_historico.setFixedHeight(140)
        self.tabla_historico.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout_historico.addWidget(self.tabla_historico)

        formulario.addRow(self.grupo_historico)

        self.grupo_historico.hide()

        scroll.setWidget(contenido)
        return scroll

    def _construir_vista_directo(self):
        """
        Solo lo que se toca en cabina, con letra grande. Todo lo demás
        del set sigue existiendo: esta vista no borra ni oculta datos,
        solo aparta lo que ahora mismo no hace falta.
        """

        panel = QWidget()
        layout = QGridLayout(panel)

        fuente = QFont()
        fuente.setPointSize(PUNTOS_DIRECTO)

        self.etiqueta_directo_lugar = QLabel()
        fuente_lugar = QFont()
        fuente_lugar.setPointSize(PUNTOS_DIRECTO + 3)
        fuente_lugar.setBold(True)
        self.etiqueta_directo_lugar.setFont(fuente_lugar)
        layout.addWidget(self.etiqueta_directo_lugar, 0, 0, 1, 2)

        etiqueta_estado = QLabel(t('Estado'))
        etiqueta_estado.setFont(fuente)
        layout.addWidget(etiqueta_estado, 1, 0)

        self.campo_estado = QComboBox()
        self.campo_estado.addItems(list(ESTADOS))
        self.campo_estado.setFont(fuente)
        layout.addWidget(self.campo_estado, 1, 1)

        etiqueta_fin = QLabel(t('Hora de fin'))
        etiqueta_fin.setFont(fuente)
        layout.addWidget(etiqueta_fin, 2, 0)

        self.campo_fin_directo = QLineEdit()
        self.campo_fin_directo.setFont(fuente)
        self.campo_fin_directo.setPlaceholderText(t('06:00'))
        layout.addWidget(self.campo_fin_directo, 2, 1)

        etiqueta_aforo = QLabel(t('Aforo real'))
        etiqueta_aforo.setFont(fuente)
        layout.addWidget(etiqueta_aforo, 3, 0)

        self.campo_aforo_real = QSpinBox()
        self.campo_aforo_real.setRange(0, 200000)
        self.campo_aforo_real.setSpecialValueText("—")
        self.campo_aforo_real.setFont(fuente)
        layout.addWidget(self.campo_aforo_real, 3, 1)

        etiqueta_notas = QLabel(t('Notas rápidas'))
        etiqueta_notas.setFont(fuente)
        layout.addWidget(etiqueta_notas, 4, 0)

        self.campo_notas_directo = QPlainTextEdit()
        self.campo_notas_directo.setFont(fuente)
        self.campo_notas_directo.setFixedHeight(90)
        layout.addWidget(self.campo_notas_directo, 4, 1)

        layout.setColumnStretch(1, 1)

        return panel

    def _construir_tracklist(self):
        grupo = QGroupBox(t('Tracklist'))
        layout = QVBoxLayout(grupo)

        self.tabla_tracklist = QTableWidget()
        self.tabla_tracklist.setColumnCount(len(COLUMNAS_TRACKLIST))
        self.tabla_tracklist.setHorizontalHeaderLabels([t(c) for c in COLUMNAS_TRACKLIST])
        self.tabla_tracklist.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tabla_tracklist.setSelectionBehavior(QTableWidget.SelectRows)
        self.tabla_tracklist.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tabla_tracklist.setAlternatingRowColors(True)
        self.tabla_tracklist.setToolTip(
            t('Marca la casilla ✓ cuando un track suene de verdad. Es lo que distingue lo que planificaste de lo que pinchaste.')
        )
        self.tabla_tracklist.itemChanged.connect(self._on_track_marcado)
        layout.addWidget(self.tabla_tracklist)

        barra = QHBoxLayout()

        self.boton_proponer = QPushButton(t('✨ Proponer tracklist'))
        self.boton_proponer.setObjectName("botonPrincipal")
        self.boton_proponer.setToolTip(
            t('Propone una tracklist a partir de la hora y la duración del set, las etiquetas de tu biblioteca y lo que ya pinchaste en esta sala.')
        )
        self.boton_proponer.clicked.connect(self.proponer_tracklist)
        barra.addWidget(self.boton_proponer)

        self.boton_anadir_tracks = QPushButton(t('＋ Añadir tracks'))
        self.boton_anadir_tracks.clicked.connect(self.anadir_tracks)
        barra.addWidget(self.boton_anadir_tracks)

        self.boton_quitar_track = QPushButton(t('－ Quitar'))
        self.boton_quitar_track.clicked.connect(self.quitar_track_seleccionado)
        barra.addWidget(self.boton_quitar_track)

        self.boton_subir = QPushButton("▲")
        self.boton_subir.setToolTip(t('Sube el track seleccionado en el orden'))
        self.boton_subir.clicked.connect(lambda: self._mover_track(-1))
        barra.addWidget(self.boton_subir)

        self.boton_bajar = QPushButton("▼")
        self.boton_bajar.setToolTip(t('Baja el track seleccionado en el orden'))
        self.boton_bajar.clicked.connect(lambda: self._mover_track(1))
        barra.addWidget(self.boton_bajar)

        barra.addStretch()

        self.etiqueta_tracklist = QLabel()
        barra.addWidget(self.etiqueta_tracklist)

        layout.addLayout(barra)

        return grupo

    # ------------------------------------------------------------------
    # Lista de sets
    # ------------------------------------------------------------------

    def cargar_sets(self):
        """Recarga la lista de la izquierda desde el repositorio."""

        self.sets_mostrados = self.repository.get_all_sets()

        nombres_lugar = {v.id: v.name for v in self.repository.get_all_venues()}

        self.tabla_sets.blockSignals(True)
        self.tabla_sets.setRowCount(len(self.sets_mostrados))

        for fila, s in enumerate(self.sets_mostrados):
            item_fecha = QTableWidgetItem(s.date)
            item_fecha.setData(Qt.UserRole, s.id)
            self.tabla_sets.setItem(fila, COL_SET_FECHA, item_fecha)
            self.tabla_sets.setItem(fila, COL_SET_NOMBRE, QTableWidgetItem(s.name))
            self.tabla_sets.setItem(
                fila, COL_SET_LUGAR,
                QTableWidgetItem(nombres_lugar.get(s.venue_id, "")),
            )
            self.tabla_sets.setItem(fila, COL_SET_ESTADO, QTableWidgetItem(s.status))

        self.tabla_sets.blockSignals(False)

    def _set_seleccionado(self):
        fila = self.tabla_sets.currentRow()

        if fila < 0:
            return None

        item = self.tabla_sets.item(fila, COL_SET_FECHA)
        if item is None:
            return None

        set_id = item.data(Qt.UserRole)

        for s in self.sets_mostrados:
            if s.id == set_id:
                return s

        return None

    def _on_set_seleccionado(self):
        if self._cambiando_seleccion:
            return

        seleccionado = self._set_seleccionado()

        if seleccionado is None:
            return

        # Cambiar de set con la ficha a medias perdería lo escrito, y
        # el indicador de "sin guardar" avisa pero no protege. Aquí se
        # para, y se decide.
        if not self._resolver_cambios_pendientes(seleccionado.id):
            return

        self._cargar_set_en_ficha(seleccionado)

    def _cargar_set_en_ficha(self, set_obj):
        self.set_actual = set_obj
        self._pintar_ficha(set_obj)
        self._cargar_tracklist()
        self._actualizar_habilitados()
        self.etiqueta_guardado.setText("")

    def _resolver_cambios_pendientes(self, id_destino=None):
        """
        Si el set actual tiene cambios sin guardar, pregunta qué hacer.

        Devuelve True si se puede seguir adelante (se guardó o se
        descartó) y False si el usuario ha cancelado — en cuyo caso se
        deshace el cambio de selección para dejar las cosas como
        estaban.
        """

        if not self._hay_cambios or self.set_actual is None:
            return True

        respuesta = QMessageBox.question(
            self, t('Cambios sin guardar'),
            f"«{self.set_actual.display_name()}» tiene cambios sin guardar.",
            QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel,
            QMessageBox.Save,
        )

        if respuesta == QMessageBox.Cancel:
            self._volver_a_seleccionar(self.set_actual.id)
            return False

        if respuesta == QMessageBox.Save:
            self._guardar_actual()

        self._hay_cambios = False
        return True

    def _volver_a_seleccionar(self, set_id):
        self._cambiando_seleccion = True
        self._seleccionar_set_por_id(set_id)
        self._cambiando_seleccion = False

    def nuevo_set(self):
        """Crea un set en blanco y lo deja seleccionado para editarlo."""

        if not self._resolver_cambios_pendientes():
            return

        set_id = self.repository.save_set(Set(name="Nuevo set"))

        self.cargar_sets()
        self._seleccionar_set_por_id(set_id)

        # El nombre es lo primero que se escribe: dejamos el cursor ahí
        # con el texto seleccionado, para poder teclear encima sin
        # buscar el campo ni borrar "Nuevo set" a mano.
        self.campo_nombre.setFocus()
        self.campo_nombre.selectAll()

    def eliminar_set_seleccionado(self):
        if self.set_actual is None:
            QMessageBox.information(
                self, t('Nada seleccionado'), t('Selecciona un set de la lista primero.')
            )
            return

        respuesta = QMessageBox.question(
            self, t('Eliminar set'),
            f"¿Eliminar «{self.set_actual.display_name()}» y su tracklist?\n\n"
            "Los tracks de tu biblioteca no se tocan.",
        )

        if respuesta != QMessageBox.Yes:
            return

        self.repository.eliminar_set(self.set_actual.id)

        # Se borra el set entero: lo que hubiera sin guardar se va con
        # él, y preguntar por ello ahora solo confundiría.
        self._hay_cambios = False

        self.set_actual = None
        self.cargar_sets()
        self._limpiar_ficha()
        self._actualizar_habilitados()

    # ------------------------------------------------------------------
    # Ficha del set
    # ------------------------------------------------------------------

    def _pintar_ficha(self, set_obj):
        self._pintando_ficha = True

        venue = (
            self.repository.get_venue(set_obj.venue_id)
            if set_obj.venue_id else None
        )

        self.etiqueta_titulo.setText(set_obj.display_name())

        self.campo_nombre.setText(set_obj.name)
        self.campo_lugar.setText(venue.name if venue else "")
        self.campo_ciudad.setText(venue.city if venue else "")
        self.campo_fecha.setText(set_obj.date)
        self.campo_inicio.setText(set_obj.start_time)
        self.campo_fin.setText(set_obj.end_time)
        self.campo_tipo_fiesta.setCurrentText(set_obj.party_type)
        self.campo_promotor.setText(set_obj.promoter)
        self.campo_aforo_esperado.setValue(set_obj.expected_attendance or 0)
        self.campo_publico.setText(set_obj.audience)
        self.campo_dj_anterior.setText(set_obj.previous_dj)
        self.campo_expectativas.setPlainText(set_obj.expectations)
        self.campo_notas.setPlainText(set_obj.notes)

        # Vista de directo (los mismos datos, otro subconjunto)
        self.etiqueta_directo_lugar.setText(
            venue.display_name() if venue else set_obj.display_name()
        )
        self.campo_estado.setCurrentText(set_obj.status)
        self.campo_fin_directo.setText(set_obj.end_time)
        self.campo_aforo_real.setValue(set_obj.real_attendance or 0)
        self.campo_notas_directo.setPlainText(set_obj.notes)

        self._actualizar_duracion()
        self._pintar_historico(set_obj)

        self._pintando_ficha = False
        self._hay_cambios = False

    def _limpiar_ficha(self):
        self._pintando_ficha = True

        self.etiqueta_titulo.setText("")
        for campo in (
            self.campo_nombre, self.campo_lugar, self.campo_ciudad,
            self.campo_fecha, self.campo_inicio, self.campo_fin,
            self.campo_promotor, self.campo_publico, self.campo_dj_anterior,
            self.campo_fin_directo,
        ):
            campo.clear()

        self.campo_expectativas.clear()
        self.campo_notas.clear()
        self.campo_notas_directo.clear()
        self.campo_aforo_esperado.setValue(0)
        self.campo_aforo_real.setValue(0)
        self.grupo_historico.hide()
        self.tabla_tracklist.setRowCount(0)
        self.etiqueta_tracklist.setText("")
        self.etiqueta_guardado.setText("")

        self._pintando_ficha = False
        self._hay_cambios = False

    def _leer_ficha(self):
        """
        Vuelca los campos del formulario sobre el set actual.

        Las dos vistas escriben en el mismo objeto: la hora de fin, el
        aforo real y las notas se leen de la vista que esté activa, que
        es la que el usuario acaba de tocar.
        """

        s = self.set_actual

        s.name = self.campo_nombre.text().strip()
        s.date = self.campo_fecha.text().strip()
        s.start_time = self.campo_inicio.text().strip()
        s.party_type = self.campo_tipo_fiesta.currentText().strip()
        s.promoter = self.campo_promotor.text().strip()
        s.audience = self.campo_publico.text().strip()
        s.previous_dj = self.campo_dj_anterior.text().strip()
        s.expectations = self.campo_expectativas.toPlainText().strip()

        s.expected_attendance = self.campo_aforo_esperado.value() or None
        s.real_attendance = self.campo_aforo_real.value() or None
        s.status = self.campo_estado.currentText()

        if self.en_modo_directo():
            s.end_time = self.campo_fin_directo.text().strip()
            s.notes = self.campo_notas_directo.toPlainText().strip()
        else:
            s.end_time = self.campo_fin.text().strip()
            s.notes = self.campo_notas.toPlainText().strip()

        return s

    def _guardar_actual(self):
        """
        Vuelca la ficha en la base de datos, creando el lugar si hace
        falta. No toca la lista ni la selección: eso lo hace quien
        llama, según le convenga.
        """

        nombre_lugar = self.campo_lugar.text().strip()

        if nombre_lugar:
            venue_id = self.repository.save_venue(Venue(
                name=nombre_lugar,
                city=self.campo_ciudad.text().strip(),
            ))
            self.set_actual.venue_id = venue_id

        s = self._leer_ficha()
        self.repository.save_set(s)

        return s

    def guardar_ficha(self):
        if self.set_actual is None:
            QMessageBox.information(
                self, t('Nada seleccionado'), t('Selecciona o crea un set primero.')
            )
            return

        s = self._guardar_actual()

        # Refrescamos la lista sin dejar que el cambio de selección se
        # interprete como "el usuario se va a otro set".
        self._cambiando_seleccion = True
        self.cargar_sets()
        self._seleccionar_set_por_id(s.id)
        self._cambiando_seleccion = False

        self.set_actual = self.repository.get_set(s.id)
        self._pintar_ficha(self.set_actual)
        self._cargar_tracklist()

        self.etiqueta_titulo.setText(self.set_actual.display_name())
        self._marcar_guardado()

    def _seleccionar_set_por_id(self, set_id):
        for fila in range(self.tabla_sets.rowCount()):
            item = self.tabla_sets.item(fila, COL_SET_FECHA)
            if item is not None and item.data(Qt.UserRole) == set_id:
                self.tabla_sets.setCurrentCell(fila, COL_SET_FECHA)
                return

    def _actualizar_duracion(self):
        if self.set_actual is None:
            self.etiqueta_duracion.setText("")
            return

        provisional = Set(
            start_time=self.campo_inicio.text().strip(),
            end_time=self.campo_fin.text().strip(),
        )
        horas = provisional.duracion_horas()

        self.etiqueta_duracion.setText("" if horas is None else f"({horas} h)")

    # ------------------------------------------------------------------
    # Modo directo
    # ------------------------------------------------------------------

    def en_modo_directo(self):
        return self.vistas.currentIndex() == 1

    def alternar_modo_directo(self):
        """
        Cambia entre las dos vistas del MISMO set. Al entrar en directo,
        si el set seguía marcado como planificado, se pasa a "en curso":
        es lo que estás haciendo, y en cabina nadie quiere acordarse de
        cambiar un desplegable.
        """

        if self.en_modo_directo():
            self.vistas.setCurrentIndex(0)
            self.boton_modo.setText(t('▶ Modo directo'))
            return

        self.vistas.setCurrentIndex(1)
        self.boton_modo.setText(t('✎ Volver a planificación'))

        if self.set_actual is not None and self.set_actual.esta_planificado():
            self.campo_estado.setCurrentText(ESTADO_EN_CURSO)

    # ------------------------------------------------------------------
    # Histórico del lugar
    # ------------------------------------------------------------------

    def _on_lugar_cambiado(self):
        """Al terminar de escribir el lugar, buscamos su histórico."""

        if self.set_actual is not None:
            self._pintar_historico(self.set_actual)

    def _pintar_historico(self, set_obj):
        """
        Sets anteriores en la misma sala, más lo que hayas anotado de
        ella. Es lo que quieres tener delante cuando vuelven a llamarte
        del mismo sitio.
        """

        nombre = self.campo_lugar.text().strip()
        venue = self.repository.find_venue_by_name(nombre) if nombre else None

        if venue is None:
            self.grupo_historico.hide()
            return

        anteriores = [
            s for s in self.repository.get_sets_by_venue(venue.id)
            if s.id != set_obj.id
        ]

        self.etiqueta_notas_lugar.setText(venue.notes)
        self.etiqueta_notas_lugar.setVisible(bool(venue.notes))

        self.tabla_historico.setRowCount(len(anteriores))

        for fila, s in enumerate(anteriores):
            horas = s.duracion_horas()
            self.tabla_historico.setItem(fila, 0, QTableWidgetItem(s.date))
            self.tabla_historico.setItem(fila, 1, QTableWidgetItem(s.name))
            self.tabla_historico.setItem(
                fila, 2, QTableWidgetItem("" if horas is None else f"{horas} h")
            )
            self.tabla_historico.setItem(
                fila, 3,
                QTableWidgetItem(
                    "" if s.real_attendance is None else str(s.real_attendance)
                ),
            )

        self.grupo_historico.setTitle(
            f"Sets anteriores en {venue.name} ({len(anteriores)})"
        )
        self.grupo_historico.show()

    # ------------------------------------------------------------------
    # Tracklist
    # ------------------------------------------------------------------

    def _cargar_tracklist(self):
        if self.set_actual is None:
            self.tabla_tracklist.setRowCount(0)
            return

        self.tracklist_actual = self.repository.get_tracklist(self.set_actual.id)

        tracks_por_id = {t.id: t for t in self.repository.get_all()}

        self._repintando = True
        self.tabla_tracklist.setRowCount(len(self.tracklist_actual))

        for fila, st in enumerate(self.tracklist_actual):
            track = tracks_por_id.get(st.track_id)

            item_check = QTableWidgetItem()
            item_check.setData(Qt.UserRole, st.track_id)
            item_check.setFlags(
                Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsUserCheckable
            )
            item_check.setCheckState(Qt.Checked if st.played else Qt.Unchecked)
            self.tabla_tracklist.setItem(fila, COL_TL_PINCHADO, item_check)

            self.tabla_tracklist.setItem(
                fila, COL_TL_POSICION, QTableWidgetItem(str(fila + 1))
            )
            self.tabla_tracklist.setItem(
                fila, COL_TL_ARTISTA,
                QTableWidgetItem(track.artist if track else "(track borrado)"),
            )
            self.tabla_tracklist.setItem(
                fila, COL_TL_TEMA, QTableWidgetItem(track.title if track else "")
            )
            self.tabla_tracklist.setItem(
                fila, COL_TL_ORIGEN,
                QTableWidgetItem("improvisado" if st.improvised else "planificado"),
            )

        self._repintando = False
        self._actualizar_contador_tracklist()

    def _actualizar_contador_tracklist(self):
        total = len(self.tracklist_actual)
        pinchados = sum(1 for st in self.tracklist_actual if st.played)

        self.etiqueta_tracklist.setText(
            "" if total == 0 else t("{pinchados} de {total} pinchados", pinchados=pinchados, total=total)
        )

    def _on_track_marcado(self, item):
        if self._repintando or item.column() != COL_TL_PINCHADO:
            return

        if self.set_actual is None:
            return

        track_id = item.data(Qt.UserRole)
        if track_id is None:
            return

        pinchado = item.checkState() == Qt.Checked

        self.repository.marcar_track_pinchado(
            self.set_actual.id, track_id, pinchado=pinchado
        )

        for st in self.tracklist_actual:
            if st.track_id == track_id:
                st.played = pinchado

        self._actualizar_contador_tracklist()

    def anadir_tracks(self):
        """
        Abre la biblioteca para elegir qué añadir. Si el set está en
        curso, lo añadido se marca como improvisado: no estaba en el
        plan y lo estás metiendo sobre la marcha.
        """

        if self.set_actual is None:
            QMessageBox.information(
                self, t('Nada seleccionado'), t('Selecciona o crea un set primero.')
            )
            return

        self.tracks_biblioteca = self.repository.get_all()

        dialogo = SeleccionarTracksDialog(self.tracks_biblioteca, parent=self)

        if not dialogo.exec():
            return

        improvisado = not self.set_actual.esta_planificado()

        for track_id in dialogo.ids_seleccionados():
            self.repository.anadir_track_a_set(
                self.set_actual.id, track_id, improvised=improvisado
            )

        self._cargar_tracklist()

    def proponer_tracklist(self):
        """
        Genera una propuesta de tracklist para el set actual y la aplica
        tras la revisión del usuario.
        """

        if self.set_actual is None:
            QMessageBox.information(
                self, t('Nada seleccionado'), t('Selecciona o crea un set primero.')
            )
            return

        if self.set_actual.duracion_minutos() is None:
            QMessageBox.information(
                self, t('Falta el horario'),
                t('Pon la hora de inicio y la de fin del set y guárdalo.\n\nLos tramos de la propuesta salen de ahí: sin saber cuándo empiezas ni cuánto dura no hay nada que repartir.'),
            )
            return

        pinchados = (
            self.repository.get_tracks_pinchados_en_lugar(self.set_actual.venue_id)
            if self.set_actual.venue_id else {}
        )

        sugerencias = sugerir_tracklist(
            self.set_actual,
            self.repository.get_all_with_tags(),
            pinchados=pinchados,
        )

        if not sugerencias:
            QMessageBox.information(
                self, t('Sin propuesta'),
                t('No hay tracks en la biblioteca con los que construir el set.'),
            )
            return

        dialogo = SugerenciaDialog(sugerencias, self.set_actual, parent=self)

        if not dialogo.exec():
            return

        ids = dialogo.ids_aceptados()

        if not ids:
            return

        if not self._confirmar_reemplazo_de_tracklist(ids):
            return

        self._cargar_tracklist()

    def _confirmar_reemplazo_de_tracklist(self, ids_propuestos):
        """
        Aplica la propuesta. Si ya había tracklist, pregunta si sustituirla
        o añadir la propuesta al final, en vez de decidirlo por su cuenta:
        una lista preparada a mano es trabajo que no se tira sin permiso.

        Lo ya pinchado se conserva pase lo que pase — de eso se encarga
        `set_tracklist` en el repositorio.
        """

        actuales = [st.track_id for st in self.tracklist_actual]

        if not actuales:
            self.repository.set_tracklist(self.set_actual.id, ids_propuestos)
            return True

        respuesta = QMessageBox.question(
            self, t('Ya hay tracklist'),
            f"Este set ya tiene {len(actuales)} tracks.\n\n"
            "Sí — sustituir la lista por la propuesta.\n"
            "No — añadir la propuesta al final de lo que ya hay.",
            QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel,
            QMessageBox.No,
        )

        if respuesta == QMessageBox.Cancel:
            return False

        if respuesta == QMessageBox.Yes:
            self.repository.set_tracklist(self.set_actual.id, ids_propuestos)
            return True

        nuevos = [i for i in ids_propuestos if i not in actuales]
        self.repository.set_tracklist(self.set_actual.id, actuales + nuevos)
        return True

    def _track_id_seleccionado(self):
        fila = self.tabla_tracklist.currentRow()

        if fila < 0:
            return None

        item = self.tabla_tracklist.item(fila, COL_TL_PINCHADO)
        return None if item is None else item.data(Qt.UserRole)

    def quitar_track_seleccionado(self):
        track_id = self._track_id_seleccionado()

        if self.set_actual is None or track_id is None:
            QMessageBox.information(
                self, t('Nada seleccionado'), t('Selecciona un track de la tracklist.')
            )
            return

        self.repository.quitar_track_de_set(self.set_actual.id, track_id)
        self._cargar_tracklist()

    def _mover_track(self, desplazamiento):
        """
        Sube o baja el track seleccionado. El orden se guarda al
        momento: reordenar es parte de preparar el set, no algo que
        haya que acordarse de confirmar.
        """

        fila = self.tabla_tracklist.currentRow()

        if self.set_actual is None or fila < 0:
            return

        destino = fila + desplazamiento

        if destino < 0 or destino >= len(self.tracklist_actual):
            return

        ids = [st.track_id for st in self.tracklist_actual]
        ids[fila], ids[destino] = ids[destino], ids[fila]

        self.repository.set_tracklist(self.set_actual.id, ids)
        self._cargar_tracklist()

        self.tabla_tracklist.setCurrentCell(destino, COL_TL_PINCHADO)

    # ------------------------------------------------------------------
    # Estado de los controles
    # ------------------------------------------------------------------

    def _actualizar_habilitados(self):
        """
        Sin set seleccionado no se desactivan solo los botones, sino
        TAMBIEN la ficha y la tracklist.

        Si no, la ficha invita a escribir en un formulario que no tiene
        donde guardar: rellenas el bolo entero, pulsas un "Guardar"
        gris y no pasa nada ni se explica por que. Un formulario
        editable es una promesa de que lo escrito se puede guardar.
        """

        hay_set = self.set_actual is not None

        for boton in (
            self.boton_guardar, self.boton_modo, self.boton_eliminar,
            self.boton_proponer, self.boton_anadir_tracks,
            self.boton_quitar_track, self.boton_subir, self.boton_bajar,
        ):
            boton.setEnabled(hay_set)

        self.vistas.setEnabled(hay_set)
        self.grupo_tracklist.setEnabled(hay_set)

        if not hay_set:
            self.etiqueta_titulo.setText(
                t('Ningún set seleccionado — pulsa «＋ Nuevo set» para empezar')
            )
