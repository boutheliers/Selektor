# Checklist de pruebas manuales — Selektor V2

Esta checklist complementa a la batería de 230 tests automáticos: los tests
cubren la lógica por dentro (con red y servicios simulados), pero no pueden
ver si algo se ve mal, si un flujo real contra YouTube/Spotify/Discogs/
MusicBrainz funciona de principio a fin, o si algo "se siente raro" al
usarlo de verdad. Para eso está esta checklist.

Márcala según vayas probando. Si algo falla, apunta qué pasó exactamente
(mensaje de error, captura si puedes) y pásamelo — lo investigamos.

## Antes de empezar

- [ ] Arranca la app desde código fuente con `lanzar_gui.bat` (así ves los
      cambios más recientes; el `.exe` de `dist/` es una foto fija del
      momento en que lo reempaquetamos).
- [ ] Ten a mano tu token de Discogs (o prepárate para pegarlo cuando la
      app lo pida — se consigue en discogs.com/settings/developers).
- [ ] Conexión a internet activa (varias secciones de abajo son online).
- [ ] Idealmente, prueba primero sobre una copia de tu `database/tracks.db`
      real (o anota los tracks de prueba que crees para poder borrarlos
      después) — así no ensucias tu biblioteca real con basura de pruebas.

---

## 1. Pestaña Inicio

- [ ] Al abrir la app, la primera pestaña visible es "🏠 Inicio".
- [ ] Las 4 tarjetas (Temas en la biblioteca / Pendientes de enriquecer /
      Pendientes de descargar / Favoritos) muestran números que cuadran
      con lo que ves luego en la pestaña Biblioteca.
- [ ] "Últimos añadidos" muestra como máximo 8 tracks, el más reciente
      arriba del todo.
- [ ] Si en algún momento la biblioteca está vacía, aparece el mensaje
      "Todavía no hay tracks en la biblioteca...".

## 2. Filtros de la Biblioteca

- [ ] Escribir algo en "Buscar por artista o título..." reduce la tabla a
      los tracks que coinciden (probar con mayúsculas/minúsculas mezcladas
      — no debería importar).
- [ ] Borrar el texto de búsqueda vuelve a mostrar todo.
- [ ] El desplegable de género filtra correctamente; "Todos los géneros"
      no filtra nada.
- [ ] Pulsar un chip de tag dejar solo los tracks con ese tag.
- [ ] Pulsar un SEGUNDO chip a la vez deja solo los tracks que tienen
      AMBOS tags (no basta con tener uno de los dos).
- [ ] "Limpiar tags" desmarca todos los chips y vuelve a mostrar todo.
- [ ] El contador de abajo ("X de Y tracks") se actualiza bien con cada
      filtro.

## 3. Tabla de la Biblioteca

- [ ] Las columnas ★ y ❤ muestran estrellas/corazón solo en los tracks
      que tienen rating/favorito puestos.
- [ ] La columna "Estado" muestra "Pendiente" / "Enriquecido" /
      "Descargado" de forma coherente con cada track.
- [ ] Las filas alternan color (una sí, una no) y se leen bien con el
      tema oscuro.
- [ ] Se puede ordenar la tabla pulsando en la cabecera de una columna
      (por ejemplo, ordenar por Año o por BPM).

## 4. Ficha de track (doble clic en una fila)

- [ ] Doble clic en un track abre su ficha, con el título, álbum, label,
      género/estilo/BPM/key y el estado (descargado o no) arriba.
- [ ] Si el track tiene `youtube_url`, aparece el enlace "Abrir en
      YouTube" y al pulsarlo abre el navegador.
- [ ] Poner una valoración (pulsar la 3ª estrella, por ejemplo) rellena
      3 estrellas; "Quitar valoración" las vacía todas.
- [ ] Marcar/desmarcar "❤ Favorito" funciona.
- [ ] Los tags ya asignados al track salen marcados; marcar/desmarcar
      tags del catálogo funciona.
- [ ] Escribir un tag nuevo en "Nuevo tag personalizado..." y pulsar
      Enter (o el botón "Añadir tag") lo añade marcado, en su propia
      categoría "Otros".
- [ ] Escribir algo en "Notas" y guardar.
- [ ] Pulsar "Guardar" cierra la ficha y, al reabrir el mismo track,
      todos los cambios (rating, favorito, tags, notas) siguen ahí.
- [ ] Pulsar "Cancelar" (tras cambiar algo) NO guarda nada — al reabrir,
      el track sigue como estaba antes.
- [ ] Volver a la pestaña Inicio: las tarjetas de estadísticas (sobre
      todo "Favoritos") reflejan el cambio que acabas de hacer.

## 5. Importar desde YouTube (online)

- [ ] "📺 Importar YouTube" con la URL de una playlist real (usa una
      pequeña, de 3-5 vídeos, para que sea rápido) muestra el progreso en
      el panel de log de abajo.
- [ ] Al terminar, los tracks nuevos aparecen en la Biblioteca con
      artista/título extraídos correctamente (si YouTube no da metadatos
      musicales, el parser de respaldo separa "Artista - Título" del
      título del vídeo).
