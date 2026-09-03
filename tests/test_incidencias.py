"""
Tests del buzón de incidencias: registro de errores, composición del
reporte y diálogo.
"""

import json
from unittest.mock import Mock, patch
from urllib.parse import unquote

import pytest
from PySide6.QtWidgets import QMessageBox

from core import errores
from core.errores import (
    registrar_error, ultimo_error, errores_recientes, limpiar_errores,
    describir_ultimo_error, MAXIMO_ERRORES,
)
from core.incidencias import (
    TIPO_INCIDENCIA, TIPO_SUGERENCIA, DESTINO_POR_DEFECTO,
    componer_asunto, componer_cuerpo, construir_mailto, preparar_reporte,
    guardar_copia, get_email_destino, set_email_destino, datos_del_sistema,
    MAXIMO_CUERPO,
)
from gui.incidencia_dialog import IncidenciaDialog


@pytest.fixture(autouse=True)
def sin_errores_previos():
    """Cada test arranca sin errores registrados de los anteriores."""
    limpiar_errores()
    yield
    limpiar_errores()


# ---------------------------------------------------------------------
# Registro de errores
# ---------------------------------------------------------------------

def test_sin_errores_no_hay_nada_que_describir():
    assert ultimo_error() is None
    assert describir_ultimo_error() == ""


def test_registrar_una_excepcion_guarda_tipo_mensaje_y_traza():
    try:
        raise ValueError("algo se rompió")
    except ValueError as e:
        registrar_error(e, contexto="descargar_pendientes")

    error = ultimo_error()

    assert error["mensaje"] == "ValueError: algo se rompió"
    assert error["contexto"] == "descargar_pendientes"
    assert "ValueError" in error["detalle"]
    assert error["momento"]


def test_registrar_un_texto_suelto_tambien_vale():
    registrar_error("no se pudo abrir el archivo")

    assert ultimo_error()["mensaje"] == "no se pudo abrir el archivo"
    assert ultimo_error()["detalle"] == ""


def test_solo_se_guardan_los_ultimos_errores():
    """
    Interesa lo que acaba de pasar, no el historial de la sesión entera.
    """
    for i in range(MAXIMO_ERRORES + 3):
        registrar_error(f"error {i}")

    recientes = errores_recientes()

    assert len(recientes) == MAXIMO_ERRORES
    assert recientes[0]["mensaje"] == f"error {MAXIMO_ERRORES + 2}"


def test_describir_el_ultimo_error_incluye_contexto_y_traza():
    try:
        raise RuntimeError("fallo de red")
    except RuntimeError as e:
        registrar_error(e, contexto="enriquecer_discogs")

    texto = describir_ultimo_error()

    assert "enriquecer_discogs" in texto
    assert "fallo de red" in texto
    assert "Traceback" in texto


def test_describir_sin_detalle_deja_solo_el_mensaje():
    try:
        raise RuntimeError("fallo de red")
    except RuntimeError as e:
        registrar_error(e)

    texto = describir_ultimo_error(con_detalle=False)

    assert "fallo de red" in texto
    assert "Traceback" not in texto


def test_el_worker_registra_el_error_que_captura(qapp, ejecutar_worker):
    """
    El Worker ya capturaba las excepciones para enseñarlas; ahora además
    las guarda para que el buzón pueda adjuntarlas.
    """
    from gui.worker import Worker

    def revienta():
        raise ValueError("fallo dentro del worker")

    estado = ejecutar_worker(Worker(revienta))

    assert estado["exito"] is False
    assert "fallo dentro del worker" in ultimo_error()["mensaje"]
    assert ultimo_error()["contexto"] == "revienta"


# ---------------------------------------------------------------------
# Dirección de destino
# ---------------------------------------------------------------------

def test_el_destino_por_defecto_es_el_del_autor(tmp_data_dir):
    assert get_email_destino() == DESTINO_POR_DEFECTO


def test_el_destino_se_puede_cambiar_y_se_recuerda(tmp_data_dir):
    set_email_destino("  otro@ejemplo.com  ")

    assert get_email_destino() == "otro@ejemplo.com"


# ---------------------------------------------------------------------
# Composición
# ---------------------------------------------------------------------

def test_el_asunto_lleva_app_version_y_tipo():
    asunto = componer_asunto(TIPO_INCIDENCIA, "La descarga falla")

    assert "Selektor" in asunto
    assert "Incidencia" in asunto
    assert "La descarga falla" in asunto


