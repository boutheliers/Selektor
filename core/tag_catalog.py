from models.tag import Tag

TAGS = [
    # MOOD
    Tag(name="dark", category="mood", description="Ambiente oscuro, sombrío o intenso."),
    Tag(name="hypnotic", category="mood", description="Sensación repetitiva, envolvente o hipnótica."),
    Tag(name="dreamy", category="mood", description="Sensación etérea, soñadora o flotante."),
    # ENERGY
    Tag(name="low-energy", category="energy", description="Energía baja o relajada."),
    Tag(name="medium-energy", category="energy", description="Nivel de energía medio."),
    Tag(name="high-energy", category="energy", description="Alta energía o intensidad."),
    # MOMENT
    Tag(name="warm-up", category="moment", description="Adecuado para comenzar o desarrollar una sesión."),
    Tag(name="peak-time", category="moment", description="Adecuado para un momento de máxima intensidad."),
    Tag(name="afterhours", category="moment", description="Adecuado para sesiones nocturnas o afterhours."),
    Tag(name="closing", category="moment", description="Adecuado para cerrar una sesión."),
    # ATMOSPHERE
    Tag(name="atmospheric", category="atmosphere", description="Texturas espaciales, ambientales o envolventes."),
    Tag(name="psychedelic", category="atmosphere", description="Sensación psicodélica o de viaje."),
    Tag(name="industrial", category="atmosphere", description="Sonido industrial, mecánico o áspero."),
]


def get_all_tags():
    return TAGS


def get_tags_by_category(category):
    return [tag for tag in TAGS if tag.category == category]


def get_tag(name):
    for tag in TAGS:
        if tag.name == name:
            return tag
    return None
