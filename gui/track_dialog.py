from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QCheckBox, QPlainTextEdit, QLineEdit, QGroupBox, QDialogButtonBox,
    QScrollArea, QWidget, QFrame,
)
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices

from core.tag_catalog import get_all_tags

from core.i18n import t

MAX_RATING = 5
COLUMNAS_TAGS = 3

# Orden preferido de categorias del catalogo; cualquier categoria que
# no aparezca aqui (o los tags sueltos que el usuario ha escrito a
# mano y no estan en el catalogo) se muestra al final, en "otros".
ORDEN_CATEGORIAS = ["mood", "energy", "moment", "atmosphere"]

NOMBRES_CATEGORIAS = {
    "mood": "Mood",
    "energy": "Energía",
    "moment": "Momento del set",
    "atmosphere": "Atmósfera",
    "otros": "Otros",
    "custom": "Otros",
}


class _SelectorEstrellas(QWidget):
    """
    Selector de valoracion de 1 a MAX_RATING estrellas, mas un boton
    para quitar la valoracion. Cada estrella es un boton normal (no
    checkable): al pulsar la estrella N se marca rating=N y se
    repintan todas segun corresponda, en vez de manejar el estado de
    cada boton por separado.
    """

    def __init__(self, valor_inicial=None, parent=None):
        super().__init__(parent)

        self.valor = valor_inicial

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.botones = []
        for i in range(1, MAX_RATING + 1):
            boton = QPushButton()
            boton.setFixedWidth(28)
            boton.setFlat(True)
            boton.clicked.connect(lambda checked=False, n=i: self._elegir(n))
            layout.addWidget(boton)
            self.botones.append(boton)

        self.boton_quitar = QPushButton(t('Quitar valoración'))
        self.boton_quitar.setFlat(True)
        self.boton_quitar.clicked.connect(lambda: self._elegir(None))
        layout.addWidget(self.boton_quitar)
        layout.addStretch()

        self._repintar()

    def _elegir(self, n):
        self.valor = n
        self._repintar()

    def _repintar(self):
        for i, boton in enumerate(self.botones, start=1):
            lleno = self.valor is not None and i <= self.valor
            boton.setText("★" if lleno else "☆")

    def valor_actual(self):
        return self.valor


