"""
Configuración compartida para toda la batería de tests de Selektor.

Aislamiento de datos
--------------------
Ningún test debe tocar la base de datos ni la configuración reales del
usuario (database/tracks.db, output/, downloads/, user_config.json).
Para conseguirlo, el fixture `tmp_data_dir` redirige
`core.paths.get_data_dir()` (de la que dependen get_database_path,
get_output_dir, get_downloads_dir y get_config_path) a una carpeta
temporal nueva por test.

`gui/acciones.py` es un caso especial: calcula `DB_PATH = str(get_database_path())`
UNA VEZ, al importar el módulo (no en cada llamada), así que redirigir
`get_data_dir` no le afecta una vez importado. Los tests de ese módulo
parchean `gui.acciones.DB_PATH` directamente además de usar `tmp_data_dir`.

Qt sin pantalla
---------------
Todo el proyecto usa PySide6. En este entorno (y por defecto en CI) no
hay pantalla real, así que forzamos el plugin "offscreen" de Qt antes
de que nada importe PySide6. En Windows, con pantalla real, esto sigue
funcionando igual (el plugin offscreen viene incluido con PySide6) y
evita que las ventanas parpadeen en pantalla mientras corren los tests.
"""

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

import core.paths as paths_module


@pytest.fixture
def tmp_data_dir(tmp_path, monkeypatch):
    """
    Redirige toda la persistencia (BD, config, output, downloads) a una
    carpeta temporal aislada para este test. Úsalo en cualquier test
    que toque TrackRepository, core.user_config o export.excel.
    """
    monkeypatch.setattr(paths_module, "get_data_dir", lambda: tmp_path)
    return tmp_path


@pytest.fixture
def repo(tmp_data_dir):
    """TrackRepository ya inicializado, sobre una BD temporal vacía."""
    from database.repository import TrackRepository
    r = TrackRepository()
    r.initialize()
    return r


@pytest.fixture
def make_track():
    """
    Factoria de Track de prueba: cada llamada genera un track distinto
    (artista/título/url únicos) salvo que se pasen overrides, para que
    varios tracks de prueba en el mismo test nunca choquen por
    identidad (artist+title+version o url duplicados).
    """
    from models.track import Track

    contador = {"n": 0}

    def _make(**overrides):
        contador["n"] += 1
        n = contador["n"]
        base = dict(
            artist=f"Artista {n}",
            title=f"Tema {n}",
            source="youtube",
            youtube_url=f"https://youtube.com/watch?v=test{n}",
        )
        base.update(overrides)
        return Track(**base)

    return _make


@pytest.fixture(scope="session")
def qapp():
    """
    QApplication única para toda la sesión de tests (Qt no permite
    crear más de una instancia por proceso).
    """
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


@pytest.fixture
def ejecutar_worker(qapp):
    """
    Lanza un gui.worker.Worker y espera a que termine de verdad, de
    forma sincrona para el test. IMPORTANTE: usa worker.start() (never
    worker.run() directamente) + un QEventLoop que se cierra con la
    señal 'finished' de QThread -- llamar a .run() a mano salta toda
    la maquinaria de hilos/señales de Qt y puede colgarse de forma
    intermitente (ver notas de la sesión de desarrollo de la V2).

    Devuelve un dict {"exito", "mensaje", "resultado", "lineas_log"}.
    """
    from PySide6.QtCore import QEventLoop, QTimer

    def _ejecutar(worker, timeout_ms=15000):
        loop = QEventLoop()
        estado = {"exito": None, "mensaje": None, "resultado": None, "lineas_log": []}

        def _on_terminado(exito, mensaje, resultado):
            estado["exito"] = exito
            estado["mensaje"] = mensaje
            estado["resultado"] = resultado

        worker.terminado.connect(_on_terminado)
        worker.linea_log.connect(lambda linea: estado["lineas_log"].append(linea))
        worker.finished.connect(loop.quit)

        QTimer.singleShot(timeout_ms, loop.quit)

        worker.start()
        loop.exec()

        assert estado["exito"] is not None, "El worker no termino dentro del timeout"
        return estado

    return _ejecutar
