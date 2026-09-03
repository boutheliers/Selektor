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
from gui.sets_tab import SetsTab
from gui.track_dialog import TrackDetailDialog
from gui.inicio_tab import InicioTab
from gui import acciones
from gui import theme
from config import APP_NAME
from core.user_config import get_discogs_token
from core.paths import get_icon_path
from core.tag_catalog import get_all_tags
from gui.token_dialog import ask_discogs_token_gui
from gui.autotag_dialog import PropuestaTagsDialog
from gui.incidencia_dialog import IncidenciaDialog
from gui.tutorial_overlay import TutorialOverlay
from core.tutorial import (
    pasos_de, esta_visto, reiniciar_tutorial,
    RECORRIDO_INICIO, RECORRIDO_BIBLIOTECA, RECORRIDO_SETS,
)
from core.autotag import proponer_tags, aplicar_propuestas
from core.spotify_auth import hacer_login_spotify, get_spotify_refresh_token
from PySide6.QtWidgets import QMessageBox

from core.i18n import t, idiomas_disponibles, get_idioma_guardado, set_idioma_guardado, activar_idioma

COLUMNAS = [
    ("⬇", "_check"),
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


def _es_descargable(track):
    """
    True si tiene sentido ofrecer el checkbox de descarga para este
    track: tiene URL de origen y todavia no se ha descargado. Son los
    mismos dos criterios que usa la consulta de pendientes en
    gui/acciones.py, para que lo que se puede marcar en la tabla y lo
    que la descarga acaba procesando no se contradigan nunca.
    """

    return bool(track.youtube_url) and not track.downloaded


class MainWindow(QMainWindow):

    def __init__(self, repository: TrackRepository):
        super().__init__()

        self.repository = repository
        self.todos_los_tracks = []
        self.tracks_mostrados = []

        # Tracks marcados con el checkbox para descargar. Se guardan
        # por id, no por numero de fila, para que la seleccion aguante
        # ordenar la tabla, filtrar por tags o recargar la biblioteca.
        # Es seleccion de sesion: no se persiste al cerrar la app.
        self.ids_seleccionados = set()

        # Bandera para ignorar la senal itemChanged mientras somos
        # nosotros los que estamos rellenando la tabla (si no, cada
        # repintado se interpretaria como si el usuario hubiera
        # marcado y desmarcado casillas).
        self._repintando = False

        self.setWindowTitle(APP_NAME)
        self.resize(1200, 700)

        central = QWidget()
        layout = QVBoxLayout(central)

        # --- Barra superior: busqueda + filtro de genero ---
        barra_superior = QHBoxLayout()

        self.campo_busqueda = QLineEdit()
        self.campo_busqueda.setPlaceholderText(t('Buscar por artista o título...'))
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

        etiqueta_tags = QLabel(t('Tags:'))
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

        self.boton_limpiar_tags = QPushButton(t('Limpiar tags'))
        self.boton_limpiar_tags.clicked.connect(self._limpiar_chips_tags)
        barra_chips.addWidget(self.boton_limpiar_tags)

        # Marcar/desmarcar en bloque. Van aqui, junto a los filtros,
        # porque "marcar visibles" trabaja precisamente sobre lo que
        # los filtros han dejado en pantalla.
        self.boton_marcar_visibles = QPushButton(t('☑ Marcar visibles'))
        self.boton_marcar_visibles.setToolTip(
            t('Marca para descargar todos los tracks descargables que hay ahora en la tabla (respeta la búsqueda y los filtros activos).')
        )
        self.boton_marcar_visibles.clicked.connect(self._marcar_visibles)
        barra_chips.addWidget(self.boton_marcar_visibles)

        self.boton_desmarcar_todo = QPushButton(t('☐ Desmarcar todo'))
        self.boton_desmarcar_todo.setToolTip(
            t('Quita todas las marcas, incluidas las de tracks que ahora mismo no se ven por culpa de un filtro.')
        )
        self.boton_desmarcar_todo.clicked.connect(self._desmarcar_todo)
        barra_chips.addWidget(self.boton_desmarcar_todo)

        layout.addLayout(barra_chips)

        # --- Barra de acciones ---
        barra_acciones = QHBoxLayout()

        self.boton_importar_youtube = QPushButton(t('📺 Importar YouTube'))
        self.boton_importar_youtube.clicked.connect(self.accion_importar_youtube)
        barra_acciones.addWidget(self.boton_importar_youtube)

        self.boton_importar_spotify = QPushButton(t('🎧 Importar Spotify'))
        self.boton_importar_spotify.clicked.connect(self.accion_importar_spotify)
        barra_acciones.addWidget(self.boton_importar_spotify)

        self.boton_importar_manual = QPushButton(t('📋 Pegar lista manual'))
        self.boton_importar_manual.clicked.connect(self.accion_importar_manual)
        barra_acciones.addWidget(self.boton_importar_manual)

        separador_acciones = QFrame()
        separador_acciones.setObjectName("separadorVertical")
        separador_acciones.setFrameShape(QFrame.VLine)
        separador_acciones.setFrameShadow(QFrame.Sunken)
        barra_acciones.addWidget(separador_acciones)

        self.boton_actualizar_biblioteca = QPushButton(t('🔄 Actualizar biblioteca'))
        self.boton_actualizar_biblioteca.setObjectName("botonPrincipal")
        self.boton_actualizar_biblioteca.setToolTip(
            t('Enriquece con Discogs y MusicBrainz todo lo que falte, en un solo paso (y opcionalmente descarga el audio pendiente al terminar).')
        )
        self.boton_actualizar_biblioteca.clicked.connect(self.accion_actualizar_biblioteca)
        barra_acciones.addWidget(self.boton_actualizar_biblioteca)

        self.boton_discogs = QPushButton(t('🗂️ Enriquecer (solo Discogs)'))
        self.boton_discogs.clicked.connect(self.accion_enriquecer_discogs)
        barra_acciones.addWidget(self.boton_discogs)

        self.boton_musicbrainz = QPushButton(t('🌐 Enriquecer (solo MusicBrainz)'))
        self.boton_musicbrainz.clicked.connect(self.accion_enriquecer_musicbrainz)
        barra_acciones.addWidget(self.boton_musicbrainz)

        self.boton_descargar = QPushButton(t('⬇️ Descargar pendientes'))
        self.boton_descargar.setToolTip(
            t('Descarga el audio. Si has marcado tracks con la casilla ⬇ de la tabla, baja solo esos; si no has marcado ninguno, baja todos los pendientes.')
        )
        self.boton_descargar.clicked.connect(self.accion_descargar)
        barra_acciones.addWidget(self.boton_descargar)

        self.boton_etiquetar_bpm = QPushButton(t('🏷️ Etiquetar por BPM'))
        self.boton_etiquetar_bpm.setToolTip(
            t('Propone etiquetas de energía y momento a partir del BPM de cada track. Se revisan antes de aplicarse, y no se toca lo que ya esté etiquetado.')
        )
        self.boton_etiquetar_bpm.clicked.connect(self.accion_etiquetar_por_bpm)
        barra_acciones.addWidget(self.boton_etiquetar_bpm)

        self.boton_exportar_excel = QPushButton(t('📊 Exportar a Excel'))
        self.boton_exportar_excel.clicked.connect(self.accion_exportar_excel)
        barra_acciones.addWidget(self.boton_exportar_excel)

        layout.addLayout(barra_acciones)

        self.botones_accion = [
            self.boton_importar_youtube, self.boton_importar_spotify,
            self.boton_importar_manual, self.boton_actualizar_biblioteca,
            self.boton_discogs, self.boton_musicbrainz, self.boton_descargar,
            self.boton_etiquetar_bpm, self.boton_exportar_excel,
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
        self.tabla.setHorizontalHeaderLabels([t(c[0]) for c in COLUMNAS])
        self.tabla.setSortingEnabled(True)
        self.tabla.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tabla.setSelectionBehavior(QTableWidget.SelectRows)
        self.tabla.setAlternatingRowColors(True)
        self.tabla.verticalHeader().setDefaultSectionSize(26)
        self.tabla.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.tabla.setToolTip(t('Doble clic en un track para ver y editar su ficha (valoración, favorito, tags y notas)'))
        self.tabla.cellDoubleClicked.connect(self.abrir_ficha_track)
        self.tabla.itemChanged.connect(self._on_item_cambiado)
        splitter.addWidget(self.tabla)

        self.panel_log = QPlainTextEdit()
        self.panel_log.setReadOnly(True)
        self.panel_log.setPlaceholderText(t('Aquí aparecerá el progreso de las acciones...'))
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
        pestañas.addTab(self.inicio_tab, t('🏠 Inicio'))

        pestañas.addTab(central, t('Biblioteca'))

        self.sets_tab = SetsTab(self.repository)
        pestañas.addTab(self.sets_tab, t('🎛 Sets'))

        self.wishlist_tab = WishlistTab(self.repository)
        pestañas.addTab(self.wishlist_tab, t('Wishlist'))

        self.setCentralWidget(pestañas)

        # Qué recorrido del tutorial corresponde a cada pestaña. El
        # índice es el orden en el que se añadieron arriba.
        self.pestañas = pestañas
        self.recorridos_por_pestaña = {
            0: RECORRIDO_INICIO,
            1: RECORRIDO_BIBLIOTECA,
            2: RECORRIDO_SETS,
        }
        self.tutorial_actual = None
        pestañas.currentChanged.connect(self._quizas_mostrar_tutorial)

        self._construir_menu()

        self.worker_actual = None

        self.cargar_datos()

    def _construir_menu(self):
        """
        Barra de menú. De momento solo Ayuda: el buzón necesita estar
        siempre a mano —también cuando lo que falla es la pestaña en la
        que estás— y una barra de acciones ya bastante llena no es el
        sitio.
        """

        menu_ayuda = self.menuBar().addMenu("Ayuda")

        accion_incidencia = menu_ayuda.addAction(t('✉ Reportar incidencia o sugerencia'))
        accion_incidencia.triggered.connect(self.accion_reportar_incidencia)

        accion_tutorial = menu_ayuda.addAction(t("🎓 Ver el tutorial otra vez"))
        accion_tutorial.triggered.connect(self.accion_repetir_tutorial)

        menu_ajustes = self.menuBar().addMenu(t("Ajustes"))
        accion_idioma = menu_ajustes.addAction(t("🌍 Idioma"))
        accion_idioma.triggered.connect(self.accion_cambiar_idioma)

    def _quizas_mostrar_tutorial(self, indice=None):
        """
        Arranca el recorrido de una pestaña la primera vez que se entra
        en ella. Cada pestaña explica lo suyo cuando hace falta, en vez
        de soltar veinte pasos seguidos al primer arranque.
        """

        if self.tutorial_actual is not None:
            return

        if indice is None:
            indice = self.pestañas.currentIndex()

        recorrido = self.recorridos_por_pestaña.get(indice)

        if recorrido is None or esta_visto(recorrido):
            return

        self.mostrar_tutorial(recorrido)

    def mostrar_tutorial(self, recorrido):
        """Lanza un recorrido, se haya visto ya o no."""

        if self.tutorial_actual is not None:
            return

        self.tutorial_actual = TutorialOverlay(
            self, recorrido, pasos_de(recorrido),
            al_terminar=self._al_terminar_tutorial,
        )
        self.tutorial_actual.show()
        self.tutorial_actual.setFocus()

    def _al_terminar_tutorial(self, recorrido):
        self.tutorial_actual = None

    def accion_repetir_tutorial(self):
        """
        Olvida lo visto y vuelve a empezar por la pestaña en la que
        estás. El resto se irán mostrando al entrar en ellas, igual que
        la primera vez.
        """

        reiniciar_tutorial()
        self._quizas_mostrar_tutorial()

    def accion_cambiar_idioma(self):
        """
        Elige el idioma de la interfaz. El cambio se aplica al reabrir la
        app, no al vuelo: retraducir en caliente obligaria a que cada
        pantalla supiera repintar sus textos, y la que se olvidara se
        quedaria en el idioma anterior sin que nadie se enterase.
        """

        idiomas = idiomas_disponibles()
        codigos = list(idiomas)
        nombres = [idiomas[c] for c in codigos]
        actual = get_idioma_guardado()

        nombre, aceptado = QInputDialog.getItem(
            self, t("Idioma"), t("Idioma de la interfaz:"),
            nombres, codigos.index(actual), False,
        )

        if not aceptado:
            return

        elegido = codigos[nombres.index(nombre)]

        if elegido == actual:
            return

        set_idioma_guardado(elegido)

        QMessageBox.information(
            self, t("Idioma"),
            t("El idioma se aplicará la próxima vez que abras Selektor."),
        )

    def accion_reportar_incidencia(self):
        IncidenciaDialog(parent=self).exec()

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
            QMessageBox.warning(self, t('Ocupado'), t('Ya hay una acción en curso. Espera a que termine.'))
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
        self.etiqueta_progreso.setText(
            t("{etiqueta} ({actual}/{total})", etiqueta=etiqueta, actual=actual, total=total)
        )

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
            QMessageBox.critical(self, t('Error'), mensaje)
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
        url, ok = QInputDialog.getText(self, t('Importar YouTube'), t('URL de la playlist:'))
        if ok and url.strip():
            self._lanzar_worker(acciones.importar_playlist_youtube, url.strip())

    def accion_importar_spotify(self):
        url, ok = QInputDialog.getText(self, t('Importar Spotify'), t('URL o ID de la playlist:'))
        if not (ok and url.strip()):
            return

        refresh_token = get_spotify_refresh_token()
        if not refresh_token:
            QMessageBox.information(
                self,
                t('Conectar con Spotify'),
                t('Se va a abrir tu navegador para iniciar sesion en Spotify y autorizar a Selektor a leer tus playlists.\n\nSolo hace falta la primera vez.'),
            )
            try:
                refresh_token = hacer_login_spotify()
            except Exception as e:
                QMessageBox.critical(self, t('Error de login'), str(e))
                return
            if not refresh_token:
                return

        self._lanzar_worker(acciones.importar_spotify, url.strip(), refresh_token)

    def accion_importar_manual(self):
        texto, ok = QInputDialog.getMultiLineText(
            self, t('Pegar lista manual'),
            t("Una línea por track, formato 'Artista - Título':")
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
        ids = self._ids_para_descargar()

        if ids:
            pregunta = (
                f"Vas a descargar los {len(ids)} tracks que has marcado.\n\n"
                "Puede tardar (descarga y analiza audio real, uno a uno). ¿Continuar?"
            )
        else:
            pregunta = (
                "No has marcado ningún track, así que se descargarán TODOS los pendientes.\n\n"
                "Esto puede tardar bastante (descarga y analiza audio real, uno a uno). ¿Continuar?"
            )

        respuesta = QMessageBox.question(self, t('Descargar pendientes'), pregunta)
        if respuesta == QMessageBox.Yes:
            self._lanzar_worker(acciones.descargar_pendientes, ids=ids, con_progreso=True)

    def accion_exportar_excel(self):
        self._lanzar_worker(acciones.exportar_biblioteca)

    def accion_etiquetar_por_bpm(self):
        """
        Propone tags de energía y momento a partir del BPM y los aplica
        tras la revisión del usuario.

        No va por el Worker a propósito: es cálculo en memoria sobre
        tracks ya cargados, sin red ni audio. Instantáneo, y lanzarlo en
        un hilo solo añadiría complicación.
        """

        propuestas = proponer_tags(self.todos_los_tracks)

        if not propuestas:
            QMessageBox.information(
                self, t('Etiquetar por BPM'),
                t('No hay nada que proponer.\n\nO tus tracks no tienen BPM todavía (se rellena al descargar el audio), o ya tienen decididas las etiquetas de energía y momento.'),
            )
            return

        dialogo = PropuestaTagsDialog(propuestas, parent=self)

        if not dialogo.exec():
            return

        aceptadas = dialogo.propuestas_aceptadas()
        tocados = aplicar_propuestas(self.repository, aceptadas)

        self.cargar_datos()

        QMessageBox.information(
            self, t('Etiquetar por BPM'),
            t("Etiquetados {n} tracks.", n=tocados),
        )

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

        ids = self._ids_para_descargar()

        if ids:
            texto_descarga = (
                f"¿Quieres también descargar el audio de los {len(ids)} tracks que has marcado? "
                "(puede tardar, descarga y analiza uno a uno)"
            )
        else:
            texto_descarga = (
                "¿Quieres también descargar el audio de TODOS los tracks pendientes al terminar? "
                "(puede tardar bastante, descarga y analiza uno a uno)"
            )

        respuesta = QMessageBox.question(
            self, t('Actualizar biblioteca'),
            "Se va a enriquecer con Discogs y MusicBrainz todo lo que falte.\n\n"
            + texto_descarga,
        )
        descargar = respuesta == QMessageBox.Yes

        self._lanzar_worker(
            acciones.actualizar_biblioteca, token,
            descargar=descargar, ids_descarga=ids, con_progreso=True,
        )

    def cargar_datos(self):
        """
        Carga todos los tracks desde el repositorio y rellena el
        combo de genero y la fila de chips de tags. No toca la tabla
        todavia (eso lo hace aplicar_filtros).
        """

        self.todos_los_tracks = self.repository.get_all_with_tags()

        # Depuramos la seleccion: un track que ya se ha descargado (o
        # que ha perdido la url) deja de tener sentido como marcado.
        # Asi, despues de una descarga, las casillas se limpian solas
        # en vez de quedarse marcando trabajo ya hecho.
        descargables = {
            t.id for t in self.todos_los_tracks
            if t.id is not None and _es_descargable(t)
        }
        self.ids_seleccionados &= descargables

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

        self._repintando = True
        self.tabla.setSortingEnabled(False)
        self.tabla.setRowCount(len(tracks))

        for fila, track in enumerate(tracks):
            for col, (_, atributo) in enumerate(COLUMNAS):

                if atributo == "_check":
                    self.tabla.setItem(fila, col, self._crear_item_check(track))
                    continue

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
                # Cada celda lleva el id de su track. Es lo que permite
                # saber a que track corresponde una fila aunque el
                # usuario haya reordenado la tabla (ver _track_de_fila).
                item.setData(Qt.UserRole, track.id)
                self.tabla.setItem(fila, col, item)

        self.tabla.setSortingEnabled(True)
        self._repintando = False

        self._actualizar_contador()

    # ------------------------------------------------------------------
    # Seleccion de tracks para descargar (columna de checkbox)
    # ------------------------------------------------------------------

    def _crear_item_check(self, track):
        """
        Celda de la columna ⬇ para un track. Lleva el id guardado en
        el propio item (Qt.UserRole) en vez de fiarse del numero de
        fila, que cambia en cuanto se ordena la tabla.

        Los tracks que ya estan descargados (o no tienen url) salen sin
        casilla: no hay nada que descargar en ellos, y ofrecer una
        casilla que no hace nada solo confunde.
        """

        item = QTableWidgetItem()
        item.setData(Qt.UserRole, track.id)

        if track.id is not None and _es_descargable(track):
            item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsUserCheckable)
            marcado = track.id in self.ids_seleccionados
            item.setCheckState(Qt.Checked if marcado else Qt.Unchecked)
            item.setToolTip(t('Marca este track para descargar solo lo seleccionado'))
        else:
            item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            item.setToolTip(t('Ya descargado o sin URL de origen: no hay nada que descargar'))

        return item

    def _on_item_cambiado(self, item):
        """
        El usuario ha marcado o desmarcado una casilla de la columna ⬇.
        Se ignora mientras estamos repintando la tabla nosotros mismos.
        """

        if self._repintando or item.column() != 0:
            return

        track_id = item.data(Qt.UserRole)
        if track_id is None:
            return

        if item.checkState() == Qt.Checked:
            self.ids_seleccionados.add(track_id)
        else:
            self.ids_seleccionados.discard(track_id)

        self._actualizar_contador()

    def _marcar_visibles(self):
        """
        Marca los tracks descargables que hay ahora mismo en la tabla.
        Trabaja sobre lo visible a proposito: si estas filtrando por
        'peak-time', marcas esos y no los 800 de la biblioteca entera.
        """

        for track in self.tracks_mostrados:
            if track.id is not None and _es_descargable(track):
                self.ids_seleccionados.add(track.id)

        self._pintar_tabla(self.tracks_mostrados)

    def _desmarcar_todo(self):
        """
        Quita todas las marcas, tambien las de tracks ocultos por un
        filtro: es la via de escape para volver a empezar de cero.
        """

        self.ids_seleccionados.clear()
        self._pintar_tabla(self.tracks_mostrados)

    def _actualizar_contador(self):
        texto = f"{len(self.tracks_mostrados)} de {len(self.todos_los_tracks)} tracks"
        if self.ids_seleccionados:
            texto += f"  ·  {len(self.ids_seleccionados)} marcados para descargar"
        self.etiqueta_contador.setText(texto)

    def _ids_para_descargar(self):
        """
        La seleccion actual como lista ordenada, o None si no hay nada
        marcado. None es justo lo que las acciones interpretan como
        "sin filtro: descarga todos los pendientes".
        """

        return sorted(self.ids_seleccionados) if self.ids_seleccionados else None

    def _track_de_fila(self, fila):
        """
        Track que ocupa una fila de la tabla, resuelto por el id que
        guarda la propia celda.

        No se puede usar tracks_mostrados[fila]: la tabla tiene el
        ordenado activado, asi que en cuanto el usuario pincha una
        cabecera para ordenar, el numero de fila y la posicion en la
        lista dejan de coincidir -- y se acabaria abriendo la ficha de
        un track distinto al que se hizo doble clic.
        """

        if fila < 0 or fila >= self.tabla.rowCount():
            return None

        item = self.tabla.item(fila, 0)
        if item is None:
            return None

        track_id = item.data(Qt.UserRole)
        if track_id is None:
            return None

        for track in self.tracks_mostrados:
            if track.id == track_id:
                return track

        return None

    def abrir_ficha_track(self, fila, columna):
        """
        Doble clic sobre una fila de la tabla: abre la ficha de ese
        track para editar valoracion, favorito, tags y notas. Si se
        guarda, se recarga la biblioteca para reflejar los cambios.
        """

        track = self._track_de_fila(fila)

        if track is None or track.id is None:
            return

        dialogo = TrackDetailDialog(track, self.repository, parent=self)
        if dialogo.exec():
            self.cargar_datos()


def lanzar_app():
    # Antes de construir ningún widget: los textos se leen al
    # crearlos, así que después ya sería tarde.
    activar_idioma()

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