- [ ] Volver a importar la MISMA playlist no duplica los tracks (deben
      quedar tal cual, como mucho "enriquecidos" si había huecos).

## 6. Importar desde Spotify (online)

- [ ] Si es la primera vez, "🎧 Importar Spotify" abre el navegador para
      hacer login y autorizar la app — tras autorizar, vuelve solo a
      Selektor.
- [ ] Con una playlist TUYA (propia o donde colabores — Spotify no deja
      leer el contenido de playlists ajenas), se importan los tracks
      (solo metadatos: artista/título/álbum, sin audio).
- [ ] Con una playlist que NO es tuya ni colaboras, debería salir un
      mensaje de error claro explicando que Spotify no permite leer esa
      playlist (no un fallo silencioso ni un crash).

## 7. Importar lista manual

- [ ] "📋 Pegar lista manual" con varias líneas tipo `Artista - Título`
      (una por línea) crea un track por línea.

## 8. Actualizar biblioteca (pipeline unificado) — online

- [ ] Pulsar "🔄 Actualizar biblioteca": si no hay token de Discogs
      guardado, lo pide primero.
- [ ] Aparece la pregunta de si también quieres descargar el audio
      pendiente — probar una vez que SÍ y otra vez que NO.
- [ ] Mientras corre, la barra de progreso avanza y la etiqueta indica en
      qué fase está (Discogs, luego MusicBrainz, luego Descargando si
      dijiste que sí).
- [ ] Al terminar, sale un resumen final (Discogs — encontrados: X/Y,
      MusicBrainz — encontrados: X/Y, y Descargados: X/Y si tocaba).
- [ ] Tras esto, revisa algunos tracks: los que antes estaban "Pendiente"
      ahora deberían tener label/género/país rellenos (si Discogs o
      MusicBrainz encontraron algo) y su "Estado" haber avanzado.
- [ ] Los botones de acción están deshabilitados mientras corre, y se
      vuelven a habilitar al terminar.

## 9. Enriquecer solo Discogs / solo MusicBrainz (botones sueltos)

- [ ] "🗂️ Enriquecer (solo Discogs)" funciona igual que la parte
      correspondiente del pipeline unificado, pero sin tocar MusicBrainz
      ni descargar nada.
- [ ] "🌐 Enriquecer (solo MusicBrainz)" igual, solo esa fuente.

## 10. Descargar pendientes (botón suelto)

- [ ] "⬇️ Descargar pendientes" pide confirmación (avisa de que puede
      tardar), y al confirmar descarga el audio de los tracks con URL de
      YouTube que todavía no estén descargados.
- [ ] Tras terminar, los archivos aparecen en la carpeta `downloads/`, y
      los tracks correspondientes pasan a "Descargado", con BPM y Key
      detectados (visibles en la ficha o en las columnas de la tabla).

## 11. Exportar a Excel

- [ ] "📊 Exportar a Excel" genera `output/biblioteca.xlsx`; ábrelo y
      comprueba que las columnas (Artista, Tema, Tags, Favorito, Rating,
      etc.) tienen los datos correctos.

## 12. Wishlist

- [ ] Añadir un item (con solo artista, solo título, o ambos) a la
      wishlist funciona; con los dos campos vacíos, avisa y no añade
      nada.
- [ ] "Solo pendientes" filtra correctamente los ya adquiridos.
- [ ] "Marcar como adquirido" sobre un item seleccionado funciona; sin
      nada seleccionado, avisa en vez de fallar.
- [ ] "Eliminar" pide confirmación y solo borra si confirmas que sí.

## 13. Tema visual e icono

- [ ] Toda la interfaz se ve en tema oscuro con acento violeta de forma
      consistente (sin restos de estilo claro en ningún diálogo).
- [ ] El icono de Selektor (la S verde sobre el vinilo) se ve en la barra
      de tareas de Windows mientras la app está abierta.
- [ ] El botón "🔄 Actualizar biblioteca" se distingue claramente como la
      acción principal (relleno en violeta).

## 14. Manejo de errores (que no rompan la app)

- [ ] Pegar un token de Discogs inválido a propósito: debería dar un
      error claro/mensaje de "sin coincidencia" en vez de crashear.
- [ ] Pegar una URL de YouTube que no es una playlist válida: debería
      mostrar un error legible, no cerrarse la app.
- [ ] Intentar lanzar dos acciones a la vez (pulsar otro botón mientras
      una ya está corriendo): debe avisar "Ya hay una acción en curso"
      en vez de dejarte lanzar dos a la vez.

## 15. El `.exe` empaquetado (opcional, comprobación rápida)

- [ ] Abrir `dist\Selektor.exe` directamente (doble clic) arranca la app
      igual que desde código fuente, con el tema e icono correctos.
- [ ] Comprobar 2-3 puntos rápidos de los de arriba (por ejemplo, abrir
      una ficha de track y la pestaña Inicio) para confirmar que el
      empaquetado no rompió nada.

---

Cuando termines, cuéntame qué tal fue — si todo salió bien confirmamos que
la V2 queda cerrada del todo; si algo falló, lo arreglamos antes de darla
por buena.
