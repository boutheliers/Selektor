# Selektor — Guía rápida

Selektor te ayuda a construir tu biblioteca musical: importas canciones desde YouTube o Spotify, rellena automáticamente el sello, año, género, etc. desde Discogs y MusicBrainz, y descarga el audio para tenerlo listo para pinchar.

## 1. Descargar y abrir

Descarga `Selektor.exe` desde la página de Releases y guárdalo donde quieras (no hace falta instalar nada más).

Al abrirlo por primera vez, es posible que Windows muestre un aviso azul de **"Windows protegió tu PC"**. Es normal — pasa con casi cualquier programa nuevo que no está firmado digitalmente, no significa que tenga ningún virus. Para abrirlo:

1. Haz clic en **"Más información"**.
2. Haz clic en **"Ejecutar de todas formas"**.

La primera vez que abras la app puede tardar unos segundos más de lo normal en aparecer la ventana — es normal, no hace falta hacer nada, solo esperar.

## 2. Importar tus canciones

Tienes tres formas de meter canciones en tu biblioteca:

- **Importar YouTube** — pega la URL de una playlist o de un vídeo suelto.
- **Importar Spotify** — pega la URL de una playlist tuya. La primera vez se abrirá tu navegador para que inicies sesión en Spotify y autorices el acceso (solo hace falta una vez).
- **Pegar lista manual** — si tienes una lista de canciones escrita a mano (una por línea, "Artista - Título"), pégala directamente.

## 3. Rellenar los datos automáticamente

Con las canciones ya en tu biblioteca, usa:

- **Enriquecer (Discogs)** — rellena sello, catálogo, género, estilo, país y año. La primera vez te pedirá un token personal de Discogs — es gratis y tarda un minuto: entra en [discogs.com/settings/developers](https://www.discogs.com/settings/developers), inicia sesión con tu cuenta (o créate una, es gratis), y pulsa "Generate new token". Copia ese texto y pégalo en la ventana de Selektor cuando te lo pida.
- **Enriquecer (MusicBrainz)** — lo mismo, pero con otra base de datos distinta. No necesita ningún token, funciona directo.

No hace falta usar los dos — puedes probar uno, el otro, o ambos para tener más datos rellenados.

## 4. Descargar el audio

Cuando quieras tener el archivo de audio en tu ordenador, usa **Descargar pendientes**. Descarga las canciones que todavía no tengas descargadas.

## 5. Exportar a Excel

Si quieres ver tu biblioteca completa en una hoja de cálculo (para imprimir, compartir, o llevarla a otro programa), usa **Exportar a Excel**. Se genera automáticamente, sin que tengas que indicar dónde guardarlo.

## Dónde vive tu biblioteca

Todo lo que importes se guarda en tu propio ordenador, en tu usuario de Windows — nadie más tiene acceso a tu colección. Si alguna vez necesitas encontrar los archivos a mano (el Excel exportado, por ejemplo), están en:

```
%APPDATA%\Selektor
```

(Puedes pegar esa ruta directamente en el explorador de Windows.)

## ¿Algo no funciona?

Si algo da error o se comporta raro, avisa — cuantos más detalles (qué botón pulsaste, qué mensaje salió) más fácil es arreglarlo.