class TrackDetailDialog(QDialog):
    """
    Ficha de un track: muestra los metadatos (de solo lectura, vienen
    de YouTube/Spotify/Discogs/MusicBrainz) y permite editar lo que
    es decision personal del usuario: valoracion, favorito, notas y
    tags. Al pulsar "Guardar" se persiste todo de una vez.
    """

    def __init__(self, track, repository, parent=None):
        super().__init__(parent)

        self.track = track
        self.repository = repository

        self.setWindowTitle(track.display_name() or "Track")
        self.resize(560, 640)

        layout = QVBoxLayout(self)

        layout.addLayout(self._construir_cabecera())
        layout.addWidget(self._separador())
        layout.addWidget(self._construir_grupo_valoracion())
        layout.addWidget(self._construir_grupo_tags())
        layout.addWidget(self._construir_grupo_notas())

        botones = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        botones.button(QDialogButtonBox.Save).setText(t('Guardar'))
        botones.button(QDialogButtonBox.Cancel).setText(t('Cancelar'))
        botones.accepted.connect(self._guardar)
        botones.rejected.connect(self.reject)
        layout.addWidget(botones)

    # ------------------------------------------------------------------
    # Construccion de la interfaz
    # ------------------------------------------------------------------

    def _separador(self):
        linea = QFrame()
        linea.setFrameShape(QFrame.HLine)
        linea.setFrameShadow(QFrame.Sunken)
        return linea

    def _construir_cabecera(self):
        t = self.track
        layout = QVBoxLayout()

        titulo = QLabel(t.display_name() or "(sin título)")
        titulo.setStyleSheet("font-size: 16px; font-weight: bold;")
        titulo.setWordWrap(True)
        layout.addWidget(titulo)

        linea1 = " · ".join(v for v in [t.album, t.label, str(t.year or "") , t.country] if v)
        if linea1:
            layout.addWidget(QLabel(linea1))

        linea2_partes = []
        if t.genre:
            linea2_partes.append(t.genre)
        if t.style:
            linea2_partes.append(t.style)
        if t.bpm:
            linea2_partes.append(f"{t.bpm} BPM")
        if t.key:
            linea2_partes.append(t.key)
        linea2 = " · ".join(linea2_partes)
        if linea2:
            etiqueta2 = QLabel(linea2)
            etiqueta2.setStyleSheet("color: palette(mid);")
            layout.addWidget(etiqueta2)

        estado_partes = []
        if t.source:
            estado_partes.append(f"Origen: {t.source}")
        estado_partes.append("Descargado" if t.downloaded else "No descargado")
        etiqueta3 = QLabel(" · ".join(estado_partes))
        etiqueta3.setStyleSheet("color: palette(mid); font-size: 11px;")
        layout.addWidget(etiqueta3)

        if t.youtube_url:
            enlace = QLabel(f'<a href="{t.youtube_url}">Abrir en YouTube</a>')
            enlace.setOpenExternalLinks(False)
            enlace.linkActivated.connect(lambda url: QDesktopServices.openUrl(QUrl(url)))
            layout.addWidget(enlace)

        return layout

    def _construir_grupo_valoracion(self):
        grupo = QGroupBox(t('Valoración'))
        layout = QVBoxLayout(grupo)

        self.selector_estrellas = _SelectorEstrellas(self.track.rating)
        layout.addWidget(self.selector_estrellas)

        self.check_favorito = QCheckBox(t('❤ Favorito'))
        self.check_favorito.setChecked(bool(self.track.favorite))
        layout.addWidget(self.check_favorito)

        return grupo

    def _construir_grupo_tags(self):
        grupo = QGroupBox(t('Tags'))
        layout_grupo = QVBoxLayout(grupo)

        self.checks_tags = {}

        tags_actuales = set(self.track.tags)
        catalogo = get_all_tags()

        categorias = {}
        for tag in catalogo:
            categorias.setdefault(tag.category or "otros", []).append(tag.name)

        personalizados = sorted(tags_actuales - {t.name for t in catalogo})
        if personalizados:
            categorias.setdefault("custom", []).extend(personalizados)

        orden = [c for c in ORDEN_CATEGORIAS if c in categorias]
        orden += [c for c in categorias if c not in orden]

        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setMaximumHeight(220)
        contenido = QWidget()
        layout_contenido = QVBoxLayout(contenido)

        for categoria in orden:
            nombres = sorted(categorias[categoria])
            if not nombres:
                continue

            etiqueta_categoria = QLabel(NOMBRES_CATEGORIAS.get(categoria, categoria.title()))
            etiqueta_categoria.setStyleSheet("font-weight: bold; margin-top: 4px;")
            layout_contenido.addWidget(etiqueta_categoria)

            rejilla = QGridLayout()
            for i, nombre in enumerate(nombres):
                check = QCheckBox(nombre)
                check.setChecked(nombre in tags_actuales)
                self.checks_tags[nombre] = check
                rejilla.addWidget(check, i // COLUMNAS_TAGS, i % COLUMNAS_TAGS)
            layout_contenido.addLayout(rejilla)

        layout_contenido.addStretch()
        area.setWidget(contenido)
        layout_grupo.addWidget(area)

        fila_nuevo = QHBoxLayout()
        self.campo_tag_nuevo = QLineEdit()
        self.campo_tag_nuevo.setPlaceholderText(t('Nuevo tag personalizado...'))
        self.campo_tag_nuevo.returnPressed.connect(self._anadir_tag_personalizado)
        fila_nuevo.addWidget(self.campo_tag_nuevo)

        boton_anadir = QPushButton(t('Añadir tag'))
        boton_anadir.clicked.connect(self._anadir_tag_personalizado)
        fila_nuevo.addWidget(boton_anadir)

        layout_grupo.addLayout(fila_nuevo)

        self._layout_tags_contenido = layout_contenido

        return grupo

    def _anadir_tag_personalizado(self):
        nombre = self.campo_tag_nuevo.text().strip()
        self.campo_tag_nuevo.clear()

        if not nombre or nombre in self.checks_tags:
            if nombre in self.checks_tags:
                self.checks_tags[nombre].setChecked(True)
            return

        etiqueta_categoria = QLabel(NOMBRES_CATEGORIAS["custom"])
        etiqueta_categoria.setStyleSheet("font-weight: bold; margin-top: 4px;")

        check = QCheckBox(nombre)
        check.setChecked(True)
        self.checks_tags[nombre] = check

        # Se anade al final del todo, en su propia fila: sencillo y
        # evita tener que recalcular la rejilla de una categoria ya
        # construida.
        fila = QHBoxLayout()
        fila.addWidget(check)
        fila.addStretch()

        indice_stretch = self._layout_tags_contenido.count() - 1
        self._layout_tags_contenido.insertLayout(indice_stretch, fila)

    def _construir_grupo_notas(self):
        grupo = QGroupBox(t('Notas'))
        layout = QVBoxLayout(grupo)

        self.campo_notas = QPlainTextEdit()
        self.campo_notas.setPlainText(self.track.notes or "")
        self.campo_notas.setPlaceholderText(
            t("Ej: 'Perfecto para abrir una sesión. Funciona genial después de...'")
        )
        layout.addWidget(self.campo_notas)

        return grupo

    # ------------------------------------------------------------------
    # Guardado
    # ------------------------------------------------------------------

    def _guardar(self):
        rating = self.selector_estrellas.valor_actual()
        favorite = self.check_favorito.isChecked()
        notes = self.campo_notas.toPlainText()

        self.repository.guardar_ficha(
            self.track.id, rating=rating, favorite=favorite, notes=notes
        )

        tags_marcados = [nombre for nombre, check in self.checks_tags.items() if check.isChecked()]
        self.repository.set_tags_for_track(self.track.id, tags_marcados)

        self.accept()