def test_el_asunto_de_una_sugerencia_lo_dice():
    assert "Sugerencia" in componer_asunto(TIPO_SUGERENCIA, "Modo oscuro")


def test_el_cuerpo_lleva_la_descripcion_y_los_datos_tecnicos():
    cuerpo = componer_cuerpo(TIPO_INCIDENCIA, "Título", "No baja nada")

    assert "No baja nada" in cuerpo
    assert "Datos técnicos" in cuerpo
    for valor in datos_del_sistema().values():
        assert valor in cuerpo


def test_el_cuerpo_adjunta_el_ultimo_error_si_lo_hay():
    registrar_error("boom", contexto="descargar")

    cuerpo = componer_cuerpo(TIPO_INCIDENCIA, "Título", "Descripción")

    assert "Último error registrado" in cuerpo
    assert "boom" in cuerpo


def test_el_cuerpo_puede_ir_sin_el_error():
    registrar_error("boom")

    cuerpo = componer_cuerpo(
        TIPO_INCIDENCIA, "Título", "Descripción", incluir_error=False
    )

    assert "boom" not in cuerpo


def test_sin_errores_el_cuerpo_no_menciona_ninguno():
    cuerpo = componer_cuerpo(TIPO_INCIDENCIA, "Título", "Descripción")

    assert "Último error registrado" not in cuerpo


# ---------------------------------------------------------------------
# mailto
# ---------------------------------------------------------------------

def test_el_mailto_escapa_acentos_saltos_y_ampersands():
    """
    Sin codificar, el cliente de correo corta el mensaje en el primer
    '&' y se pierde medio reporte.
    """
    enlace = construir_mailto(
        "a@b.com",
        "[Selektor] Incidencia: acción & efecto",
        "Línea uno\nLínea dos & tres",
    )

    assert enlace.startswith("mailto:a%40b.com?subject=")
    assert " " not in enlace
    # Y se puede recuperar tal cual estaba.
    cuerpo = unquote(enlace.split("&body=", 1)[1])
    assert cuerpo == "Línea uno\nLínea dos & tres"


def test_un_cuerpo_muy_largo_se_recorta_avisando():
    """
    Windows corta las URL largas. Mejor recortar y decirlo que enviar
    un mensaje truncado a medias sin avisar.
    """
    enlace = construir_mailto("a@b.com", "asunto", "x" * (MAXIMO_CUERPO + 500))

    cuerpo = unquote(enlace.split("&body=", 1)[1])
    assert len(cuerpo) < MAXIMO_CUERPO + 300
    assert "recortado" in cuerpo


# ---------------------------------------------------------------------
# Copia local
# ---------------------------------------------------------------------

def test_la_copia_local_guarda_todo_el_reporte(tmp_data_dir):
    ruta = guardar_copia(TIPO_INCIDENCIA, "Título", "Asunto", "Cuerpo entero")

    assert ruta.exists()

    contenido = json.loads(ruta.read_text(encoding="utf-8"))
    assert contenido["tipo"] == TIPO_INCIDENCIA
    assert contenido["cuerpo"] == "Cuerpo entero"


def test_preparar_reporte_devuelve_todo_lo_necesario(tmp_data_dir):
    reporte = preparar_reporte(TIPO_INCIDENCIA, "No baja", "Descripción larga")

    assert reporte["destino"] == DESTINO_POR_DEFECTO
    assert "No baja" in reporte["asunto"]
    assert reporte["mailto"].startswith("mailto:")
    assert "Descripción larga" in reporte["cuerpo"]


def test_la_copia_se_guarda_aunque_el_correo_no_llegue_a_abrirse(tmp_data_dir):
    """
    Es la red de seguridad del buzón: la copia se escribe antes de
    intentar abrir nada.
    """
    reporte = preparar_reporte(TIPO_SUGERENCIA, "Idea", "Una idea")

    from pathlib import Path
    assert Path(reporte["copia"]).exists()


def test_un_reporte_sin_titulo_es_un_error(tmp_data_dir):
    with pytest.raises(ValueError):
        preparar_reporte(TIPO_INCIDENCIA, "   ", "Descripción")


def test_un_tipo_invalido_es_un_error(tmp_data_dir):
    with pytest.raises(ValueError):
        preparar_reporte("queja", "Título", "Descripción")


# ---------------------------------------------------------------------
# Diálogo
# ---------------------------------------------------------------------

