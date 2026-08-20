import yt_dlp

urls = [
    "https://www.youtube.com/watch?v=GAX1xB65T7o",  # 35 - People in Motion
    "https://www.youtube.com/watch?v=3QDhIbTcmPc",  # 36 - Life Support Systems
    "https://www.youtube.com/watch?v=2jXEkG_RUQ4",  # 42 - Orchestron
    "https://www.youtube.com/watch?v=vDw9quQjIAE",  # 43 - Orchestron Estrato Aurora Remix
]

ydl_opts = {
    "quiet": True,
    "ignoreerrors": True,
    "noplaylist": True,
}

with yt_dlp.YoutubeDL(ydl_opts) as ydl:
    for url in urls:
        info = ydl.extract_info(url, download=False)
        print("=" * 70)
        print(f"URL:       {url}")
        if info is None:
            print("No disponible")
            continue
        print(f"TITLE:     {info.get('title')}")
        print(f"TRACK:     {info.get('track')}")
        print(f"ARTIST:    {info.get('artist')}")
        print(f"CREATOR:   {info.get('creator')}")
        print(f"ALBUM_ARTIST: {info.get('album_artist')}")
        print(f"CHANNEL:   {info.get('channel')}")
        print(f"UPLOADER:  {info.get('uploader')}")
        print(f"ALBUM:     {info.get('album')}")
        print("=" * 70)