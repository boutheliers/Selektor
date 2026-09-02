"""
Motor de sugerencia de tracklists.

Cómo funciona, en una frase: traduce el contexto del set en una curva
de momentos (abrir → subir → pico → cerrar), y para cada tramo elige de
la biblioteca los tracks que mejor puntúan, hasta cubrir su duración.

Dos decisiones de fondo
-----------------------
**Puntúa, no filtra.** En una biblioteca real, la mitad de los tracks no
tiene etiquetas de `energy` ni de `moment`. Un motor que filtrara por
tags se dejaría fuera media colección y propondría cuatro temas. Aquí
los tags suman puntos: un track etiquetado gana al que no lo está, pero
el que no lo está sigue pudiendo entrar si hace falta.

**No inventa lo que no sabe.** El aforo esperado no entra en el cálculo:
no hay forma honesta de traducir "600 personas" en una curva sin datos
que lo respalden. La hora de inicio y la duración sí mandan, porque de
esas dos sí se deduce en qué punto de la noche estás.
"""

from dataclasses import dataclass, field
from datetime import date

# --- Pesos de la puntuación ---------------------------------------------
#
# El orden importa más que los números exactos: el momento de la noche
# pesa más que la energía, la energía más que el ambiente, y las
# preferencias del usuario (rating, favorito) matizan por encima.

PUNTOS_MOMENT = 3.0
PUNTOS_ENERGY = 2.0
PUNTOS_MOOD = 0.75

# Energía fuera de sitio. Sin esto, los tramos que van antes se comen
# los temas más potentes y llegas al pico con lo que ha sobrado — que es
# exactamente el error que este motor debería evitar. Penaliza en los dos
# sentidos: un bombazo en el warm-up estorba tanto como un tema plano en
# el pico.
PENALIZACION_ENERGIA_DESUBICADA = 1.5

ORDEN_ENERGIA = {
    "low-energy": 0,
    "medium-energy": 1,
    "high-energy": 2,
}
PUNTOS_POR_ESTRELLA = 0.5
PUNTOS_FAVORITO = 1.0

# Un track sin descargar no se puede pinchar. No lo excluimos —puede que
# lo compres antes del bolo— pero pierde frente a uno que ya tienes.
PUNTOS_DESCARGADO = 1.0

# Dos temas seguidos del mismo artista cansan. Penalización suave: si el
# artista es claramente el mejor para ese hueco, sigue entrando.
PENALIZACION_MISMO_ARTISTA = 1.5

# --- Repetición en la misma sala ----------------------------------------
#
# Volver a pinchar en un sitio lo que ya sonó allí hace poco es lo que
# hace que un residente suene repetido. Cuanto más reciente, más pesa.

PENALIZACIONES_POR_ANTIGUEDAD = [
    (30, 4.0),
    (90, 2.5),
    (180, 1.5),
    (365, 0.75),
]

# --- Duración ------------------------------------------------------------

DURACION_MEDIA_SEGUNDOS = 400.0

# En un set los temas se solapan: no suena cada uno entero. Este factor
# evita proponer de menos y dejar media hora sin cubrir.
FACTOR_MEZCLA = 0.85

# --- Afinidad de ambiente por momento ------------------------------------
#
# Los tags de mood y atmosphere no mapean a un momento concreto, pero sí
# tiran hacia unos u otros. Peso bajo a propósito: es una pista, no una
# regla.

MOOD_POR_MOMENTO = {
    "warm-up": {"dreamy", "atmospheric"},
    "peak-time": {"dark", "industrial"},
    "afterhours": {"hypnotic", "psychedelic"},
    "closing": {"dreamy", "atmospheric"},
}


@dataclass
class Fase:
    """Un tramo del set: qué se busca ahí y cuántos minutos hay que llenar."""

    nombre: str
    moment: str
    energy: str
    minutos: float


@dataclass
class TrackSugerido:
    track: object
    fase: str
    puntuacion: float
    motivos: list[str] = field(default_factory=list)


