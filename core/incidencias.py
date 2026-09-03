"""
Buzón de incidencias y sugerencias.

Compone el mensaje —con los datos técnicos ya dentro— y abre el cliente
de correo del usuario con todo relleno. Él solo pulsa enviar.

Por qué `mailto:` y no SMTP
---------------------------
Enviar por SMTP obligaría a guardar servidor, usuario y contraseña de
aplicación en la máquina, y a que la app fallara cuando cualquiera de
esas cosas cambiara. Abrir el cliente de correo no necesita
configuración, no guarda credenciales, y el usuario ve exactamente qué
se manda antes de mandarlo.

El precio es que hace falta un cliente de correo configurado. A cambio,
siempre queda **una copia local** de lo compuesto: si el correo no se
abre, el reporte no se pierde.
"""

import json
import platform
import sys
from datetime import datetime
from urllib.parse import quote

from core.errores import describir_ultimo_error
from core.paths import get_data_dir
from core.user_config import load_user_config, save_user_config

TIPO_INCIDENCIA = "incidencia"
TIPO_SUGERENCIA = "sugerencia"
TIPOS = (TIPO_INCIDENCIA, TIPO_SUGERENCIA)

CLAVE_DESTINO = "email_incidencias"
DESTINO_POR_DEFECTO = "selektortracks@gmail.com"

CARPETA_REPORTES = "reportes"

# mailto: no tiene un límite oficial, pero Windows corta las URL largas
# y algunos clientes también. Si el texto se pasa, se recorta en el
# correo y se avisa: la copia local sí lo lleva entero.
MAXIMO_CUERPO = 1800


def get_email_destino() -> str:
    config = load_user_config()
    return (config.get(CLAVE_DESTINO) or DESTINO_POR_DEFECTO).strip()


def set_email_destino(email: str) -> None:
    config = load_user_config()
    config[CLAVE_DESTINO] = (email or "").strip()
    save_user_config(config)


def datos_del_sistema() -> dict:
    """
    Lo mínimo para reproducir un fallo: qué versión, en qué sistema y
    con qué Python. Nada de esto identifica al usuario.
    """

    from config import APP_NAME, VERSION

    try:
        from PySide6 import __version__ as version_qt
    except Exception:
        version_qt = "desconocida"

    return {
        "aplicacion": f"{APP_NAME} {VERSION}",
        "sistema": f"{platform.system()} {platform.release()}",
        "python": platform.python_version(),
        "pyside6": version_qt,
        "empaquetado": "sí" if getattr(sys, "frozen", False) else "no (modo desarrollo)",
    }


def componer_asunto(tipo: str, titulo: str) -> str:
    from config import APP_NAME, VERSION

    etiqueta = "Incidencia" if tipo == TIPO_INCIDENCIA else "Sugerencia"
    return f"[{APP_NAME} {VERSION}] {etiqueta}: {titulo.strip()}"


def componer_cuerpo(tipo: str, titulo: str, descripcion: str,
                    incluir_error: bool = True) -> str:
    """
    El mensaje completo: lo que ha escrito el usuario, más los datos
    técnicos, más el último error si lo hubo.
    """

    lineas = [
        descripcion.strip(),
        "",
        "---",
        f"Tipo: {tipo}",
        f"Fecha: {datetime.now().isoformat(timespec='seconds')}",
        "",
        "Datos técnicos:",
    ]

    for clave, valor in datos_del_sistema().items():
        lineas.append(f"  {clave}: {valor}")

    if incluir_error:
        error = describir_ultimo_error()
        if error:
            lineas += ["", "Último error registrado:", error]

    return "\n".join(lineas)


def construir_mailto(destino: str, asunto: str, cuerpo: str) -> str:
    """
    Enlace mailto: con asunto y cuerpo ya escapados.

    El escapado importa de verdad: los asuntos llevan corchetes y los
    cuerpos acentos, saltos de línea y '&'. Sin codificar, el cliente de
    correo corta el mensaje por la mitad en el primer '&'.
    """

    cuerpo_recortado = cuerpo

    if len(cuerpo) > MAXIMO_CUERPO:
        cuerpo_recortado = (
            cuerpo[:MAXIMO_CUERPO]
            + "\n\n[...recortado. El reporte completo está guardado en tu "
              "carpeta de datos de Selektor.]"
        )

    return (
        f"mailto:{quote(destino)}"
        f"?subject={quote(asunto)}"
        f"&body={quote(cuerpo_recortado)}"
    )


def carpeta_reportes():
    carpeta = get_data_dir() / CARPETA_REPORTES
    carpeta.mkdir(parents=True, exist_ok=True)
    return carpeta


def guardar_copia(tipo: str, titulo: str, asunto: str, cuerpo: str):
    """
    Deja una copia en disco de lo compuesto y devuelve su ruta.

    Es la red de seguridad de todo esto: si el cliente de correo no se
    abre, o el usuario cierra la ventana sin enviar, el reporte sigue
    existiendo en vez de haberse escrito para nada.
    """

    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    ruta = carpeta_reportes() / f"{marca}_{tipo}.json"

    contenido = {
        "tipo": tipo,
        "titulo": titulo,
        "asunto": asunto,
        "cuerpo": cuerpo,
        "guardado": datetime.now().isoformat(timespec="seconds"),
    }

    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(contenido, f, indent=2, ensure_ascii=False)

    return ruta


def preparar_reporte(tipo: str, titulo: str, descripcion: str,
                     destino: str = None, incluir_error: bool = True) -> dict:
    """
    Deja todo listo para enviar: compone, guarda la copia local y
    devuelve el enlace mailto.

    La copia se guarda ANTES de abrir el correo, a propósito: si algo
    falla al abrirlo, lo escrito ya está a salvo.
    """

    if tipo not in TIPOS:
        raise ValueError(f"Tipo inválido: {tipo!r}. Debe ser uno de {TIPOS}")

    if not titulo.strip():
        raise ValueError("Un reporte necesita título.")

    destino = (destino or get_email_destino()).strip()

    asunto = componer_asunto(tipo, titulo)
    cuerpo = componer_cuerpo(tipo, titulo, descripcion, incluir_error)
    ruta_copia = guardar_copia(tipo, titulo, asunto, cuerpo)

    return {
        "destino": destino,
        "asunto": asunto,
        "cuerpo": cuerpo,
        "mailto": construir_mailto(destino, asunto, cuerpo),
        "copia": str(ruta_copia),
    }
