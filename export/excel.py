from core.paths import get_output_dir
import os
import pandas as pd


def _formatear_fecha(valor):
    """
    Convierte 'YYYYMMDD' (formato que devuelve YouTube) a 'YYYY-MM-DD'
    para que se lea como fecha en el Excel y no como un numero suelto.
    Si no tiene ese formato exacto, se deja tal cual.
    """

    if valor and len(valor) == 8 and valor.isdigit():
        return f"{valor[0:4]}-{valor[4:6]}-{valor[6:8]}"

    return valor


def _construir_dataframe(tracks):

    datos = []

    for track in tracks:

        datos.append({
            "Artista": track.artist,
            "Tema": track.title,
            "Versión": track.version,
            "Álbum": track.album,
            "Label": track.label,
            "Catálogo": track.catalog,
            "Año": track.year,
            "Fecha de lanzamiento": _formatear_fecha(track.release_date),
            "Género": track.genre,
            "Estilo": track.style,
            "País": track.country,
            "Canal": track.channel,
            "YouTube": track.youtube_url,
            "SoundCloud": track.soundcloud_url,
            "Discogs": track.discogs_url,
            "MusicBrainz": track.musicbrainz_url,
            "BPM": track.bpm,
            "Key": track.key,
            "Duración": track.duration,
            "Formato": track.audio_format,
            "Descargado": track.downloaded,
            "Tags": ", ".join(track.tags),
            "Notas": track.notes,
            "Favorito": track.favorite,
            "Rating": track.rating
        })

    return pd.DataFrame(datos)


def _guardar(tracks, ruta):

    os.makedirs("output", exist_ok=True)

    df = _construir_dataframe(tracks)

    df.to_excel(ruta, index=False)

    return ruta


def save_playlist(tracks):
    """
    Guarda SOLO los tracks indicados (normalmente, los de la
    playlist importada en esta ejecucion) en output/playlist.xlsx.
    """

    return _guardar(tracks, str(get_output_dir() / "playlist.xlsx"))


def save_library(tracks):
    """
    Guarda la biblioteca completa (todo lo que hay en la base de
    datos) en output/biblioteca.xlsx.
    """

    return _guardar(tracks, str(get_output_dir() / "biblioteca.xlsx"))
