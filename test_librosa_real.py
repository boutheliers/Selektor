import numpy as np
import librosa

PERFIL_MAYOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
PERFIL_MENOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
NOTAS = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def detectar_key(chroma_promedio):
    mejor_score = -np.inf
    mejor_key = None
    for i in range(12):
        s_mayor = np.corrcoef(chroma_promedio, np.roll(PERFIL_MAYOR, i))[0, 1]
        if s_mayor > mejor_score:
            mejor_score, mejor_key = s_mayor, f"{NOTAS[i]} major"
        s_menor = np.corrcoef(chroma_promedio, np.roll(PERFIL_MENOR, i))[0, 1]
        if s_menor > mejor_score:
            mejor_score, mejor_key = s_menor, f"{NOTAS[i]} minor"
    return mejor_key, mejor_score


RUTA = "downloads_test/Blind Folded.mp3"

print("Cargando audio...")
y, sr = librosa.load(RUTA, sr=None)
print(f"Duracion cargada: {len(y) / sr:.1f} segundos, sample rate: {sr} Hz")

print()
print("Detectando tempo...")
tempo, beats = librosa.beat.beat_track(y=y, sr=sr)
tempo_valor = float(tempo) if np.isscalar(tempo) else float(tempo[0])
print(f"BPM detectado: {tempo_valor:.1f}")
print(f"Beats detectados: {len(beats)}")

print()
print("Detectando tonalidad...")
chroma = librosa.feature.chroma_cqt(y=y, sr=sr)
chroma_promedio = np.mean(chroma, axis=1)
key, score = detectar_key(chroma_promedio)
print(f"Key detectada: {key} (score={score:.3f})")