import sys
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLineEdit, QTableWidget, QTableWidgetItem, QLabel, QComboBox,
    QPushButton, QHeaderView, QPlainTextEdit, QInputDialog, QMessageBox,
    QSplitter, QTabWidget, QScrollArea, QProgressBar, QFrame,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon

from database.repository import TrackRepository
from gui.worker import Worker
from gui.wishlist_tab import WishlistTab
from gui.track_dialog import TrackDetailDialog
from gui.inicio_tab import InicioTab
from gui import acciones
from gui import theme
from config import APP_NAME
from core.user_config import get_discogs_token
from core.paths import get_icon_path
from core.tag_catalog import get_all_tags
from gui.token_dialog import ask_discogs_token_gui
from core.spotify_auth import hacer_login_spotify, get_spotify_refresh_token
from PySide6.QtWidgets import QMessageBox

COLUMNAS = [
    ("★", "_rating"),
    ("❤", "_favorite"),
    ("Artista", "artist"),
    ("Tema", "title"),
    ("Versión", "version"),
    ("Álbum", "album"),
    ("Género", "genre"),
    ("Estilo", "style"),
    ("Label", "label"),
    ("Año", "year"),
    ("BPM", "bpm"),
    ("Key", "key"),
    ("Tags", "_tags"),
    ("Estado", "_estado"),
]


def _estado_track(track):
    """
    Estado derivado del track (no se guarda en la BD, se calcula al
    vuelo a partir de lo que ya hay): da una idea rapida de en que
    punto del flujo importar -> enriquecer -> descargar esta cada
    track, sin tener que abrir su ficha ni mirar varias columnas.
    """

    if track.downloaded:
        return "Descargado"
    if track.label:
        return "Enriquecido"
    return "Pendiente"


