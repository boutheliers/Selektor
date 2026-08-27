from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path


@dataclass
class Track:

    # Identificador en la base de datos (None si el track todavía no
    # se ha guardado / no viene de una consulta a la BD).
    id: int | None = None

    # Identidad
    artist: str = ""
    title: str = ""
    version: str = ""

    # Lanzamiento
    album: str = ""
    label: str = ""
    catalog: str = ""
    year: int | None = None
    release_date: str = ""

    # Clasificación musical
    genre: str = ""
    style: str = ""
    substyle: str = ""

    # Información técnica del audio
    bpm: float | None = None
    key: str = ""
    duration: float | None = None
    bitrate: int | None = None
    sample_rate: int | None = None
    audio_format: str = ""

    # Procedencia
    source: str = ""
    country: str = ""
    channel: str = ""

    # URLs
    youtube_url: str = ""
    soundcloud_url: str = ""
    discogs_url: str = ""
    musicbrainz_url: str = ""
    bandcamp_url: str = ""
    spotify_url: str = ""

    # Identificadores externos
    musicbrainz_id: str = ""
    discogs_id: str = ""

    # Biblioteca local
    downloaded: bool = False
    file_path: str = ""
    cover_path: str = ""

    # Organización personal
    tags: list[str] = field(default_factory=list)
    notes: str = ""
    rating: int | None = None
    favorite: bool = False

    # Fechas internas
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    last_played: datetime | None = None

    def display_name(self):
        """
        Devuelve el nombre completo del track.
        """

        name = self.artist

        if self.artist and self.title:
            name += " - "

        name += self.title

        if self.version:
            name += f" ({self.version})"

        return name

    def add_tag(self, tag):
        """
        Añade una etiqueta si todavía no existe.
        """

        if tag not in self.tags:
            self.tags.append(tag)

    def remove_tag(self, tag):
        """
        Elimina una etiqueta.
        """

        if tag in self.tags:
            self.tags.remove(tag)

    def has_tag(self, tag):
        """
        Comprueba si el track tiene una determinada etiqueta.
        """

        return tag in self.tags

    def has_audio(self):
        """
        Comprueba si existe físicamente el archivo de audio.
        """

        if not self.file_path:
            return False

        return Path(self.file_path).is_file()