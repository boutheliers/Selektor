import yt_dlp


url = input("Pega la URL de la playlist:\n").strip()


playlist_opts = {
    "extract_flat": True,
    "quiet": True,
    "ignoreerrors": True,
}


video_opts = {
    "quiet": True,
    "ignoreerrors": True,
    "skip_download": True,
}


print("\nLeyendo playlist...\n")


# ---------------------------------------------------------
# 1. Obtener solamente los vídeos de la playlist
# ---------------------------------------------------------

with yt_dlp.YoutubeDL(playlist_opts) as ydl:

    info = ydl.extract_info(url, download=False)

    if not info or "entries" not in info:
        raise Exception("La URL no es una playlist válida.")

    entries = info["entries"]


print(f"Vídeos encontrados en la playlist: {len(entries)}\n")


# ---------------------------------------------------------
# 2. Obtener metadatos vídeo por vídeo
# ---------------------------------------------------------

with yt_dlp.YoutubeDL(video_opts) as ydl:

    for position, entry in enumerate(entries, start=1):

        if not entry:
            print(f"{position}. [NO DISPONIBLE]")
            continue

        video_id = entry.get("id")

        if not video_id:
            print(f"{position}. [SIN ID]")
            continue

        video_url = f"https://www.youtube.com/watch?v={video_id}"

        try:

            video = ydl.extract_info(
                video_url,
                download=False
            )

        except Exception as e:

            print(
                f"{position}. {video_id} "
                f"-> NO DISPONIBLE"
            )

            continue

        if not video:
            print(
                f"{position}. {video_id} "
                f"-> SIN METADATOS"
            )
            continue

        print("=" * 60)

        print(f"POSICIÓN: {position}")
        print(f"ID: {video.get('id')}")
        print(f"Título: {video.get('title')}")
        print(f"Canal: {video.get('channel')}")
        print(f"Uploader: {video.get('uploader')}")

        print(f"Artista: {video.get('artist')}")
        print(f"Álbum: {video.get('album')}")
        print(f"Track: {video.get('track')}")

        print(f"Año: {video.get('release_year')}")
        print(f"Fecha: {video.get('release_date')}")

        print(f"Descripción: {video.get('description')}")

        print(f"URL: {video_url}")

        print("=" * 60)