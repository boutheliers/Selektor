import os
import glob
import numpy as np
import librosa
import yt_dlp
from mutagen.mp3 import MP3

PERFIL_MAYOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
PERFIL_MENOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
NOTAS = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

CARPETA_DESCARGAS = "downloads"

CARACTERES_PROHIBIDOS = '<>:"/\\|?*'


class DownloaderService:
    """
    Descarga el audio de un track de YouTube, lo convierte a mp3 con
    ffmpeg, y analiza bpm/key con librosa.

    Requiere ffmpeg instalado y en el PATH, y un runtime JS (deno) +
    remote_components=ejs:github para poder descargar de YouTube
    en 2026 sin recibir 403 (ver notas de la sesion).
    """

    def __init__(self, carpeta=CARPETA_DESCARGAS):
        self.carpeta = carpeta
        os.makedirs(self.carpeta, exist_ok=True)

        # Motivo del ultimo fallo de descarga, para que quien llama
        # pueda decir POR QUE fallo un track en vez de un "FALLO"
        # pelado que no permite arreglar nada.
        self.ultimo_error = ""

    @staticmethod
    def _nombre_archivo(track_id, artist, title):
        base = f"{artist} - {title}" if artist else title
        base = "".join(c for c in base if c not in CARACTERES_PROHIBIDOS).strip()
        return f"{track_id:04d} - {base}"

    def descargar_audio(self, track_id, artist, title, youtube_url):
        """
        Descarga y convierte a mp3. Devuelve la ruta del archivo, o
        None si fallo. Si el archivo ya existe (por nombre), no
        vuelve a descargar.
        """
        self.ultimo_error = ""

        nombre_base = self._nombre_archivo(track_id, artist, title)
        ruta_esperada = os.path.join(self.carpeta, f"{nombre_base}.mp3")

        if os.path.exists(ruta_esperada):
            return ruta_esperada

        ydl_opts = {
            "format": "bestaudio/best",
            "outtmpl": os.path.join(self.carpeta, f"{nombre_base}.%(ext)s"),
            "remote_components": {"ejs:github"},
            "extractor_args": {"youtube": {"player_client": ["mweb"]}},
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "320",
            }],
            "quiet": True,
            # ignoreerrors=False A PROPOSITO: con True, yt-dlp se traga
            # el error, no lanza nada y devuelve None -- el motivo real
            # ("Video unavailable", "Private video", "Sign in to
            # confirm your age"...) se pierde y aqui solo quedaba un
            # "FALLO" sin explicacion. Descargamos de uno en uno, asi
            # que no hay lote que proteger: preferimos la excepcion.
            "ignoreerrors": False,
            "no_warnings": True,
        }

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(youtube_url, download=True)
        except Exception as e:
            self.ultimo_error = str(e).strip().replace("\n", " ")
            return None

        if info is None:
            self.ultimo_error = (
                "YouTube no devolvió información del vídeo "
                "(puede estar privado, borrado o bloqueado por región)"
            )
            return None

        if os.path.exists(ruta_esperada):
            return ruta_esperada

        # Red de seguridad: el audio puede haberse guardado con un
        # nombre ligeramente distinto al esperado (yt-dlp aplica su
        # propia limpieza de caracteres encima de la nuestra). Antes
        # eso se reportaba como fallo aunque el mp3 estuviera ahi.
        candidatos = glob.glob(os.path.join(self.carpeta, f"{track_id:04d} - *.mp3"))
        if candidatos:
            return candidatos[0]

        self.ultimo_error = (
            "la descarga terminó sin error pero no apareció el mp3 "
            "(suele ser ffmpeg: comprueba que está instalado y en el PATH)"
        )
        return None

    @staticmethod
    def _detectar_key(chroma_promedio):
        mejor_score = -np.inf
        mejor_key = ""
        for i in range(12):
            s_mayor = np.corrcoef(chroma_promedio, np.roll(PERFIL_MAYOR, i))[0, 1]
            if s_mayor > mejor_score:
                mejor_score, mejor_key = s_mayor, f"{NOTAS[i]} major"
            s_menor = np.corrcoef(chroma_promedio, np.roll(PERFIL_MENOR, i))[0, 1]
            if s_menor > mejor_score:
                mejor_score, mejor_key = s_menor, f"{NOTAS[i]} minor"
        return mejor_key

    def analizar_audio(self, ruta_mp3):
        """
        Devuelve un dict con bpm, key, duration, bitrate, sample_rate,
        audio_format. No lanza excepcion si algo falla parcialmente:
        devuelve lo que haya podido calcular, con None/"" en lo demas.
        """
        resultado = {
            "bpm": None, "key": "", "duration": None,
            "bitrate": None, "sample_rate": None, "audio_format": "mp3",
        }

        try:
            audio_mp3 = MP3(ruta_mp3)
            resultado["duration"] = round(audio_mp3.info.length, 1)
            resultado["bitrate"] = audio_mp3.info.bitrate // 1000
            resultado["sample_rate"] = audio_mp3.info.sample_rate
        except Exception as e:
            print(f"    [error leyendo metadatos de audio: {e}]")

        try:
            y, sr = librosa.load(ruta_mp3, sr=None)

            tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
            resultado["bpm"] = round(float(tempo) if np.isscalar(tempo) else float(tempo[0]), 1)

            chroma = librosa.feature.chroma_cqt(y=y, sr=sr)
            chroma_promedio = np.mean(chroma, axis=1)
            resultado["key"] = self._detectar_key(chroma_promedio)

        except Exception as e:
            print(f"    [error analizando audio con librosa: {e}]")

        return resultado

    def procesar_track(self, track_id, artist, title, youtube_url):
        """
        Descarga + analiza. Devuelve un dict listo para pasar a
        repository.enriquecer_campos(track_id, ...), o None si la
        descarga fallo (no se pudo obtener el audio en absoluto).
        """
        ruta = self.descargar_audio(track_id, artist, title, youtube_url)
        if ruta is None:
            return None

        analisis = self.analizar_audio(ruta)
        analisis["file_path"] = ruta
        analisis["downloaded"] = True

        return analisis
