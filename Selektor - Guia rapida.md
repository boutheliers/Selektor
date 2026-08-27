# Selektor — Guía rápida

Selektor te ayuda a construir tu biblioteca musical: importas canciones desde YouTube o Spotify, rellena automáticamente el sello, año, género, etc. desde Discogs y MusicBrainz, descarga el audio para tenerlo listo para pinchar, y organizas cada canción a tu gusto con valoración, favoritos, tags y notas.

## Novedades de la V2

Si ya conocías Selektor de antes, esto es lo que ha cambiado:

- **Ficha de cada track** — doble clic en cualquier canción para valorarla con estrellas, marcarla como favorita, ponerle tags y escribir notas.
- **Filtro por tags** — además de buscar por texto o filtrar por género, ahora puedes pulsar uno o varios tags para quedarte solo con esas canciones.
- **Un solo botón para actualizarlo todo** — "🔄 Actualizar biblioteca" encadena Discogs, MusicBrainz y (si quieres) la descarga, con una barra de progreso real y un resumen al terminar, en vez de tener que lanzar cada paso por separado y esperar uno a uno.
- **Pestaña "🏠 Inicio"** — un vistazo rápido al abrir la app: cuántos temas tienes, cuántos faltan por enriquecer o descargar, cuántos favoritos, y los últimos añadidos.
- **Diseño nuevo** — tema oscuro, tabla más clara de leer, e icono propio de la app.

## 1. Descargar y abrir

Descarga `Selektor.exe` desde la página de Releases y guárdalo donde quieras (no hace falta instalar nada más).

Al abrirlo por primera vez, es posible que Windows muestre un aviso azul de **"Windows protegió tu PC"**. Es normal — pasa con casi cualquier programa nuevo que no está firmado digitalmente, no significa que tenga ningún virus. Para abrirlo:

1. Haz clic en **"Más información"**.
2. Haz clic en **"Ejecutar de todas formas"**.

La primera vez que abras la app puede tardar unos segundos más de lo normal en aparecer la ventana — es normal, no hace falta hacer nada, solo esperar.

Al abrirse verás primero la pestaña **"🏠 Inicio"**, con un resumen de tu biblioteca (cuántos temas tienes, cuántos faltan por enriquecer o descargar, y tus favoritos). Tu biblioteca de verdad está en la pestaña de al lado, **"Biblioteca"**.

## 2. Importar tus canciones

Tienes tres formas de meter canciones en tu biblioteca:

- **📺 Importar YouTube** — pega la URL de una playlist o de un vídeo suelto.
- **🎧 Importar Spotify** — pega la URL de una playlist tuya. La primera vez se abrirá tu navegador para que inicies sesión en Spotify y autorices el acceso (solo hace falta una vez). Solo funciona con playlists propias o donde colabores — Spotify no deja leer el contenido de playlists ajenas, aunque sean públicas.
- **📋 Pegar lista manual** — si tienes una lista de canciones escrita a mano (una por línea, "Artista - Título"), pégala directamente.

## 3. Organiza y valora tus canciones

Haz **doble clic en cualquier canción** de la tabla para abrir su ficha. Ahí puedes:

- Ponerle de 1 a 5 **estrellas** (o quitarle la valoración).
- Marcarla como **❤ favorita**.
- Marcar/desmarcar **tags** (agrupados por categoría: mood, energía, momento del set, atmósfera), o escribir uno nuevo tuyo si no encuentras el que buscas.
- Escribir **notas** libres, por ejemplo "funciona genial para abrir sesión" o "mezcla bien con X".

Pulsa **Guardar** para que se quede, o **Cancelar** para descartar los cambios.

Una vez que tengas tags puestos, puedes **filtrar la biblioteca por ellos**: pulsa uno o varios chips de tags encima de la tabla (combinar varios deja solo las canciones que tienen TODOS los que hayas marcado) y "Limpiar tags" para quitar el filtro.

## 4. Rellenar los datos automáticamente

La forma más cómoda es el botón **🔄 Actualizar biblioteca**: rellena sello, catálogo, género, estilo, país y año usando Discogs y MusicBrainz a la vez, y al final te pregunta si también quieres descargar el audio pendiente — todo en un solo paso, con una barra de progreso mientras trabaja y un resumen al terminar.

La primera vez que uses Discogs te pedirá un token personal — es gratis y tarda un minuto: entra en [discogs.com/settings/developers](https://www.discogs.com/settings/developers), inicia sesión con tu cuenta (o créate una, es gratis), y pulsa "Generate new token". Copia ese texto y pégalo en la ventana de Selektor cuando te lo pida. MusicBrainz no necesita ningún token, funciona directo.

Si prefieres ir paso a paso, también tienes los botones sueltos **🗂️ Enriquecer (solo Discogs)** y **🌐 Enriquecer (solo MusicBrainz)**.

## 5. Descargar el audio

Si no quieres usar "Actualizar biblioteca" para esto, el botón **⬇️ Descargar pendientes** descarga solo el audio de las canciones que todavía no tengas descargadas.

## 6. Exportar a Excel

Si quieres ver tu biblioteca completa en una hoja de cálculo (para imprimir, compartir, o llevarla a otro programa), usa **📊 Exportar a Excel**. Se genera automáticamente, sin que tengas que indicar dónde guardarlo.

## Dónde vive tu biblioteca

Todo lo que importes se guarda en tu propio ordenador, en tu usuario de Windows — nadie más tiene acceso a tu colección. Si alguna vez necesitas encontrar los archivos a mano (el Excel exportado, por ejemplo), están en:

```
%APPDATA%\Selektor
```

(Puedes pegar esa ruta directamente en el explorador de Windows.)

## ¿Algo no funciona?

Si algo da error o se comporta raro, avisa — cuantos más detalles (qué botón pulsaste, qué mensaje salió) más fácil es arreglarlo.
