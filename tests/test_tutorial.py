"""
Tests del tutorial guiado.

El más valioso es `test_todos_los_pasos_apuntan_a_un_widget_real`: los
pasos señalan widgets por su nombre en texto, así que renombrar un botón
dejaría el paso apuntando al vacío sin que nada se quejara.
"""

from unittest.mock import patch

import pytest

from core import tutorial
from core.tutorial import (
    RECORRIDOS, RECORRIDO_INICIO, RECORRIDO_BIBLIOTECA, RECORRIDO_SETS,
    pasos_de, esta_visto, marcar_visto, recorridos_vistos, reiniciar_tutorial,
)
from gui.main_window import MainWindow
from gui.tutorial_overlay import TutorialOverlay


# ---------------------------------------------------------------------
# Definición de los recorridos
# ---------------------------------------------------------------------

@pytest.mark.parametrize("recorrido", RECORRIDOS)
def test_cada_recorrido_tiene_pasos_con_texto(recorrido):
    pasos = pasos_de(recorrido)

    assert pasos
    for paso in pasos:
        assert paso.titulo.strip()
        assert paso.texto.strip()


def test_un_recorrido_desconocido_es_un_error():
    with pytest.raises(ValueError):
        pasos_de("inventado")


def test_todos_los_pasos_apuntan_a_un_widget_real(qapp, repo):
    """
    Los pasos identifican su objetivo por una ruta en texto
    ("sets_tab.boton_nuevo"). Si algún día se renombra un botón, el paso
    se quedaría señalando al vacío y nadie se enteraría hasta abrir el
    tutorial. Esto lo caza al instante.
    """
    ventana = MainWindow(repo)

    rotos = []

    for recorrido in RECORRIDOS:
        for paso in pasos_de(recorrido):
            if not paso.objetivo:
                continue

            objeto = ventana
            for parte in paso.objetivo.split("."):
                objeto = getattr(objeto, parte, None)
                if objeto is None:
                    rotos.append(f"{recorrido}: {paso.objetivo}")
                    break

    assert not rotos, f"pasos que apuntan a widgets inexistentes: {rotos}"


# ---------------------------------------------------------------------
# Qué se ha visto
# ---------------------------------------------------------------------

def test_al_principio_no_se_ha_visto_nada(tmp_data_dir):
    assert recorridos_vistos() == set()
    assert esta_visto(RECORRIDO_BIBLIOTECA) is False


def test_marcar_visto_se_recuerda(tmp_data_dir):
    marcar_visto(RECORRIDO_BIBLIOTECA)

    assert esta_visto(RECORRIDO_BIBLIOTECA) is True
    assert esta_visto(RECORRIDO_SETS) is False


def test_reiniciar_olvida_lo_visto(tmp_data_dir):
    marcar_visto(RECORRIDO_BIBLIOTECA)
    marcar_visto(RECORRIDO_SETS)

    reiniciar_tutorial()

    assert recorridos_vistos() == set()


def test_una_configuracion_corrupta_no_revienta(tmp_data_dir, monkeypatch):
    monkeypatch.setattr(
        tutorial, "load_user_config", lambda: {"tutoriales_vistos": "no es una lista"}
    )

    assert recorridos_vistos() == set()


# ---------------------------------------------------------------------
# La capa
# ---------------------------------------------------------------------

@pytest.fixture
def overlay(qapp, repo, tmp_data_dir):
    ventana = MainWindow(repo)
    capa = TutorialOverlay(
        ventana, RECORRIDO_BIBLIOTECA, pasos_de(RECORRIDO_BIBLIOTECA)
    )
    return ventana, capa


def test_la_capa_empieza_por_el_primer_paso(overlay):
    _, capa = overlay

    assert capa.indice == 0
    assert capa.etiqueta_titulo.text() == pasos_de(RECORRIDO_BIBLIOTECA)[0].titulo
    assert capa.boton_anterior.isEnabled() is False
    assert "1 de" in capa.etiqueta_progreso.text()


def test_avanzar_y_retroceder(overlay):
    _, capa = overlay

    capa.siguiente()
    assert capa.indice == 1
    assert capa.boton_anterior.isEnabled() is True

    capa.anterior()
    assert capa.indice == 0


