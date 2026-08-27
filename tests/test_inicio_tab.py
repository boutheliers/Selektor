"""
Tests para gui.inicio_tab.InicioTab.

Usa los fixtures compartidos `make_track` y `qapp` (InicioTab no toca
la base de datos: recibe la lista de tracks ya cargada).
"""

from gui.inicio_tab import InicioTab


def test_actualizar_rellena_las_tarjetas_de_estadisticas(qapp, make_track):
    tracks = [
        make_track(label="Algun Label", youtube_url="https://youtube.com/watch?v=a", downloaded=True, favorite=True),
        make_track(label="", youtube_url="https://youtube.com/watch?v=b", downloaded=False, favorite=False),
        make_track(label="Otro Label", youtube_url="https://youtube.com/watch?v=c", downloaded=False, favorite=True),
        make_track(label="", youtube_url="", downloaded=False, favorite=False),
    ]

    tab = InicioTab()
    tab.actualizar(tracks)

    assert tab.tarjeta_total.etiqueta_numero.text() == "4"
    # pendientes de enriquecer: sin label, sin importar lo demas -> 2
    assert tab.tarjeta_pendientes_enriquecer.etiqueta_numero.text() == "2"
    # pendientes de descargar: youtube_url presente Y downloaded=False -> b y c
    assert tab.tarjeta_pendientes_descargar.etiqueta_numero.text() == "2"
    # favoritos -> primero y tercero
    assert tab.tarjeta_favoritos.etiqueta_numero.text() == "2"


def test_pendientes_enriquecer_ignora_estado_de_descarga_y_favorito(qapp, make_track):
    tracks = [
        make_track(label="", downloaded=True, favorite=True),
        make_track(label="Con Label", downloaded=True, favorite=True),
    ]

    tab = InicioTab()
    tab.actualizar(tracks)

    assert tab.tarjeta_pendientes_enriquecer.etiqueta_numero.text() == "1"


def test_ultimos_anadidos_muestra_maximo_8_en_orden_inverso(qapp, make_track):
    tracks = [make_track(album="") for _ in range(10)]

    tab = InicioTab()
    tab.actualizar(tracks)

    assert len(tab._filas_ultimos) == InicioTab.MAX_ULTIMOS_MOSTRADOS
    assert len(tab._filas_ultimos) == 8

    # El primero mostrado debe ser el ultimo de la lista de entrada
    # (el mas reciente), y asi sucesivamente en orden inverso, hasta
    # cubrir los ultimos 8 (indices 9..2 de la lista original).
    esperados = list(reversed(tracks[-8:]))
    for fila, track_esperado in zip(tab._filas_ultimos, esperados):
        assert track_esperado.display_name() in fila.text()

    # El track mas antiguo (indice 0) y el segundo (indice 1) no
    # deberian aparecer en absoluto.
    textos = [fila.text() for fila in tab._filas_ultimos]
    assert not any(tracks[0].display_name() in texto for texto in textos)
    assert not any(tracks[1].display_name() in texto for texto in textos)


def test_ultimos_anadidos_incluye_album_cuando_existe(qapp, make_track):
    track = make_track(album="Mi Album")

    tab = InicioTab()
    tab.actualizar([track])

    assert len(tab._filas_ultimos) == 1
    texto = tab._filas_ultimos[0].text()
    assert track.display_name() in texto
    assert "Mi Album" in texto


def test_lista_vacia_deja_visible_la_etiqueta_de_vacio(qapp, make_track):
    tab = InicioTab()
    tab.actualizar([])
    tab.show()
    qapp.processEvents()

    # actualizar() controla la visibilidad de etiqueta_vacio con
    # setVisible(not ultimos); con lista vacia, ultimos tambien esta
    # vacio, asi que debe quedar visible.
    assert tab.etiqueta_vacio.isHidden() is False
    assert len(tab._filas_ultimos) == 0


def test_lista_no_vacia_oculta_la_etiqueta_de_vacio(qapp, make_track):
    tab = InicioTab()
    tab.actualizar([make_track()])
    tab.show()
    qapp.processEvents()

    assert tab.etiqueta_vacio.isHidden() is True
