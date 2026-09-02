import unicodedata
from dataclasses import dataclass


def normalizar_nombre_lugar(nombre: str) -> str:
    """
    Reduce el nombre de un lugar a una forma canonica para poder
    reconocerlo aunque se escriba distinto: minusculas, sin acentos,
    sin espacios sobrantes.

    Es lo que hace que "Razzmatazz", "razzmatazz " y "RAZZMATAZZ"
    cuenten como la misma sala en el historico, en vez de crear tres
    lugares distintos y repartir entre ellos lo que has aprendido de
    esa cabina.

    No intenta ser mas listo que eso: "Razzmatazz 2" y "Razzmatazz"
    siguen siendo lugares distintos, porque a menudo lo son de verdad
    (salas separadas dentro del mismo edificio).
    """

    if not nombre:
        return ""

    base = unicodedata.normalize("NFKD", nombre.strip().lower())
    base = "".join(c for c in base if not unicodedata.combining(c))

    return " ".join(base.split())


@dataclass
class Venue:
    """
    Un lugar donde se pincha.

    Existe como entidad propia, y no como un simple campo de texto
    dentro del set, para que lo que aprendes de una sala tenga donde
    vivir: si la cabina no tiene monitores, si el publico entra tarde,
    que aforo real suele hacer. Esos datos son de la sala, no de una
    noche concreta, y no deberian quedar enterrados en las notas de un
    set de hace ocho meses.
    """

    id: int | None = None

    name: str = ""
    city: str = ""

    # Club, festival, bar, sala, nave, terraza... texto libre a
    # proposito: la realidad no cabe en una lista cerrada.
    venue_type: str = ""

    # Aforo habitual del sitio (el aforo real de cada noche se anota
    # en el set correspondiente, que es donde varia).
    capacity: int | None = None

    # Lo que has aprendido de esta sala y quieres tener delante la
    # proxima vez que te llamen.
    notes: str = ""

    created_at: str = ""
    updated_at: str = ""

    @property
    def clave(self) -> str:
        """Nombre normalizado, el que decide si dos lugares son el mismo."""
        return normalizar_nombre_lugar(self.name)

    def display_name(self) -> str:
        if self.name and self.city:
            return f"{self.name} ({self.city})"
        return self.name or self.city
