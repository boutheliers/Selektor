"""
Formulario del buzón de incidencias y sugerencias.

Enseña exactamente lo que se va a enviar antes de enviarlo. Adjuntar
datos técnicos a espaldas del usuario sería una forma barata de perder
su confianza, y aquí no hace falta: lo que se manda cabe en una caja de
texto.
"""

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QLineEdit,
    QPlainTextEdit, QComboBox, QCheckBox, QPushButton, QMessageBox,
    QDialogButtonBox, QGroupBox,
)

from core.incidencias import (
    TIPOS, TIPO_INCIDENCIA, preparar_reporte,
    get_email_destino, set_email_destino,
)
from core.errores import describir_ultimo_error

from core.i18n import t

ETIQUETAS_TIPO = {
    "incidencia": "Incidencia (algo no funciona)",
    "sugerencia": "Sugerencia (algo podría ser mejor)",
    # Se traducen al construirlas, no aquí: este diccionario se evalúa
    # al importar el módulo, antes de que el idioma esté activo.
}


class IncidenciaDialog(QDialog):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setWindowTitle(t('Reportar incidencia o sugerencia'))
        self.resize(680, 620)

        self.resultado = None

        layout = QVBoxLayout(self)

        formulario = QFormLayout()

        self.combo_tipo = QComboBox()
        for tipo in TIPOS:
            self.combo_tipo.addItem(t(ETIQUETAS_TIPO[tipo]), tipo)
        formulario.addRow(t('Tipo:'), self.combo_tipo)

        self.campo_titulo = QLineEdit()
        self.campo_titulo.setPlaceholderText(t('Resume en una línea qué pasa'))
        formulario.addRow(t('Título:'), self.campo_titulo)

        self.campo_descripcion = QPlainTextEdit()
        self.campo_descripcion.setPlaceholderText(
            t('Qué hacías, qué esperabas que pasara y qué pasó en su lugar.')
        )
        self.campo_descripcion.setFixedHeight(120)
        formulario.addRow(t('Descripción:'), self.campo_descripcion)

        self.campo_destino = QLineEdit(get_email_destino())
        self.campo_destino.setToolTip(t('A dónde se envía el reporte. Se recuerda.'))
        formulario.addRow(t('Enviar a:'), self.campo_destino)

        layout.addLayout(formulario)

        self.check_incluir_error = QCheckBox(
            t('Adjuntar el último error registrado')
        )
        self.check_incluir_error.setChecked(True)

        hay_error = bool(describir_ultimo_error())
        self.check_incluir_error.setEnabled(hay_error)
        if not hay_error:
            self.check_incluir_error.setChecked(False)
            self.check_incluir_error.setText(
                t('Adjuntar el último error registrado (no ha fallado nada en esta sesión)')
            )
        layout.addWidget(self.check_incluir_error)

        # --- Vista previa ---
        grupo = QGroupBox(t('Esto es lo que se va a enviar'))
        layout_previa = QVBoxLayout(grupo)

        self.vista_previa = QPlainTextEdit()
        self.vista_previa.setReadOnly(True)
        layout_previa.addWidget(self.vista_previa)

        layout.addWidget(grupo)

        self.etiqueta_aviso = QLabel()
        self.etiqueta_aviso.setWordWrap(True)
        layout.addWidget(self.etiqueta_aviso)

        botones = QDialogButtonBox(QDialogButtonBox.Cancel)
        self.boton_enviar = QPushButton(t('✉ Abrir mi correo'))
        self.boton_enviar.setObjectName("botonPrincipal")
        self.boton_enviar.clicked.connect(self.enviar)
        botones.addButton(self.boton_enviar, QDialogButtonBox.AcceptRole)
        botones.rejected.connect(self.reject)
        layout.addWidget(botones)

        # Las señales se conectan AL FINAL, con todos los widgets ya
        # creados. Antes se conectaban según se construía cada campo, y
        # `setChecked(False)` sobre la casilla del error disparaba la
        # actualización de una vista previa que todavía no existía. Qt
        # se traga las excepciones de los slots —las imprime en la
        # consola y sigue—, así que el diálogo se abría "bien" y los
        # tests pasaban mientras la app escupía un AttributeError.
        self.combo_tipo.currentIndexChanged.connect(self._actualizar_vista_previa)
        self.campo_titulo.textChanged.connect(self._actualizar_vista_previa)
        self.campo_descripcion.textChanged.connect(self._actualizar_vista_previa)
        self.check_incluir_error.stateChanged.connect(self._actualizar_vista_previa)

        self._actualizar_vista_previa()

    def _datos(self):
        return (
            self.combo_tipo.currentData(),
            self.campo_titulo.text(),
            self.campo_descripcion.toPlainText(),
        )

    def _actualizar_vista_previa(self, *_):
        from core.incidencias import componer_asunto, componer_cuerpo

        tipo, titulo, descripcion = self._datos()

        asunto = componer_asunto(tipo, titulo or "(sin título)")
        cuerpo = componer_cuerpo(
            tipo, titulo, descripcion,
            incluir_error=self.check_incluir_error.isChecked(),
        )

        self.vista_previa.setPlainText(
            t("Asunto: {asunto}", asunto=asunto) + f"\n\n{cuerpo}"
        )

    def enviar(self):
        """
        Prepara el reporte, guarda la copia local y abre el cliente de
        correo. La copia se guarda antes de abrir nada: si el correo
        falla, lo escrito no se pierde.
        """

        tipo, titulo, descripcion = self._datos()

        if not titulo.strip():
            QMessageBox.warning(
                self, t('Falta el título'),
                t('Escribe al menos un título que resuma qué pasa.'),
            )
            return

        set_email_destino(self.campo_destino.text())

        try:
            self.resultado = preparar_reporte(
                tipo, titulo, descripcion,
                destino=self.campo_destino.text(),
                incluir_error=self.check_incluir_error.isChecked(),
            )
        except ValueError as e:
            QMessageBox.warning(self, t('No se pudo preparar el reporte'), str(e))
            return

        abierto = QDesktopServices.openUrl(QUrl(self.resultado["mailto"]))

        if abierto:
            QMessageBox.information(
                self, t('Correo preparado'),
                t("Se ha abierto tu cliente de correo con el mensaje listo.\n\n"
                  "Revísalo y pulsa enviar.\n\nCopia guardada en:\n{copia}",
                  copia=self.resultado["copia"]),
            )
        else:
            QMessageBox.warning(
                self, t('No se pudo abrir el correo'),
                t("No he podido abrir tu cliente de correo, pero el reporte "
                  "está guardado y no se ha perdido:\n\n{copia}\n\n"
                  "Puedes adjuntar ese archivo a un correo escrito a mano.",
                  copia=self.resultado["copia"]),
            )

        self.accept()
