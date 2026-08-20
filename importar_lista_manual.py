from services.youtube import YouTubeService
from database.repository import TrackRepository


def importar_lista_manual(texto):
    """
    texto: bloque con una linea por track, formato 'Artista - Titulo'.
    Busca cada linea en YouTube y la guarda en la BD. Pensado para
    playlists ajenas (Spotify, Apple Music, lo que sea) que copias
    a mano, ya que no hay forma automatica y legitima de leerlas.
    """

    youtube = YouTubeService()
    repo = TrackRepository()
    repo.initialize()

    lineas = [l.strip() for l in texto.strip().split("\n") if l.strip()]

    print(f"Procesando {len(lineas)} lineas...")
    print()

    nuevos = 0
    sin_match = []

    for linea in lineas:
        print(f"Buscando: {linea} ...", end=" ", flush=True)

        candidatos = youtube.buscar_track(linea, num_resultados=1)

        if not candidatos:
            print("SIN RESULTADOS")
            sin_match.append(linea)
            continue

        track = candidatos[0]

        if repo.save(track):
            nuevos += 1
            print(f"OK (nuevo) -> {track.youtube_url}")
        else:
            print(f"OK (ya existia / enriquecido) -> {track.youtube_url}")

    print()
    print("=" * 60)
    print(f"Nuevos en la BD: {nuevos}/{len(lineas)}")
    if sin_match:
        print("Sin resultado en YouTube:")
        for l in sin_match:
            print(f"  - {l}")


if __name__ == "__main__":
    print("Pega la lista de tracks, uno por linea, formato 'Artista - Titulo'.")
    print("Cuando termines, deja una linea vacia y pulsa Enter.")
    print()

    lineas_entrada = []
    while True:
        linea = input()
        if not linea.strip():
            break
        lineas_entrada.append(linea)

    importar_lista_manual("\n".join(lineas_entrada))