def test_no_se_puede_retroceder_antes_del_primero(overlay):
    _, capa = overlay

    capa.anterior()

    assert capa.indice == 0


def test_el_ultimo_paso_cambia_el_boton(overlay):
    _, capa = overlay

    capa.mostrar_paso(len(capa.pasos) - 1)

    assert capa.boton_siguiente.text() != "Siguiente"


def test_terminar_marca_el_recorrido_como_visto(overlay):
    _, capa = overlay

    capa.mostrar_paso(len(capa.pasos) - 1)
    capa.siguiente()

    assert esta_visto(RECORRIDO_BIBLIOTECA) is True


def test_saltar_tambien_cuenta_como_visto(overlay):
    """
    Saltar es una respuesta válida —"ya sé cómo va esto"— y volver a
    sacarlo en el siguiente arranque sería no haber escuchado.
    """
    _, capa = overlay

    capa.saltar()

    assert esta_visto(RECORRIDO_BIBLIOTECA) is True


def test_la_capa_resalta_el_widget_del_paso(overlay):
    ventana, capa = overlay

    objetivo = capa.widget_objetivo()

    assert objetivo is ventana.boton_importar_youtube


def test_un_objetivo_inexistente_no_rompe_el_paso(overlay):
    """
    Si algún día se renombra un botón, el paso debe enseñarse centrado en
    vez de tumbar la app.
    """
    from core.tutorial import Paso

    _, capa = overlay
    capa.pasos = [Paso("no_existe_este_boton", "Título", "Texto")]
    capa.mostrar_paso(0)

    assert capa.widget_objetivo() is None
    assert capa.rect_objetivo() is None


def test_un_paso_sin_objetivo_sale_centrado(qapp, repo, tmp_data_dir):
    ventana = MainWindow(repo)
    capa = TutorialOverlay(ventana, RECORRIDO_INICIO, pasos_de(RECORRIDO_INICIO))

    # El primero de Inicio es la bienvenida, sin objetivo.
    assert capa.paso_actual.objetivo is None
    assert capa.rect_objetivo() is None


# ---------------------------------------------------------------------
# Enganche con la ventana
# ---------------------------------------------------------------------

def test_la_pestaña_arranca_su_tutorial_la_primera_vez(qapp, repo, tmp_data_dir):
    ventana = MainWindow(repo)

    ventana._quizas_mostrar_tutorial(1)  # Biblioteca

    assert ventana.tutorial_actual is not None
    assert ventana.tutorial_actual.recorrido == RECORRIDO_BIBLIOTECA


def test_un_tutorial_ya_visto_no_vuelve_a_salir(qapp, repo, tmp_data_dir):
    marcar_visto(RECORRIDO_BIBLIOTECA)

    ventana = MainWindow(repo)
    ventana._quizas_mostrar_tutorial(1)

    assert ventana.tutorial_actual is None


def test_no_se_solapan_dos_tutoriales(qapp, repo, tmp_data_dir):
    """
    Cambiar de pestaña con un recorrido abierto no puede abrir otro
    encima.
    """
    ventana = MainWindow(repo)
    ventana._quizas_mostrar_tutorial(1)
    primero = ventana.tutorial_actual

    ventana._quizas_mostrar_tutorial(2)

    assert ventana.tutorial_actual is primero


def test_al_terminar_se_libera_para_el_siguiente(qapp, repo, tmp_data_dir):
    ventana = MainWindow(repo)
    ventana._quizas_mostrar_tutorial(1)

    ventana.tutorial_actual.saltar()

    assert ventana.tutorial_actual is None

    ventana._quizas_mostrar_tutorial(2)
    assert ventana.tutorial_actual.recorrido == RECORRIDO_SETS


def test_repetir_el_tutorial_lo_reinicia_y_lo_lanza(qapp, repo, tmp_data_dir):
    for recorrido in RECORRIDOS:
        marcar_visto(recorrido)

    ventana = MainWindow(repo)
    ventana.pestañas.setCurrentIndex(1)
    ventana.tutorial_actual = None

    ventana.accion_repetir_tutorial()

    assert recorridos_vistos() == set() or ventana.tutorial_actual is not None
    assert ventana.tutorial_actual is not None
