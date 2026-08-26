import sys
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLineEdit, QTableWidget, QTableWidgetItem, QLabel, QComboBox,
    QPushButton, QHeaderView, QPlainTextEdit, QInputDialog, QMessageBox,
    QSplitter, QTabWidget,
)
from PySide6.QtCore import Qt

from database.repository import TrackRepository
from gui.worker import Worker
from gui.wishlist_tab import WishlistTab
from gui import acciones
from config import APP_NAME
from core.user_config import get_discogs_token
from gui.token_dialog import ask_discogs_token_gui
from core.spotify_auth import hacer_login_spotify, get_spotify_refresh_token
from PySide6.QtWidgets import QMessageBox

COLUMNAS = [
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
    ("Descargado", "_downloaded"),
]


class MainWindow(QMainWindow):

    def __init__(self, repository: TrackRepository):
        super().__init__()

        self.repository = repository
        self.todos_los_tracks = []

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

        self.filtro_tag = QComboBox()
        self.filtro_tag.currentIndexChanged.connect(self.aplicar_filtros)
        barra_superior.addWidget(self.filtro_tag, stretch=1)

        layout.addLayout(barra_superior)

        # --- Barra de acciones ---
        barra_acciones = QHBoxLayout()

        self.boton_importar_youtube = QPushButton("Importar YouTube")
        self.boton_importar_youtube.clicked.connect(self.accion_importar_youtube)
        barra_acciones.addWidget(self.boton_importar_youtube)

        self.boton_importar_spotify = QPushButton("Importar Spotify")
        self.boton_importar_spotify.clicked.connect(self.accion_importar_spotify)
        barra_acciones.addWidget(self.boton_importar_spotify)

        self.boton_importar_manual = QPushButton("Pegar lista manual")
        self.boton_importar_manual.clicked.connect(self.accion_importar_manual)
        barra_acciones.addWidget(self.boton_importar_manual)

        self.boton_discogs = QPushButton("Enriquecer (Discogs)")
        self.boton_discogs.clicked.connect(self.accion_enriquecer_discogs)
        barra_acciones.addWidget(self.boton_discogs)

        self.boton_musicbrainz = QPushButton("Enriquecer (MusicBrainz)")
        self.boton_musicbrainz.clicked.connect(self.accion_enriquecer_musicbrainz)
        barra_acciones.addWidget(self.boton_musicbrainz)

        self.boton_descargar = QPushButton("Descargar pendientes")
        self.boton_descargar.clicked.connect(self.accion_descargar)
        barra_acciones.addWidget(self.boton_descargar)

        self.boton_exportar_excel = QPushButton("Exportar a Excel")
        self.boton_exportar_excel.clicked.connect(self.accion_exportar_excel)
        barra_acciones.addWidget(self.boton_exportar_excel)

        layout.addLayout(barra_acciones)

        self.botones_accion = [
            self.boton_importar_youtube, self.boton_importar_spotify,
            self.boton_importar_manual, self.boton_discogs,
            self.boton_musicbrainz, self.boton_descargar,
            self.boton_exportar_excel,
        ]

        # --- Tabla + log, en un splitter vertical (el log ocupa poco
        # por defecto, pero se puede arrastrar para verlo mas grande) ---
        splitter = QSplitter(Qt.Vertical)

        self.tabla = QTableWidget()
        self.tabla.setColumnCount(len(COLUMNAS))
        self.tabla.setHorizontalHeaderLabels([c[0] for c in COLUMNAS])
        self.tabla.setSortingEnabled(True)
        self.tabla.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tabla.setSelectionBehavior(QTableWidget.SelectRows)
        self.tabla.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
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

        # --- Pestañas: Biblioteca (todo lo de arriba) + Wishlist ---
        pestañas = QTabWidget()
        pestañas.addTab(central, "Biblioteca")

        self.wishlist_tab = WishlistTab(self.repository)
        pestañas.addTab(self.wishlist_tab, "Wishlist")

        self.setCentralWidget(pestañas)

        self.worker_actual = None

        self.cargar_datos()

    # ------------------------------------------------------------------
    # Infraestructura comun para lanzar acciones en segundo plano
    # ------------------------------------------------------------------

    def _lanzar_worker(self, funcion, *args, **kwargs):
        """
        Lanza 'funcion' en un hilo aparte, desactivando los botones
        de accion mientras corre (solo puede haber uno a la vez) y
        volcando su salida al panel de log en vivo.
        """

        if self.worker_actual is not None:
            QMessageBox.warning(self, "Ocupado", "Ya hay una acción en curso. Espera a que termine.")
            return

        self.panel_log.clear()

        for boton in self.botones_accion:
            boton.setEnabled(False)

        self._resultado_worker = (True, "")

        self.worker_actual = Worker(funcion, *args, **kwargs)
        self.worker_actual.linea_log.connect(self.panel_log.appendPlainText)
        self.worker_actual.terminado.connect(self._guardar_resultado_worker)
        # 'finished' es la senal propia de QThread: solo se dispara
        # cuando el hilo ha terminado DE VERDAD. Limpiar la referencia
        # antes (ej. en la senal 'terminado', que se emite justo antes
        # de que run() retorne) puede destruir el QThread mientras el
        # hilo de verdad todavia se esta cerrando.
        self.worker_actual.finished.connect(self._on_worker_finished)
        self.worker_actual.start()

    def _guardar_resultado_worker(self, exito, mensaje):
        self._resultado_worker = (exito, mensaje)

    def _on_worker_finished(self):
        exito, mensaje = self._resultado_worker

        for boton in self.botones_accion:
            boton.setEnabled(True)

        self.worker_actual = None

        if not exito:
            QMessageBox.critical(self, "Error", mensaje)

        self.cargar_datos()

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
        self._lanzar_worker(acciones.enriquecer_discogs, token)

    def accion_enriquecer_musicbrainz(self):
        self._lanzar_worker(acciones.enriquecer_musicbrainz)

    def accion_descargar(self):
        respuesta = QMessageBox.question(
            self, "Descargar pendientes",
            "Esto puede tardar bastante (descarga y analiza audio real, uno a uno). ¿Continuar?"
        )
        if respuesta == QMessageBox.Yes:
            self._lanzar_worker(acciones.descargar_pendientes)

    def accion_exportar_excel(self):
        self._lanzar_worker(acciones.exportar_biblioteca)

    def cargar_datos(self):
        """
        Carga todos los tracks desde el repositorio y rellena los
        combos de filtro. No toca la tabla todavia (eso lo hace
        aplicar_filtros).
        """

        self.todos_los_tracks = self.repository.get_all_with_tags()

        generos = sorted({t.genre for t in self.todos_los_tracks if t.genre})
        self.filtro_genero.blockSignals(True)
        self.filtro_genero.clear()
        self.filtro_genero.addItem("Todos los géneros")
        self.filtro_genero.addItems(generos)
        self.filtro_genero.blockSignals(False)

        tags = sorted({tag for t in self.todos_los_tracks for tag in t.tags})
        self.filtro_tag.blockSignals(True)
        self.filtro_tag.clear()
        self.filtro_tag.addItem("Todos los tags")
        self.filtro_tag.addItems(tags)
        self.filtro_tag.blockSignals(False)

        self.aplicar_filtros()

    def aplicar_filtros(self):
        """
        Filtra self.todos_los_tracks segun el texto de busqueda y
        los combos seleccionados, y repinta la tabla con el resultado.
        """

        texto = self.campo_busqueda.text().strip().lower()
        genero_sel = self.filtro_genero.currentText()
        tag_sel = self.filtro_tag.currentText()

        resultado = []

        for track in self.todos_los_tracks:

            if texto:
                objetivo = f"{track.artist} {track.title}".lower()
                if texto not in objetivo:
                    continue

            if genero_sel and genero_sel != "Todos los géneros":
                if track.genre != genero_sel:
                    continue

            if tag_sel and tag_sel != "Todos los tags":
                if tag_sel not in track.tags:
                    continue

            resultado.append(track)

        self._pintar_tabla(resultado)

    def _pintar_tabla(self, tracks):

        self.tabla.setSortingEnabled(False)
        self.tabla.setRowCount(len(tracks))

        for fila, track in enumerate(tracks):
            for col, (_, atributo) in enumerate(COLUMNAS):

                if atributo == "_tags":
                    valor = ", ".join(track.tags)
                elif atributo == "_downloaded":
                    valor = "Sí" if track.downloaded else "No"
                else:
                    valor = getattr(track, atributo, "")
                    if valor is None:
                        valor = ""

                item = QTableWidgetItem(str(valor))
                self.tabla.setItem(fila, col, item)

        self.tabla.setSortingEnabled(True)
        self.etiqueta_contador.setText(f"{len(tracks)} de {len(self.todos_los_tracks)} tracks")


def lanzar_app():
    repo = TrackRepository()
    repo.initialize()

    app = QApplication(sys.argv)
    ventana = MainWindow(repo)
    ventana.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    lanzar_app()
