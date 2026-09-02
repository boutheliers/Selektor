"""
Pre-etiquetado de la biblioteca a partir del BPM.

Por qué existe
--------------
El motor de sugerencia de tracklists se apoya en los tags de
`energy` y `moment`. Pero etiquetar a mano cientos de tracks es un
trabajo que nadie hace, así que en la práctica la biblioteca se queda
vacía de tags y el motor no tiene con qué trabajar.

El BPM sí está: lo rellena el análisis de audio al descargar. No dice
todo (un tema oscuro y uno luminoso pueden ir al mismo tempo), pero
para energía y momento de la noche es una primera aproximación
razonable. Este módulo la calcula; el usuario la revisa y corrige antes
de que se aplique nada.

Lo que NO hace
--------------
- No toca los tags que ya existan: solo propone para las categorías en
  las que un track no tiene nada.
- No propone `mood` ni `atmosphere`: eso no se deduce del tempo, y
  inventarlo sería peor que dejarlo vacío.
- No modifica el BPM guardado. La corrección de octava se usa solo para
  decidir los tags, y se enseña al usuario para que pueda juzgarla.
"""

from dataclasses import dataclass, field

# --- Corrección del error de octava -------------------------------------
#
# La detección automática de tempo confunde con frecuencia un tema con
# la mitad (o el doble) de su BPM real. En la biblioteca de referencia
# aparecían tracks a 63.0 y 69.8 cuyo doble —126.0 y 139.6— son valores
# muy frecuentes en esa misma biblioteca: casi con seguridad son el
# mismo tempo detectado a la mitad.
#
# Estos límites acotan el rango donde vive la música de baile. Fuera de
# él, doblamos o partimos hasta caer dentro.

BPM_MINIMO = 90.0
BPM_MAXIMO = 180.0

# --- Rangos de tags ------------------------------------------------------
#
# Calibrados sobre una biblioteca real de house/techno, donde la mediana
# estaba en 124.5 y el grueso entre 118 y 134. Son un punto de partida
# revisable, no una verdad: por eso el usuario valida antes de aplicar.

BPM_ENERGIA_BAJA = 118.0      # por debajo: low-energy
BPM_ENERGIA_ALTA = 128.0      # a partir de aquí: high-energy

BPM_WARM_UP = 120.0           # por debajo: warm-up
BPM_PEAK_TIME = 130.0         # a partir de aquí: peak-time

CATEGORIA_ENERGY = "energy"
CATEGORIA_MOMENT = "moment"

# Qué tag pertenece a qué categoría, para no pisar lo que el usuario ya
# haya decidido en esa misma categoría.
CATEGORIA_POR_TAG = {
    "low-energy": CATEGORIA_ENERGY,
    "medium-energy": CATEGORIA_ENERGY,
    "high-energy": CATEGORIA_ENERGY,
    "warm-up": CATEGORIA_MOMENT,
    "peak-time": CATEGORIA_MOMENT,
    "afterhours": CATEGORIA_MOMENT,
    "closing": CATEGORIA_MOMENT,
}


def normalizar_bpm(bpm):
    """
    Devuelve el BPM llevado al rango de la música de baile, corrigiendo
    el error de octava de la detección automática.

    63 -> 126, 280 -> 140. Un BPM que ya está en rango se devuelve tal
    cual. None o valores absurdos devuelven None.
    """

    if bpm is None:
        return None

    try:
        valor = float(bpm)
    except (TypeError, ValueError):
        return None

    if valor <= 0:
        return None

    # Los límites del bucle evitan quedarse dando vueltas con valores
    # disparatados (0.001, 10^9) que nunca caerían en el rango.
    for _ in range(8):
        if valor < BPM_MINIMO:
            valor *= 2
        elif valor >= BPM_MAXIMO:
            valor /= 2
        else:
            return round(valor, 1)

    return None