def test_construir_el_dialogo_no_lanza_excepciones_en_los_slots(qapp, tmp_data_dir, capsys):
    """
    Qt se traga las excepciones que ocurren dentro de un slot: las
    imprime en la consola y sigue como si nada. Eso significa que un
    diálogo puede "abrirse bien" en un test y estar reventando por
    dentro en cada arranque.

    Aquí se mira la salida de error directamente. Sin esto pasó
    exactamente eso: conectar las señales según se construía cada campo
    hacía que `setChecked(False)` actualizara una vista previa que aún
    no existía.
    """
    capsys.readouterr()

    IncidenciaDialog()

    salida = capsys.readouterr()
    assert "Traceback" not in salida.err, salida.err
    assert "AttributeError" not in salida.err, salida.err


def test_construir_el_dialogo_con_un_error_registrado_tampoco_falla(qapp, tmp_data_dir, capsys):
    """El otro camino: con la casilla del error activa."""
    registrar_error("boom", contexto="descargar")
    capsys.readouterr()

    IncidenciaDialog()

    assert "Traceback" not in capsys.readouterr().err


def test_el_dialogo_ensena_lo_que_se_va_a_enviar(qapp, tmp_data_dir):
    """
    Adjuntar datos técnicos a espaldas del usuario sería una forma
    barata de perder su confianza.
    """
    dialogo = IncidenciaDialog()

    dialogo.campo_titulo.setText("La descarga falla")
    dialogo.campo_descripcion.setPlainText("No baja nada")

    previa = dialogo.vista_previa.toPlainText()
    assert "La descarga falla" in previa
    assert "No baja nada" in previa
    assert "Datos técnicos" in previa


def test_la_casilla_del_error_se_apaga_si_no_ha_fallado_nada(qapp, tmp_data_dir):
    dialogo = IncidenciaDialog()

    assert dialogo.check_incluir_error.isEnabled() is False
    assert dialogo.check_incluir_error.isChecked() is False


def test_la_casilla_del_error_se_activa_si_algo_fallo(qapp, tmp_data_dir):
    registrar_error("boom", contexto="descargar")

    dialogo = IncidenciaDialog()

    assert dialogo.check_incluir_error.isEnabled() is True
    assert "boom" in dialogo.vista_previa.toPlainText()


def test_enviar_sin_titulo_avisa_y_no_prepara_nada(qapp, tmp_data_dir):
    dialogo = IncidenciaDialog()
    dialogo.campo_descripcion.setPlainText("Algo")

    with patch("gui.incidencia_dialog.QMessageBox.warning") as warning_mock:
        dialogo.enviar()

    warning_mock.assert_called_once()
    assert dialogo.resultado is None


def test_enviar_abre_el_correo_y_guarda_copia(qapp, tmp_data_dir):
    dialogo = IncidenciaDialog()
    dialogo.campo_titulo.setText("La descarga falla")
    dialogo.campo_descripcion.setPlainText("No baja nada")

    with patch("gui.incidencia_dialog.QDesktopServices.openUrl",
               return_value=True) as abrir_mock, \
         patch("gui.incidencia_dialog.QMessageBox.information") as info_mock:
        dialogo.enviar()

    abrir_mock.assert_called_once()
    url = abrir_mock.call_args[0][0].toString()
    assert url.startswith("mailto:")

    info_mock.assert_called_once()

    from pathlib import Path
    assert Path(dialogo.resultado["copia"]).exists()


def test_si_el_correo_no_abre_se_avisa_de_donde_esta_la_copia(qapp, tmp_data_dir):
    """
    El precio de usar mailto es depender de que haya cliente de correo.
    Cuando no lo hay, lo escrito no puede perderse en silencio.
    """
    dialogo = IncidenciaDialog()
    dialogo.campo_titulo.setText("Algo")

    with patch("gui.incidencia_dialog.QDesktopServices.openUrl", return_value=False), \
         patch("gui.incidencia_dialog.QMessageBox.warning") as warning_mock:
        dialogo.enviar()

    mensaje = warning_mock.call_args[0][2]
    assert dialogo.resultado["copia"] in mensaje

    from pathlib import Path
    assert Path(dialogo.resultado["copia"]).exists()


def test_enviar_recuerda_la_direccion_de_destino(qapp, tmp_data_dir):
    dialogo = IncidenciaDialog()
    dialogo.campo_titulo.setText("Algo")
    dialogo.campo_destino.setText("nuevo@destino.com")

    with patch("gui.incidencia_dialog.QDesktopServices.openUrl", return_value=True), \
         patch("gui.incidencia_dialog.QMessageBox.information"):
        dialogo.enviar()

    assert get_email_destino() == "nuevo@destino.com"
