"""
Recorrido guiado de primer uso.

Cómo está pensado
-----------------
**Por pestañas, no de una sentada.** Cada pestaña explica lo suyo la
primera vez que entras en ella: la Biblioteca al abrir la app, los Sets
cuando vas a Sets. Se aprende cuando hace falta, en vez de tragarse
veinte pasos seguidos sobre pantallas que todavía no has visto.

**Sobre la app real, aunque esté vacía.** No se cargan tracks de ejemplo:
enseñar datos falsos que luego hay que borrar es un mal recuerdo de
bienvenida, y en una biblioteca vacía el primer paso útil es
precisamente "importa una playlist".

Este módulo define QUÉ se cuenta y recuerda qué recorridos ya se han
visto. El cómo se dibuja está en `gui/tutorial_overlay.py`; aquí no hay
nada de Qt, para poder comprobar los textos y el estado sin interfaz.
"""

from dataclasses import dataclass

from core.i18n import t
from core.user_config import load_user_config, save_user_config

CLAVE_VISTOS = "tutoriales_vistos"

RECORRIDO_INICIO = "inicio"
RECORRIDO_BIBLIOTECA = "biblioteca"
RECORRIDO_SETS = "sets"

RECORRIDOS = (RECORRIDO_INICIO, RECORRIDO_BIBLIOTECA, RECORRIDO_SETS)


@dataclass(frozen=True)
class Paso:
    """
    Un paso del recorrido.

    'objetivo' es la ruta al widget que hay que resaltar, empezando en la
    ventana principal ("boton_descargar", "sets_tab.boton_nuevo"). Si es
    None, el globo sale centrado sin resaltar nada — sirve para el paso
    de bienvenida.

    Los textos se traducen al construir el recorrido, no aquí: este
    módulo se importa antes de que el idioma esté activo.
    """

    objetivo: str | None
    titulo: str
    texto: str


def _pasos_inicio():
    return [
        Paso(
            None,
            t("Bienvenido a Selektor"),
            t("Selektor guarda tu música y te ayuda a preparar sets.\n\n"
              "Te voy a enseñar lo básico de cada pestaña la primera vez que "
              "entres en ella. Puedes saltártelo cuando quieras."),
        ),
        Paso(
            "inicio_tab.tarjeta_total",
            t("El estado de tu biblioteca"),
            t("Estas tarjetas te dicen cuántos temas tienes y cuántos están "
              "a medias: sin datos de sello y año, o sin el audio descargado."),
        ),
    ]


def _pasos_biblioteca():
    return [
        Paso(
            "boton_importar_youtube",
            t("Primero, traer música"),
            t("Pega la URL de una playlist de YouTube y Selektor guardará sus "
              "temas. También puedes importar de Spotify o pegar una lista a "
              "mano."),
        ),
        Paso(
            "boton_actualizar_biblioteca",
            t("Después, completar los datos"),
            t("Busca en Discogs y MusicBrainz el sello, el año y el género de "
              "lo que te falte, y opcionalmente descarga el audio al terminar."),
        ),
        Paso(
            "tabla",
            t("Tu biblioteca"),
            t("Doble clic en cualquier tema para puntuarlo, marcarlo como "
              "favorito y ponerle etiquetas.\n\n"
              "Las etiquetas importan más de lo que parece: son lo que luego "
              "usa Selektor para proponerte tracklists."),
        ),
        Paso(
            "boton_etiquetar_bpm",
            t("Etiquetar sin hacerlo a mano"),
            t("Propone etiquetas de energía y momento a partir del BPM de cada "
              "tema. Las revisas antes de aplicarlas, y no toca lo que ya "
              "hayas etiquetado tú."),
        ),
        Paso(
            "boton_marcar_visibles",
            t("Elegir qué descargar"),
            t("La columna ⬇ de la tabla sirve para marcar temas sueltos. Este "
              "botón marca todos los que se vean ahora, respetando los filtros."),
        ),
        Paso(
            "boton_descargar",
            t("Descargar el audio"),
            t("Baja los temas que hayas marcado. Si no marcas ninguno, baja "
              "todos los que estén pendientes."),
        ),
    ]


def _pasos_sets():
    return [
        Paso(
            "sets_tab.boton_nuevo",
            t("Preparar un bolo"),
            t("Un set guarda las condiciones del evento: dónde, a qué hora, "
              "qué público, qué te ha pedido el promotor.\n\n"
              "Empieza creando uno en blanco."),
        ),
        Paso(
            "sets_tab.campo_lugar",
            t("El lugar recuerda"),
            t("Si ya has pinchado en esa sala, debajo aparecen los sets "
              "anteriores allí y tus notas de esa cabina.\n\n"
              "Escribe el nombre como quieras: mayúsculas y acentos no crean "
              "una sala nueva."),
        ),
        Paso(
            "sets_tab.boton_proponer",
            t("Que te propongan la tracklist"),
            t("Con la hora y la duración puestas, Selektor reparte la noche en "
              "tramos y elige de tu biblioteca lo que mejor encaja en cada uno, "
              "evitando lo que ya sonó hace poco en esa sala.\n\n"
              "Es un punto de partida: cada tema te dice por qué está ahí."),
        ),
        Paso(
            "sets_tab.boton_modo",
            t("Y en cabina"),
            t("El modo directo deja la ficha en lo justo —aforo real, hora de "
              "fin, notas rápidas— con letra grande.\n\n"
              "Ve marcando ✓ lo que suene de verdad: eso es lo que alimenta el "
              "histórico de la sala."),
        ),
    ]


CONSTRUCTORES = {
    RECORRIDO_INICIO: _pasos_inicio,
    RECORRIDO_BIBLIOTECA: _pasos_biblioteca,
    RECORRIDO_SETS: _pasos_sets,
}


def pasos_de(recorrido: str) -> list[Paso]:
    """
    Los pasos de un recorrido, con los textos ya traducidos al idioma
    activo. Se construyen al pedirlos, no al importar el módulo, porque
    al importar todavía no hay idioma activo.
    """

    if recorrido not in CONSTRUCTORES:
        raise ValueError(
            f"Recorrido desconocido: {recorrido!r}. Debe ser uno de {RECORRIDOS}"
        )

    return CONSTRUCTORES[recorrido]()


# ---------------------------------------------------------------------
# Qué se ha visto ya
# ---------------------------------------------------------------------

def recorridos_vistos() -> set[str]:
    vistos = load_user_config().get(CLAVE_VISTOS) or []
    return set(vistos) if isinstance(vistos, list) else set()


def esta_visto(recorrido: str) -> bool:
    return recorrido in recorridos_vistos()


def marcar_visto(recorrido: str) -> None:
    """
    Se marca al terminar O al saltar. Saltar es una respuesta válida —
    "ya sé cómo va esto"— y volver a mostrarlo en el siguiente arranque
    sería no haber escuchado.
    """

    config = load_user_config()
    vistos = set(config.get(CLAVE_VISTOS) or [])
    vistos.add(recorrido)
    config[CLAVE_VISTOS] = sorted(vistos)
    save_user_config(config)


def reiniciar_tutorial() -> None:
    """Olvida lo visto, para poder repasarlo desde el menú de ayuda."""

    config = load_user_config()
    config[CLAVE_VISTOS] = []
    save_user_config(config)
