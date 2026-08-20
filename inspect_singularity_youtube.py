import yt_dlp

PLAYLIST_URL = "https://www.youtube.com/playlist?list=PL2e0rJAQx_LkNGpXIsXzm8bIvJsYaCJuj"

opts = {
    "extract_flat": False,
    "quiet": True,
    "ignoreerrors": True,
}

with yt_dlp.YoutubeDL(opts) as ydl:

    info = ydl.extract_info(PLAYLIST_URL, download=False)

    for position, video in enumerate(info.get("entries", []), start=1):

        if not video:
            continue

        title = video.get("title", "")

        if title and "Singularity" in title:

            print("=" * 70)
            print(f"POSICIÓN: {position}")
            print(f"ID:       {video.get('id')}")
            print(f"TÍTULO:   {video.get('title')}")
            print(f"ARTISTA:  {video.get('artist')}")
            print(f"ÁLBUM:    {video.get('album')}")
            print(f"TRACK:    {video.get('track')}")
            print(f"AÑO:      {video.get('release_year')}")
            print(f"CANAL:    {video.get('channel')}")
            print(f"UPLOADER: {video.get('uploader')}")
            print("=" * 70)