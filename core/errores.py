"""
Registro del último error de la aplicación.

Cuando algo falla, el usuario ve un mensaje y sigue con lo suyo. Para
cuando decide reportarlo —minutos u horas después— ya no recuerda qué
decía exactamente, y "me dio un error al descargar" no sirve para
arreglar nada.

Este módulo guarda los últimos errores en memoria para que el buzón de
incidencias pueda adjuntarlos solo. No es un sistema de logging: no
escribe a disco, no rota ficheros y se vacía al cerrar la app. Solo
tiene que sobrevivir lo justo para que el reporte los lleve dentro.
"""

import traceback
from collections import deque
from datetime import datetime

# Unos pocos bastan: interesa lo que acaba de pasar, no el historial de
# la sesión entera.
MAXIMO_ERRORES = 5

_errores = deque(maxlen=MAXIMO_ERRORES)


def registrar_error(error, contexto=""):
    """
    Anota un error. 'contexto' dice qué se estaba haciendo (el nombre de
    la acción, por ejemplo), que suele ser más útil que el propio
    mensaje.

    Acepta tanto una excepción como un texto suelto.
    """

    if isinstance(error, BaseException):
        mensaje = f"{type(error).__name__}: {error}"
        detalle = "".join(
            traceback.format_exception(type(error), error, error.__traceback__)
        ).strip()
    else:
        mensaje = str(error)
        detalle = ""

    _errores.append({
        "momento": datetime.now().isoformat(timespec="seconds"),
        "contexto": contexto,
        "mensaje": mensaje,
        "detalle": detalle,
    })


def ultimo_error():
    """El error más reciente, o None si no ha fallado nada."""

    return _errores[-1] if _errores else None


def errores_recientes():
    """Del más reciente al más antiguo."""

    return list(reversed(_errores))


def limpiar_errores():
    _errores.clear()


def describir_ultimo_error(con_detalle=True) -> str:
    """
    El último error en texto listo para pegar en un reporte. Cadena
    vacía si no ha habido ninguno.
    """

    error = ultimo_error()

    if error is None:
        return ""

    lineas = [f"[{error['momento']}]"]

    if error["contexto"]:
        lineas.append(f"Al hacer: {error['contexto']}")

    lineas.append(error["mensaje"])

    if con_detalle and error["detalle"]:
        lineas.append("")
        lineas.append(error["detalle"])

    return "\n".join(lineas)