def _hora_de(set_obj) -> int | None:
    """Hora de inicio del set como entero (0-23), o None si no está puesta."""

    if not set_obj.start_time:
        return None

    partes = set_obj.start_time.strip().split(":")

    try:
        hora = int(partes[0])
    except (ValueError, IndexError):
        return None

    return hora if 0 <= hora <= 23 else None


def perfil_de_noche(set_obj) -> str:
    """
    En qué punto de la noche cae el set, según a qué hora empieza.

    Es lo que distingue abrir una sala vacía a las 23:00 de entrar a las
    05:00 con la pista ya hecha polvo. Sin hora de inicio se asume el
    caso más común, el de madrugada.
    """

    hora = _hora_de(set_obj)

    if hora is None:
        return "madrugada"

    if 20 <= hora <= 23 or hora == 0:
        return "apertura"

    if 1 <= hora <= 3:
        return "madrugada"

    if 4 <= hora <= 7:
        return "afterhours"

    return "madrugada"


# Reparto de cada perfil: (nombre del tramo, moment, energy, proporción).
REPARTOS = {
    "apertura": [
        ("Apertura", "warm-up", "low-energy", 0.35),
        ("Subida", "warm-up", "medium-energy", 0.30),
        ("Pico", "peak-time", "high-energy", 0.25),
        ("Cierre", "closing", "medium-energy", 0.10),
    ],
    "madrugada": [
        ("Entrada", "warm-up", "medium-energy", 0.15),
        ("Subida", "peak-time", "medium-energy", 0.25),
        ("Pico", "peak-time", "high-energy", 0.45),
        ("Cierre", "closing", "medium-energy", 0.15),
    ],
    "afterhours": [
        ("Entrada", "afterhours", "medium-energy", 0.25),
        ("Pico", "peak-time", "high-energy", 0.35),
        ("Hipnosis", "afterhours", "medium-energy", 0.25),
        ("Cierre", "closing", "low-energy", 0.15),
    ],
}


def curva_objetivo(set_obj) -> list[Fase]:
    """
    Los tramos del set con sus minutos. Lista vacía si no se sabe cuánto
    dura: sin horario no hay nada que repartir, y rellenar con un valor
    inventado daría una propuesta con pinta de fiable que no lo es.
    """

    minutos = set_obj.duracion_minutos()

    if not minutos:
        return []

    reparto = REPARTOS[perfil_de_noche(set_obj)]

    return [
        Fase(nombre=nombre, moment=moment, energy=energy,
             minutos=minutos * proporcion)
        for nombre, moment, energy, proporcion in reparto
    ]


def _dias_desde(fecha_texto, referencia) -> int | None:
    if not fecha_texto:
        return None

    try:
        fecha = date.fromisoformat(fecha_texto[:10])
    except ValueError:
        return None

    return (referencia - fecha).days


def penalizacion_por_repeticion(dias) -> float:
    """
    Cuánto resta haber pinchado ese track en esa sala hace 'dias'.
    Fechas futuras o desconocidas no penalizan.
    """

    if dias is None or dias < 0:
        return 0.0

    for limite, penalizacion in PENALIZACIONES_POR_ANTIGUEDAD:
        if dias <= limite:
            return penalizacion

    return 0.0


