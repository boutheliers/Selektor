"""
Tests para gui/worker.py.

IMPORTANTE: nunca se llama a worker.run() directamente en estos
tests -- eso saltaria toda la maquinaria de hilos/senales de Qt y
puede colgarse de forma intermitente. Siempre se usa el fixture
`ejecutar_worker` (worker.start() + QEventLoop real que espera la
senal 'finished').
"""

from gui.worker import Worker


def _funcion_simple():
    print("linea 1")
    print("linea 2")
    return {"ok": True, "valor": 42}


def test_worker_ejecuta_funcion_y_reporta_exito(qapp, ejecutar_worker):
    worker = Worker(_funcion_simple)

    estado = ejecutar_worker(worker)

    assert estado["exito"] is True
    assert estado["mensaje"] == "Completado."
    assert estado["resultado"] == {"ok": True, "valor": 42}
    assert estado["lineas_log"] == ["linea 1", "linea 2"]


def _funcion_que_falla():
    print("antes del error")
    raise ValueError("boom")


def test_worker_reporta_error_si_la_funcion_lanza_excepcion(qapp, ejecutar_worker):
    worker = Worker(_funcion_que_falla)

    estado = ejecutar_worker(worker)

    assert estado["exito"] is False
    assert "Error" in estado["mensaje"]
    assert "boom" in estado["mensaje"]
    assert estado["resultado"] is None


def _funcion_con_progreso(on_progreso=None):
    on_progreso(1, 2, "primer paso")
    on_progreso(2, 2, "segundo paso")
    return "listo"


def test_worker_emite_senal_de_progreso(qapp, ejecutar_worker):
    # Se replica el patron exacto de gui/main_window.py::_lanzar_worker:
    # el Worker se crea primero, y solo despues se inyecta on_progreso
    # como worker.progreso.emit en sus kwargs.
    worker = Worker(_funcion_con_progreso, on_progreso=None)
    worker.kwargs["on_progreso"] = worker.progreso.emit

    eventos = []
    worker.progreso.connect(lambda actual, total, etiqueta: eventos.append((actual, total, etiqueta)))

    estado = ejecutar_worker(worker)

    assert estado["exito"] is True
    assert estado["resultado"] == "listo"
    assert eventos == [(1, 2, "primer paso"), (2, 2, "segundo paso")]


def _funcion_a():
    print("worker a")
    return "resultado a"


def _funcion_b():
    print("worker b")
    raise RuntimeError("fallo b")


def test_dos_workers_consecutivos_no_interfieren(qapp, ejecutar_worker):
    worker_a = Worker(_funcion_a)
    estado_a = ejecutar_worker(worker_a)

    worker_b = Worker(_funcion_b)
    estado_b = ejecutar_worker(worker_b)

    assert estado_a["exito"] is True
    assert estado_a["resultado"] == "resultado a"
    assert estado_a["lineas_log"] == ["worker a"]

    assert estado_b["exito"] is False
    assert "fallo b" in estado_b["mensaje"]
    assert estado_b["resultado"] is None
    assert estado_b["lineas_log"] == ["worker b"]
