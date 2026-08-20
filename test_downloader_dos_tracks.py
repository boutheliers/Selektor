from services.downloader import DownloaderService

servicio = DownloaderService(carpeta="downloads_test2")

CASOS = [
    (2, "Jeff Bennett", "Blind Folded", "https://www.youtube.com/watch?v=6HfUGwB--6s"),
    (50, "DOM", "Snake Totem", "https://www.youtube.com/watch?v=QWhTgNGWEus"),
]

for track_id, artist, title, url in CASOS:
    print(f"--- [{track_id}] {artist} - {title} ---")
    resultado = servicio.procesar_track(track_id, artist, title, url)
    if resultado is None:
        print("FALLO: no se pudo descargar")
    else:
        for k, v in resultado.items():
            print(f"  {k}: {v!r}")
    print()

print("SCRIPT TERMINADO")