def puntuar_track(track, fase, *, pinchados=None, referencia=None,
                  artistas_usados=None):
    """
    Puntúa un track para un tramo concreto. Devuelve (puntuación, motivos),
    donde los motivos explican en lenguaje llano de dónde sale la nota —
    para que la propuesta se pueda discutir en vez de solo obedecer.
    """

    tags = set(track.tags or [])
    puntuacion = 0.0
    motivos = []

    if fase.moment in tags:
        puntuacion += PUNTOS_MOMENT
        motivos.append(fase.moment)

    if fase.energy in tags:
        puntuacion += PUNTOS_ENERGY
        motivos.append(fase.energy)
    else:
        # Si el track declara OTRA energía, resta según lo lejos que
        # esté de la que pide el tramo. Un track sin etiqueta de energía
        # no resta: no sabemos si encaja, no que no encaje.
        energias_del_track = [ORDEN_ENERGIA[t] for t in tags if t in ORDEN_ENERGIA]
        if energias_del_track:
            distancia = min(
                abs(nivel - ORDEN_ENERGIA[fase.energy])
                for nivel in energias_del_track
            )
            puntuacion -= distancia * PENALIZACION_ENERGIA_DESUBICADA

    afines = MOOD_POR_MOMENTO.get(fase.moment, set())
    coincidencias_mood = tags & afines
    if coincidencias_mood:
        puntuacion += PUNTOS_MOOD
        motivos.append(", ".join(sorted(coincidencias_mood)))

    if track.rating:
        puntuacion += track.rating * PUNTOS_POR_ESTRELLA
        motivos.append("★" * int(track.rating))

    if track.favorite:
        puntuacion += PUNTOS_FAVORITO
        motivos.append("favorito")

    if track.downloaded:
        puntuacion += PUNTOS_DESCARGADO
    else:
        motivos.append("sin descargar")

    if artistas_usados and track.artist and track.artist in artistas_usados:
        puntuacion -= PENALIZACION_MISMO_ARTISTA

    if pinchados and track.id in pinchados:
        dias = _dias_desde(pinchados[track.id], referencia or date.today())
        penalizacion = penalizacion_por_repeticion(dias)
        if penalizacion:
            puntuacion -= penalizacion
            motivos.append(f"ya sonó aquí hace {dias} días")

    return puntuacion, motivos


def _duracion_efectiva(track) -> float:
    """Segundos que ocupa un track en el set, contando que se mezcla."""

    duracion = track.duration or DURACION_MEDIA_SEGUNDOS
    return duracion * FACTOR_MEZCLA


def sugerir_tracklist(set_obj, tracks, pinchados=None, referencia=None):
    """
    Propuesta de tracklist para un set.

    'pinchados' es {track_id: fecha} de lo que ya sonó en esa sala
    (`repository.get_tracks_pinchados_en_lugar`). 'referencia' es la
    fecha desde la que se cuenta la antigüedad; por defecto, la del set,
    o hoy si el set no tiene fecha.

    Devuelve una lista de TrackSugerido en el orden propuesto. Vacía si
    el set no tiene horario, porque sin duración no hay nada que llenar.
    """

    fases = curva_objetivo(set_obj)

    if not fases or not tracks:
        return []

    if referencia is None:
        try:
            referencia = date.fromisoformat(set_obj.date[:10]) if set_obj.date else date.today()
        except ValueError:
            referencia = date.today()

    disponibles = list(tracks)
    usados = set()
    propuesta = []

    for fase in fases:
        segundos_objetivo = fase.minutos * 60
        segundos_acumulados = 0.0
        artistas_de_la_fase = set()

        while segundos_acumulados < segundos_objetivo:
            candidatos = [t for t in disponibles if t.id not in usados]

            if not candidatos:
                break

            puntuados = []
            for track in candidatos:
                puntuacion, motivos = puntuar_track(
                    track, fase,
                    pinchados=pinchados, referencia=referencia,
                    artistas_usados=artistas_de_la_fase,
                )
                puntuados.append((puntuacion, track, motivos))

            # Desempate por id: dos ejecuciones sobre los mismos datos
            # tienen que dar la misma propuesta, o no se puede razonar
            # sobre ella ni testearla.
            puntuacion, mejor, motivos = max(
                puntuados, key=lambda p: (p[0], -(p[1].id or 0))
            )

            propuesta.append(TrackSugerido(
                track=mejor, fase=fase.nombre,
                puntuacion=round(puntuacion, 2), motivos=motivos,
            ))

            usados.add(mejor.id)
            if mejor.artist:
                artistas_de_la_fase.add(mejor.artist)

            segundos_acumulados += _duracion_efectiva(mejor)

    return propuesta
