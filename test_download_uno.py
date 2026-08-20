import os
import yt_dlp
from mutagen.mp3 import MP3

URL = "https://www.youtube.com/watch?v=6HfUGwB--6s"  # Jeff Bennett - Blind Folded

os.makedirs("downloads_test", exist_ok=True)

ydl_opts = {
    "format": "bestaudio/best",
    "outtmpl": "downloads_test/%(title)s.%(ext)s",
    "remote_components": {"ejs:github"},
    "extractor_args": {
        "youtube": {
            "player_client": ["mweb"],
        },
    },
    "postprocessors": [{
        "key": "FFmpegExtractAudio",
        "preferredcodec": "mp3",
        "preferredquality": "192",
    }],
}

print("Descargando y convirtiendo con ffmpeg...")

with yt_dlp.YoutubeDL(ydl_opts) as ydl:
    info = ydl.extract_info(URL, download=True)
    ruta_esperada = ydl.prepare_filename(info)
    # el postprocesador cambia la extension a .mp3
    ruta_mp3 = os.path.splitext(ruta_esperada)[0] + ".mp3"

print()
print(f"Archivo esperado: {ruta_mp3}")
print(f"Existe: {os.path.exists(ruta_mp3)}")

if os.path.exists(ruta_mp3):
    tamano_mb = os.path.getsize(ruta_mp3) / (1024 * 1024)
    print(f"Tamano: {tamano_mb:.2f} MB")

    audio = MP3(ruta_mp3)
    print(f"Duracion: {audio.info.length:.1f} segundos")
    print(f"Bitrate: {audio.info.bitrate // 1000} kbps")
    print(f"Sample rate: {audio.info.sample_rate} Hz")