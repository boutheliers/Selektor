import yt_dlp
from models.track import Track
from services.parser import parse_title


def limpiar_artista(cadena):
    """
    YouTube a veces repite el mismo credito de dos formas dentro del
    mismo campo 'artist': un combo tipo "A/ B" seguido de "A" y "B"
    por separado (ej: "Frank De Wulf/ Dj HMC, Frank De Wulf, Dj HMC").

    Si un segmento separado por "/" esta compuesto enteramente por
    nombres que ya aparecen sueltos en la misma lista, ese segmento
    combinado sobra y se descarta.

    No toca casos donde no hay ningun combo "/" redundante (ej. dos
    nombres distintos separados solo por comas): eso puede ser un
    alias real del mismo artista o dos colaboradores genuinos, y no
    hay forma fiable de distinguirlo solo con texto.
    """

    if not cadena:
        return cadena

    partes = [p.strip() for p in cadena.split(",")]
    individuales = {p for p in partes if "/" not in p}

    resultado = []

    for p in partes:
        sub = [s.strip() for s in p.split("/")]
        if len(sub) > 1 and all(s in individuales for s in sub):
            continue
        if p not in resultado:
            resultado.append(p)

    return ", ".join(resultado)


class YouTubeService:
    """
    Servicio encargado de obtener informacion de YouTube: playlists
    completas o busquedas de texto sueltas. Ambos caminos comparten
    la misma logica de extraccion de metadatos (_procesar_video).
    """

    def __init__(self):
        self.ydl_opts = {
            "extract_flat": False,
            "quiet": True,
            "ignoreerrors": True,
            "noplaylist": False,
        }

    def _procesar_video(self, video):
        """
        Convierte un 'video' crudo de yt-dlp (de una playlist o de
        una busqueda) en un Track. Devuelve None si el video no es
        valido (eliminado, no disponible, etc.).
        """

        if not video:
            return None

        title = video.get("title", "") or ""

        artist = limpiar_artista(video.get("artist") or "")
        track_title = video.get("track") or ""
        album = video.get("album") or ""
        year = video.get("release_year")
        release_date = video.get("release_date") or ""

        parsed = parse_title(title)

        if not artist:
            artist = parsed["artist"]
        if not track_title:
            track_title = parsed["track"]

        version = parsed["version"]

        if track_title and version:
            suffix = f" ({version})"
            if track_title.endswith(suffix):
                track_title = track_title[:-len(suffix)].strip()

        return Track(
            artist=artist.strip(),
            title=(track_title or title).strip(),
            version=version.strip(),
            album=album.strip(),
            year=year,
            release_date=release_date,
            youtube_url=f"https://www.youtube.com/watch?v={video.get('id', '')}",
            channel=video.get("channel", "") or "",
            source="youtube",
        )

    def get_playlist(self, url):
        """
        Extrae tracks desde una URL de YouTube. Acepta tanto una
        playlist completa (varios 'entries') como un video suelto
        (sin 'entries', el dict del video directamente) -- en ese
        caso se trata como una "playlist" de un solo track.
        """

        tracks = []

        with yt_dlp.YoutubeDL(self.ydl_opts) as ydl:

            info = ydl.extract_info(url, download=False)

            if not info:
                raise Exception("No se pudo leer la URL.")

            entradas = info["entries"] if "entries" in info else [info]

            for video in entradas:
                track = self._procesar_video(video)
                if track:
                    tracks.append(track)

        return tracks

    def buscar_track(self, consulta, num_resultados=1):
        """
        Busca 'consulta' en YouTube (busqueda de texto, no una
        playlist) y devuelve una lista de Track candidatos, usando
        la misma extraccion de metadatos que get_playlist().
        """

        tracks = []

        with yt_dlp.YoutubeDL(self.ydl_opts) as ydl:

            info = ydl.extract_info(f"ytsearch{num_resultados}:{consulta}", download=False)

            entries = (info or {}).get("entries", [])

            for video in entries:
                track = self._procesar_video(video)
                if track:
                    tracks.append(track)

        return tracks
