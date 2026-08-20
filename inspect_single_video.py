import yt_dlp


url = "https://www.youtube.com/watch?v=QWhTgNGWEus"


ydl_opts = {
    "quiet": True,
}


with yt_dlp.YoutubeDL(ydl_opts) as ydl:

    info = ydl.extract_info(url, download=False)

    fields = [
        "id",
        "title",
        "channel",
        "uploader",
        "artist",
        "album",
        "track",
        "release_year",
        "release_date",
        "description",
        "categories",
        "tags",
    ]

    print("=" * 70)
    print("METADATOS DEL VÍDEO")
    print("=" * 70)

    for field in fields:
        print(f"{field}: {info.get(field)}")