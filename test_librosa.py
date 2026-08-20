import numpy as np
import librosa

print(f"librosa version: {librosa.__version__}")

# Generamos un "click track" sintetico a 128 BPM (nada de red ni archivos)
sr = 22050
bpm_real = 128
duracion_seg = 10

intervalo = 60.0 / bpm_real
tiempos_click = np.arange(0, duracion_seg, intervalo)

audio = np.zeros(int(sr * duracion_seg))
for t in tiempos_click:
    idx = int(t * sr)
    if idx < len(audio):
        audio[idx:idx + 200] += np.random.randn(min(200, len(audio) - idx)) * 0.5

print("Analizando tempo...")
tempo, beats = librosa.beat.beat_track(y=audio, sr=sr)
tempo_valor = float(tempo) if np.isscalar(tempo) else float(tempo[0])

print(f"BPM real: {bpm_real}")
print(f"BPM detectado: {tempo_valor:.1f}")
print(f"Beats detectados: {len(beats)}")

print()
print("Analizando tonalidad (chroma)...")
chroma = librosa.feature.chroma_stft(y=audio, sr=sr)
print(f"chroma shape: {chroma.shape}")

print()
print("TODO OK: librosa funciona correctamente en este sistema")