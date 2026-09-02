from dataclasses import dataclass

# Estados por los que pasa un set. El orden importa: es el ciclo de
# vida natural, y la interfaz lo recorre hacia delante.
ESTADO_PLANIFICADO = "planificado"
ESTADO_EN_CURSO = "en curso"
ESTADO_TOCADO = "tocado"

ESTADOS = (ESTADO_PLANIFICADO, ESTADO_EN_CURSO, ESTADO_TOCADO)

MINUTOS_POR_DIA = 24 * 60


def _a_minutos(hora: str) -> int | None:
    """
    Convierte "HH:MM" en minutos desde medianoche. Devuelve None si la
    cadena esta vacia o no tiene ese formato: un set a medio planificar
    es normal, y no debe reventar por no haber puesto la hora todavia.
    """

    if not hora:
        return None

    partes = hora.strip().split(":")

    if len(partes) < 2:
        return None

    try:
        horas = int(partes[0])
        minutos = int(partes[1])
    except ValueError:
        return None

    if not (0 <= horas <= 23 and 0 <= minutos <= 59):
        return None

    return horas * 60 + minutos


@dataclass
class Set:
    """
    Un bolo: las condiciones del evento mas la tracklist.

    No es un formulario que se cierra al guardar, sino un registro vivo
    que se rellena ANTES (planificacion) y se sigue editando DURANTE
    (aforo real, cambios de horario, notas rapidas). Por eso lleva
    'status': el mismo registro cambia de estado en vez de convertirse
    en otra cosa.
    """

    id: int | None = None

    # A que sala pertenece. Puede ir vacio mientras se planifica algo
    # de lo que todavia no se sabe el sitio.
    venue_id: int | None = None

    # Etiqueta libre para distinguirlo de un vistazo ("Nitsa",
    # "Cierre de temporada"). No sustituye al lugar.
    name: str = ""

    # Fecha en ISO (YYYY-MM-DD) y horas en HH:MM, guardadas como texto
    # porque es lo que SQLite ordena bien y lo que la GUI edita
    # directamente sin conversiones.
    date: str = ""
    start_time: str = ""
    end_time: str = ""

    # Contexto del evento
    party_type: str = ""          # semanal, única, festival...
    promoter: str = ""
    audience: str = ""            # qué tipo de público se espera
    previous_dj: str = ""         # qué pincharon antes de ti
    expectations: str = ""        # qué te ha pedido el promotor

    expected_attendance: int | None = None
    real_attendance: int | None = None

    status: str = ESTADO_PLANIFICADO
    notes: str = ""

    created_at: str = ""
    updated_at: str = ""

    def duracion_minutos(self) -> int | None:
        """
        Duracion del set en minutos, o None si faltan las horas.

        Cruzar la medianoche es el caso NORMAL en este dominio, no la
        excepcion: un set de 02:00 a 06:00 dura 4 horas, no menos
        cuatro. Cuando el fin es anterior o igual al inicio se asume
        que cae al dia siguiente.
        """

        inicio = _a_minutos(self.start_time)
        fin = _a_minutos(self.end_time)

        if inicio is None or fin is None:
            return None

        if fin <= inicio:
            fin += MINUTOS_POR_DIA

        return fin - inicio

    def duracion_horas(self) -> float | None:
        minutos = self.duracion_minutos()
        return None if minutos is None else round(minutos / 60, 2)

    def esta_planificado(self) -> bool:
        return self.status == ESTADO_PLANIFICADO

    def esta_en_curso(self) -> bool:
        return self.status == ESTADO_EN_CURSO

    def esta_tocado(self) -> bool:
        return self.status == ESTADO_TOCADO

    def display_name(self) -> str:
        partes = [p for p in (self.date, self.name) if p]
        return " — ".join(partes) if partes else "(set sin título)"


@dataclass
class SetTrack:
    """
    Un track dentro de la tracklist de un set.

    'played' es la razon de ser de esta tabla: distingue lo que
    planificaste de lo que sono de verdad. El motor de sugerencia del
    Sprint 4 se apoya en ese dato para no repetir en una sala lo que
    ya pinchaste alli hace poco — y para eso necesita hechos, no
    intenciones.

    'improvised' marca lo que no estaba en el plan y acabaste
    pinchando: mirando eso con el tiempo se ve donde la planificacion
    se queda corta.
    """

    id: int | None = None
    set_id: int | None = None
    track_id: int | None = None

    position: int = 0
    played: bool = False
    improvised: bool = False
    played_at: str = ""
    notes: str = ""
