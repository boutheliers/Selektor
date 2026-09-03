import sys
import io
import threading
from PySide6.QtCore import QThread, Signal

from core.errores import registrar_error


class _RedirectorStdout(io.TextIOBase):
    """
    Redirige cada linea escrita (via print) a una senal Qt, para
    reutilizar tal cual los scripts existentes que ya reportan
    progreso con print() en vez de tener que reescribirlos con
    senales propias.
    """

    def __init__(self, senal_linea):
        super().__init__()
        self.senal_linea = senal_linea
        self._buffer = ""

    def write(self, texto):
        self._buffer += texto
        while "\n" in self._buffer:
            linea, self._buffer = self._buffer.split("\n", 1)
            self.senal_linea.emit(linea)
        return len(texto)

    def flush(self):
        pass


_lock_stdout = threading.Lock()


class Worker(QThread):
    """
    Ejecuta 'funcion(*args, **kwargs)' en un hilo aparte, capturando
    todo lo que imprima y emitiendolo linea a linea via 'linea_log'.
    Emite 'terminado(exito, mensaje, resultado)' al finalizar (con o
    sin error) -- 'resultado' es lo que haya devuelto 'funcion' (o
    None si no devuelve nada o si hubo un error), pensado para
    acciones que devuelven un resumen (dict) en vez de solo imprimir.

    Si a 'funcion' se le anade la kwarg 'on_progreso' (ver
    _lanzar_worker en la ventana principal), cada llamada a esa
    funcion durante la ejecucion se traduce en la senal 'progreso',
    para poder mostrar una barra de progreso real en vez de solo el
    log de texto.

    Solo debe haber un Worker corriendo a la vez (la ventana principal
    se encarga de desactivar los botones mientras uno esta activo),
    porque la redireccion de stdout es global al proceso.
    """

    linea_log = Signal(str)
    progreso = Signal(int, int, str)
    terminado = Signal(bool, str, object)

    def __init__(self, funcion, *args, **kwargs):
        super().__init__()
        self.funcion = funcion
        self.args = args
        self.kwargs = kwargs

    def run(self):
        with _lock_stdout:
            stdout_original = sys.stdout
            sys.stdout = _RedirectorStdout(self.linea_log)

            resultado = None

            try:
                resultado = self.funcion(*self.args, **self.kwargs)
                exito, mensaje = True, "Completado."
            except Exception as e:
                exito, mensaje = False, f"Error: {e}"
                # Se guarda para que el buzon de incidencias pueda
                # adjuntarlo despues: cuando el usuario decide
                # reportarlo ya no recuerda que decia exactamente.
                registrar_error(e, contexto=getattr(self.funcion, "__name__", ""))
            finally:
                sys.stdout = stdout_original

        self.terminado.emit(exito, mensaje, resultado)
