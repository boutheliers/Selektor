import yt_dlp

urls = [
    "https://www.youtube.com/watch?v=QWhTgNGWEus",
    "https://www.youtube.com/watch?v=nmhNifDov7Q",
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
        print(f"URL:          {url}")
        print(f"TITLE:        {info.get('title')}")
        print(f"ARTIST:       {info.get('artist')}")
        print(f"CREATOR:      {info.get('creator')}")
        print(f"TRACK:        {info.get('track')}")
        print(f"ALBUM:        {info.get('album')}")
        print(f"CHANNEL:      {info.get('channel')}")
        print(f"UPLOADER:     {info.get('uploader')}")
        print(f"RELEASE_YEAR: {info.get('release_year')}")
        print(f"RELEASE_DATE: {info.get('release_date')}")
        print("=" * 70)