class MainWindow(QMainWindow):

    def __init__(self, repository: TrackRepository):
        super().__init__()

        self.repository = repository
        self.todos_los_tracks = []
        self.tracks_mostrados = []

        self.setWindowTitle(APP_NAME)
        self.resize(1200, 700)

        central = QWidget()
        layout = QVBoxLayout(central)

        # --- Barra superior: busqueda + filtro de genero ---
        barra_superior = QHBoxLayout()

        self.campo_busqueda = QLineEdit()
        self.campo_busqueda.setPlaceholderText("Buscar por artista o título...")
        self.campo_busqueda.textChanged.connect(self.aplicar_filtros)
        barra_superior.addWidget(self.campo_busqueda, stretch=3)

        self.filtro_genero = QComboBox()
        self.filtro_genero.currentIndexChanged.connect(self.aplicar_filtros)
        barra_superior.addWidget(self.filtro_genero, stretch=1)

        layout.addLayout(barra_superior)

        # --- Fila de chips de tags: pulsar uno o varios filtra la
        # biblioteca a los tracks que tengan TODOS los seleccionados
        # (asi se pueden combinar, ej. "Warm Up" + "Hipnótico") ---
        barra_chips = QHBoxLayout()

        etiqueta_tags = QLabel("Tags:")
        barra_chips.addWidget(etiqueta_tags)

        self.chips_tags = {}
        self.contenedor_chips = QWidget()
        self.layout_chips = QHBoxLayout(self.contenedor_chips)
        self.layout_chips.setContentsMargins(0, 0, 0, 0)
        self.layout_chips.addStretch()

        scroll_chips = QScrollArea()
        scroll_chips.setWidgetResizable(True)
        scroll_chips.setWidget(self.contenedor_chips)
        scroll_chips.setFixedHeight(44)
        scroll_chips.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll_chips.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        barra_chips.addWidget(scroll_chips, stretch=1)

        self.boton_limpiar_tags = QPushButton("Limpiar tags")
        self.boton_limpiar_tags.clicked.connect(self._limpiar_chips_tags)
        barra_chips.addWidget(self.boton_limpiar_tags)

        layout.addLayout(barra_chips)

        # --- Barra de acciones ---
        barra_acciones = QHBoxLayout()

        self.boton_importar_youtube = QPushButton("📺 Importar YouTube")
        self.boton_importar_youtube.clicked.connect(self.accion_importar_youtube)
        barra_acciones.addWidget(self.boton_importar_youtube)

        self.boton_importar_spotify = QPushButton("🎧 Importar Spotify")
        self.boton_importar_spotify.clicked.connect(self.accion_importar_spotify)
        barra_acciones.addWidget(self.boton_importar_spotify)

        self.boton_importar_manual = QPushButton("📋 Pegar lista manual")
        self.boton_importar_manual.clicked.connect(self.accion_importar_manual)
        barra_acciones.addWidget(self.boton_importar_manual)

        separador_acciones = QFrame()
        separador_acciones.setObjectName("separadorVertical")
        separador_acciones.setFrameShape(QFrame.VLine)
        separador_acciones.setFrameShadow(QFrame.Sunken)
        barra_acciones.addWidget(separador_acciones)

        self.boton_actualizar_biblioteca = QPushButton("🔄 Actualizar biblioteca")
        self.boton_actualizar_biblioteca.setObjectName("botonPrincipal")
        self.boton_actualizar_biblioteca.setToolTip(
            "Enriquece con Discogs y MusicBrainz todo lo que falte, en un solo paso "
            "(y opcionalmente descarga el audio pendiente al terminar)."
        )
        self.boton_actualizar_biblioteca.clicked.connect(self.accion_actualizar_biblioteca)
        barra_acciones.addWidget(self.boton_actualizar_biblioteca)

        self.boton_discogs = QPushButton("🗂️ Enriquecer (solo Discogs)")
        self.boton_discogs.clicked.connect(self.accion_enriquecer_discogs)
        barra_acciones.addWidget(self.boton_discogs)

        self.boton_musicbrainz = QPushButton("🌐 Enriquecer (solo MusicBrainz)")
        self.boton_musicbrainz.clicked.connect(self.accion_enriquecer_musicbrainz)
        barra_acciones.addWidget(self.boton_musicbrainz)

        self.boton_descargar = QPushButton("⬇️ Descargar pendientes")
        self.boton_descargar.clicked.connect(self.accion_descargar)
        barra_acciones.addWidget(self.boton_descargar)

        self.boton_exportar_excel = QPushButton("📊 Exportar a Excel")
        self.boton_exportar_excel.clicked.connect(self.accion_exportar_excel)
        barra_acciones.addWidget(self.boton_exportar_excel)

        layout.addLayout(barra_acciones)

        self.botones_accion = [
            self.boton_importar_youtube, self.boton_importar_spotify,
            self.boton_importar_manual, self.boton_actualizar_biblioteca,
            self.boton_discogs, self.boton_musicbrainz, self.boton_descargar,
            self.boton_exportar_excel,
        ]

        # --- Barra de progreso: oculta hasta que una accion la
        # necesite (importar/exportar siguen usando solo el log) ---
        barra_progreso = QHBoxLayout()

        self.etiqueta_progreso = QLabel()
        barra_progreso.addWidget(self.etiqueta_progreso, stretch=1)

        self.barra_progreso = QProgressBar()
        self.barra_progreso.setFixedWidth(300)
        barra_progreso.addWidget(self.barra_progreso)

        layout.addLayout(barra_progreso)

        self.etiqueta_progreso.hide()
        self.barra_progreso.hide()

        # --- Tabla + log, en un splitter vertical (el log ocupa poco
        # por defecto, pero se puede arrastrar para verlo mas grande) ---
        splitter = QSplitter(Qt.Vertical)

        self.tabla = QTableWidget()
        self.tabla.setColumnCount(len(COLUMNAS))
        self.tabla.setHorizontalHeaderLabels([c[0] for c in COLUMNAS])
        self.tabla.setSortingEnabled(True)
        self.tabla.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tabla.setSelectionBehavior(QTableWidget.SelectRows)
        self.tabla.setAlternatingRowColors(True)
        self.tabla.verticalHeader().setDefaultSectionSize(26)
        self.tabla.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.tabla.setToolTip("Doble clic en un track para ver y editar su ficha (valoración, favorito, tags y notas)")
        self.tabla.cellDoubleClicked.connect(self.abrir_ficha_track)
        splitter.addWidget(self.tabla)

        self.panel_log = QPlainTextEdit()
        self.panel_log.setReadOnly(True)
        self.panel_log.setPlaceholderText("Aquí aparecerá el progreso de las acciones...")
        splitter.addWidget(self.panel_log)

        splitter.setStretchFactor(0, 4)
        splitter.setStretchFactor(1, 1)

        layout.addWidget(splitter)

        # --- Barra de estado ---
        self.etiqueta_contador = QLabel()
        layout.addWidget(self.etiqueta_contador)

        # --- Pestañas: Inicio (estadísticas) + Biblioteca + Wishlist ---
        pestañas = QTabWidget()

        self.inicio_tab = InicioTab()
        pestañas.addTab(self.inicio_tab, "🏠 Inicio")

        pestañas.addTab(central, "Biblioteca")

        self.wishlist_tab = WishlistTab(self.repository)
        pestañas.addTab(self.wishlist_tab, "Wishlist")

        self.setCentralWidget(pestañas)

        self.worker_actual = None

        self.cargar_datos()

    # ------------------------------------------------------------------
    # Infraestructura comun para lanzar acciones en segundo plano
    # ------------------------------------------------------------------

    def _lanzar_worker(self, funcion, *args, con_progreso=False, **kwargs):
        """
        Lanza 'funcion' en un hilo aparte, desactivando los botones
        de accion mientras corre (solo puede haber uno a la vez) y
        volcando su salida al panel de log en vivo.

        Si con_progreso=True, 'funcion' debe aceptar una kwarg
        'on_progreso(actual, total, etiqueta)' -- se le inyecta una
        que emite la senal 'progreso' del Worker, y aqui se muestra
        una barra de progreso real en vez de solo el log.
        """

        if self.worker_actual is not None:
            QMessageBox.warning(self, "Ocupado", "Ya hay una acción en curso. Espera a que termine.")
            return

        self.panel_log.clear()

        for boton in self.botones_accion:
            boton.setEnabled(False)

        self._resultado_worker = (True, "", None)

        self.worker_actual = Worker(funcion, *args, **kwargs)

        if con_progreso:
            self.worker_actual.kwargs["on_progreso"] = self.worker_actual.progreso.emit
            self.worker_actual.progreso.connect(self._actualizar_progreso)
            self.barra_progreso.setValue(0)
            self.etiqueta_progreso.show()
            self.barra_progreso.show()

        self.worker_actual.linea_log.connect(self.panel_log.appendPlainText)
        self.worker_actual.terminado.connect(self._guardar_resultado_worker)
        # 'finished' es la senal propia de QThread: solo se dispara
        # cuando el hilo ha terminado DE VERDAD. Limpiar la referencia
        # antes (ej. en la senal 'terminado', que se emite justo antes
        # de que run() retorne) puede destruir el QThread mientras el
        # hilo de verdad todavia se esta cerrando.
        self.worker_actual.finished.connect(self._on_worker_finished)
        self.worker_actual.start()

    def _actualizar_progreso(self, actual, total, etiqueta):
        self.barra_progreso.setMaximum(max(total, 1))
        self.barra_progreso.setValue(actual)
        self.etiqueta_progreso.setText(f"{etiqueta} ({actual}/{total})")

    def _guardar_resultado_worker(self, exito, mensaje, resultado):
        self._resultado_worker = (exito, mensaje, resultado)

    def _on_worker_finished(self):
        exito, mensaje, resultado = self._resultado_worker

        for boton in self.botones_accion:
            boton.setEnabled(True)

        self.etiqueta_progreso.hide()
        self.barra_progreso.hide()

        self.worker_actual = None

        if not exito:
            QMessageBox.critical(self, "Error", mensaje)
        elif isinstance(resultado, dict):
            QMessageBox.information(self, resultado.get("tipo", "Completado"), self._formatear_resumen(resultado))

        self.cargar_datos()

    @staticmethod
    def _formatear_resumen(resultado: dict) -> str:
        """
        Convierte el dict de resumen que devuelven las acciones de
        gui/acciones.py en un texto legible para el mensaje final,
        sin tener que escribir un formateador distinto por accion.
        """

        lineas = [
            f"{clave}: {valor}"
            for clave, valor in resultado.items()
            if clave != "tipo"
        ]
        return "\n".join(lineas) if lineas else "Completado."

    # ------------------------------------------------------------------
    # Acciones (cada una pide lo minimo necesario y lanza el worker)
    # ------------------------------------------------------------------

    def accion_importar_youtube(self):
        url, ok = QInputDialog.getText(self, "Importar YouTube", "URL de la playlist:")
        if ok and url.strip():
            self._lanzar_worker(acciones.importar_playlist_youtube, url.strip())

    def accion_importar_spotify(self):
        url, ok = QInputDialog.getText(self, "Importar Spotify", "URL o ID de la playlist:")
        if not (ok and url.strip()):
            return

        refresh_token = get_spotify_refresh_token()
        if not refresh_token:
            QMessageBox.information(
                self,
                "Conectar con Spotify",
                "Se va a abrir tu navegador para iniciar sesion en Spotify "
                "y autorizar a Selektor a leer tus playlists.\n\n"
                "Solo hace falta la primera vez.",
            )
            try:
                refresh_token = hacer_login_spotify()
            except Exception as e:
                QMessageBox.critical(self, "Error de login", str(e))
                return
            if not refresh_token:
                return

        self._lanzar_worker(acciones.importar_spotify, url.strip(), refresh_token)

    def accion_importar_manual(self):
        texto, ok = QInputDialog.getMultiLineText(
            self, "Pegar lista manual",
            "Una línea por track, formato 'Artista - Título':"
        )
        if ok and texto.strip():
            self._lanzar_worker(acciones.importar_manual, texto)

    def accion_enriquecer_discogs(self):
        token = get_discogs_token(asker=ask_discogs_token_gui)
        if not token:
            return
        self._lanzar_worker(acciones.enriquecer_discogs, token, con_progreso=True)

    def accion_enriquecer_musicbrainz(self):
        self._lanzar_worker(acciones.enriquecer_musicbrainz, con_progreso=True)

    def accion_descargar(self):
        respuesta = QMessageBox.question(
            self, "Descargar pendientes",
            "Esto puede tardar bastante (descarga y analiza audio real, uno a uno). ¿Continuar?"
        )
        if respuesta == QMessageBox.Yes:
            self._lanzar_worker(acciones.descargar_pendientes, con_progreso=True)

    def accion_exportar_excel(self):
        self._lanzar_worker(acciones.exportar_biblioteca)

    def accion_actualizar_biblioteca(self):
        """
        Flujo unificado: enriquece con Discogs y luego con MusicBrainz
        todo lo que siga sin datos, y pregunta si tambien se quiere
        descargar el audio pendiente al terminar -- en vez de tener
        que lanzar 2 o 3 botones sueltos a mano y encadenarlos uno a
        uno esperando a que acabe cada uno.
        """

        token = get_discogs_token(asker=ask_discogs_token_gui)
        if not token:
            return

        respuesta = QMessageBox.question(
            self, "Actualizar biblioteca",
            "Se va a enriquecer con Discogs y MusicBrainz todo lo que falte.\n\n"
            "¿Quieres también descargar el audio de los tracks pendientes al terminar? "
            "(puede tardar bastante, descarga y analiza uno a uno)",
        )
        descargar = respuesta == QMessageBox.Yes

        self._lanzar_worker(
            acciones.actualizar_biblioteca, token, descargar=descargar, con_progreso=True
        )

    def cargar_datos(self):
        """
        Carga todos los tracks desde el repositorio y rellena el
        combo de genero y la fila de chips de tags. No toca la tabla
        todavia (eso lo hace aplicar_filtros).
        """

        self.todos_los_tracks = self.repository.get_all_with_tags()

        generos = sorted({t.genre for t in self.todos_los_tracks if t.genre})
        self.filtro_genero.blockSignals(True)
        self.filtro_genero.clear()
        self.filtro_genero.addItem("Todos los géneros")
        self.filtro_genero.addItems(generos)
        self.filtro_genero.blockSignals(False)

        self._construir_chips_tags()

        self.aplicar_filtros()

        self.inicio_tab.actualizar(self.todos_los_tracks)

    def _construir_chips_tags(self):
        """
        Reconstruye la fila de chips de tags: el catalogo predefinido
        (core/tag_catalog.py) siempre esta disponible para filtrar,
        aunque todavia ningun track lo tenga, mas cualquier tag
        personalizado que ya se haya usado en algun track. Conserva
        que chips estaban marcados antes de reconstruir, para no
        perder el filtro activo al recargar tras una accion.
        """

        marcados_antes = {nombre for nombre, boton in self.chips_tags.items() if boton.isChecked()}

        for boton in self.chips_tags.values():
            boton.deleteLater()
        self.chips_tags = {}

        nombres_catalogo = {tag.name for tag in get_all_tags()}
        nombres_uso = {tag for t in self.todos_los_tracks for tag in t.tags}
        nombres = sorted(nombres_catalogo | nombres_uso)

        # El stretch final (ultimo item del layout) se mantiene: los
        # chips se insertan siempre justo antes.
        posicion = self.layout_chips.count() - 1

        for nombre in nombres:
            chip = QPushButton(nombre)
            chip.setCheckable(True)
            chip.setChecked(nombre in marcados_antes)
            chip.setStyleSheet("""
                QPushButton { border: 1px solid palette(mid); border-radius: 12px; padding: 3px 12px; }
                QPushButton:checked { background-color: palette(highlight); color: palette(highlighted-text); }
            """)
            chip.toggled.connect(self.aplicar_filtros)
            self.chips_tags[nombre] = chip
            self.layout_chips.insertWidget(posicion, chip)
            posicion += 1

    def _limpiar_chips_tags(self):
        for boton in self.chips_tags.values():
            boton.setChecked(False)

    def aplicar_filtros(self):
        """
        Filtra self.todos_los_tracks segun el texto de busqueda, el
        genero elegido y los chips de tags marcados (un track debe
        tener TODOS los tags seleccionados, no solo alguno), y
        repinta la tabla con el resultado.
        """

        texto = self.campo_busqueda.text().strip().lower()
        genero_sel = self.filtro_genero.currentText()
        tags_activos = {nombre for nombre, boton in self.chips_tags.items() if boton.isChecked()}

        resultado = []

        for track in self.todos_los_tracks:

            if texto:
                objetivo = f"{track.artist} {track.title}".lower()
                if texto not in objetivo:
                    continue

            if genero_sel and genero_sel != "Todos los géneros":
                if track.genre != genero_sel:
                    continue

            if tags_activos and not tags_activos.issubset(set(track.tags)):
                continue

            resultado.append(track)

        self._pintar_tabla(resultado)

    def _pintar_tabla(self, tracks):

        self.tracks_mostrados = tracks

        self.tabla.setSortingEnabled(False)
        self.tabla.setRowCount(len(tracks))

        for fila, track in enumerate(tracks):
            for col, (_, atributo) in enumerate(COLUMNAS):

                if atributo == "_tags":
                    valor = ", ".join(track.tags)
                elif atributo == "_downloaded":
                    valor = "Sí" if track.downloaded else "No"
                elif atributo == "_rating":
                    valor = "★" * track.rating if track.rating else ""
                elif atributo == "_favorite":
                    valor = "❤" if track.favorite else ""
                elif atributo == "_estado":
                    valor = _estado_track(track)
                else:
                    valor = getattr(track, atributo, "")
                    if valor is None:
                        valor = ""

                item = QTableWidgetItem(str(valor))
                self.tabla.setItem(fila, col, item)

        self.tabla.setSortingEnabled(True)
        self.etiqueta_contador.setText(f"{len(tracks)} de {len(self.todos_los_tracks)} tracks")

    def abrir_ficha_track(self, fila, columna):
        """
        Doble clic sobre una fila de la tabla: abre la ficha de ese
        track para editar valoracion, favorito, tags y notas. Si se
        guarda, se recarga la biblioteca para reflejar los cambios.
        """

        if fila < 0 or fila >= len(self.tracks_mostrados):
            return

        track = self.tracks_mostrados[fila]

        if track.id is None:
            return

        dialogo = TrackDetailDialog(track, self.repository, parent=self)
        if dialogo.exec():
            self.cargar_datos()


def lanzar_app():
    repo = TrackRepository()
    repo.initialize()
    repo.save_tags(get_all_tags())

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setPalette(theme.construir_paleta())
    app.setStyleSheet(theme.HOJA_DE_ESTILOS)

    icono_path = get_icon_path()
    if icono_path.exists():
        icono = QIcon(str(icono_path))
        app.setWindowIcon(icono)

    ventana = MainWindow(repo)
    if icono_path.exists():
        ventana.setWindowIcon(icono)
    ventana.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    lanzar_app()
