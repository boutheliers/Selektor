import sys
import io
import threading
from PySide6.QtCore import QThread, Signal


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
    Emite 'terminado(exito, mensaje)' al finalizar (con o sin error).

    Solo debe haber un Worker corriendo a la vez (la ventana principal
    se encarga de desactivar los botones mientras uno esta activo),
    porque la redireccion de stdout es global al proceso.
    """

    linea_log = Signal(str)
    terminado = Signal(bool, str)

    def __init__(self, funcion, *args, **kwargs):
        super().__init__()
        self.funcion = funcion
        self.args = args
        self.kwargs = kwargs

    def run(self):
        with _lock_stdout:
            stdout_original = sys.stdout
            sys.stdout = _RedirectorStdout(self.linea_log)

            try:
                self.funcion(*self.args, **self.kwargs)
                exito, mensaje = True, "Completado."
            except Exception as e:
                exito, mensaje = False, f"Error: {e}"
            finally:
                sys.stdout = stdout_original

        self.terminado.emit(exito, mensaje)
