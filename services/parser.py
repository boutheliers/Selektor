import re


def parse_title(title):
    """
    Intenta separar un título en:
    artista, tema y versión.
    """

    artist = ""
    track = title
    version = ""

    # Cambiar guiones raros por uno normal
    title = (
        title.replace("–", "-")
             .replace("—", "-")
             .replace("−", "-")
    )

    # Buscar versión entre paréntesis
    match = re.search(r"\((.*?)\)", title)

    if match:
        version = match.group(1).strip()
        title = re.sub(r"\(.*?\)", "", title).strip()

    # Separar artista y tema
    if " - " in title:
        artist, track = title.split(" - ", 1)
    else:
        track = title

    return {
        "artist": artist.strip(),
        "track": track.strip(),
        "version": version.strip()
    }