def tag_de_energia(bpm_normalizado):
    if bpm_normalizado is None:
        return None
    if bpm_normalizado < BPM_ENERGIA_BAJA:
        return "low-energy"
    if bpm_normalizado < BPM_ENERGIA_ALTA:
        return "medium-energy"
    return "high-energy"


def tag_de_momento(bpm_normalizado):
    """
    El momento de la noche se deduce mucho peor que la energía: un tema
    a 125 puede abrir o cerrar según con qué se rodee. Por eso la zona
    intermedia se deja SIN proponer nada, en vez de rellenarla con una
    suposición que luego habría que ir corrigiendo a mano.
    """

    if bpm_normalizado is None:
        return None
    if bpm_normalizado < BPM_WARM_UP:
        return "warm-up"
    if bpm_normalizado >= BPM_PEAK_TIME:
        return "peak-time"
    return None


@dataclass
class PropuestaTags:
    """Lo que se le propone a un track concreto, para que el usuario juzgue."""

    track_id: int
    artist: str = ""
    title: str = ""

    bpm_original: float | None = None
    bpm_normalizado: float | None = None

    tags: list[str] = field(default_factory=list)

    @property
    def bpm_corregido(self) -> bool:
        """True si hubo que corregir el error de octava."""
        if self.bpm_original is None or self.bpm_normalizado is None:
            return False
        return abs(float(self.bpm_original) - self.bpm_normalizado) > 0.05

    def descripcion_bpm(self) -> str:
        if self.bpm_original is None:
            return ""
        if self.bpm_corregido:
            return f"{self.bpm_original:g} → {self.bpm_normalizado:g}"
        return f"{self.bpm_original:g}"


def proponer_tags_para_track(track, tags_actuales=None) -> PropuestaTags | None:
    """
    Propuesta para un track, o None si no hay nada que proponer (sin
    BPM, o ya tiene decididas las dos categorías).

    'tags_actuales' son los tags que el track ya tiene. Nunca se propone
    nada en una categoría que el usuario ya haya rellenado: lo que él ha
    decidido manda sobre lo que deduzca el tempo.
    """

    bpm_normalizado = normalizar_bpm(track.bpm)

    if bpm_normalizado is None:
        return None

    actuales = set(tags_actuales if tags_actuales is not None else track.tags)
    categorias_ocupadas = {
        CATEGORIA_POR_TAG[t] for t in actuales if t in CATEGORIA_POR_TAG
    }

    propuestos = []

    if CATEGORIA_ENERGY not in categorias_ocupadas:
        tag = tag_de_energia(bpm_normalizado)
        if tag:
            propuestos.append(tag)

    if CATEGORIA_MOMENT not in categorias_ocupadas:
        tag = tag_de_momento(bpm_normalizado)
        if tag:
            propuestos.append(tag)

    if not propuestos:
        return None

    return PropuestaTags(
        track_id=track.id,
        artist=track.artist,
        title=track.title,
        bpm_original=track.bpm,
        bpm_normalizado=bpm_normalizado,
        tags=propuestos,
    )


def proponer_tags(tracks) -> list[PropuestaTags]:
    """
    Propuestas para toda una biblioteca, en el orden recibido. Los
    tracks sin BPM o ya etiquetados simplemente no aparecen.
    """

    propuestas = []

    for track in tracks:
        propuesta = proponer_tags_para_track(track)
        if propuesta is not None:
            propuestas.append(propuesta)

    return propuestas


def aplicar_propuestas(repository, propuestas) -> int:
    """
    Añade los tags propuestos a cada track y devuelve cuántos tracks se
    han tocado.

    Usa add_tag_to_track (que suma) en vez de set_tags_for_track (que
    reemplaza): una propuesta nunca debe borrar tags que el usuario
    puso a mano.
    """

    tocados = 0

    for propuesta in propuestas:
        if not propuesta.tags:
            continue

        for nombre in propuesta.tags:
            repository.get_or_create_tag(nombre)
            repository.add_tag_to_track(propuesta.track_id, nombre)

        tocados += 1

    return tocados
