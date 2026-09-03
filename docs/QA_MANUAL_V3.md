# QA manual — Selektor V3

Los 527 tests automáticos cubren la lógica. Esta lista cubre lo que
**solo se ve usando la app**: que los diálogos se abran donde toca, que
el texto quepa, que el flujo tenga sentido de principio a fin.

Esta versión ha dejado dos lecciones que conviene tener presentes al
pasarla:

- **Qt se traga las excepciones que ocurren dentro de un slot.** Las
  imprime en la consola y sigue. Así que **ten el terminal a la vista**
  mientras pruebas: un `Traceback` ahí es un fallo real aunque la
  pantalla se vea perfecta.
- Varios fallos de esta versión (el "Guardar" gris, el "FALLO" mudo de
  la descarga) no rompían nada visiblemente: simplemente no hacían lo
  que prometían. Fíjate en si cada acción **dice** lo que ha hecho.

Lanzar con `py run_gui.py` desde la raíz del proyecto.

---

## 1. Selección de descargas (Sprint 1)

- [ ] La primera columna de la tabla es **⬇** y solo tiene casilla en
      los tracks pendientes; los ya descargados salen sin ella.
- [ ] Marcar una casilla **con el ratón** funciona (no solo por código).
- [ ] El contador de abajo dice cuántos llevas marcados.
- [ ] **"☑ Marcar visibles"** con un filtro de tags activo marca solo lo
      filtrado, no toda la biblioteca.
- [ ] **"☐ Desmarcar todo"** limpia también lo que un filtro esconde.
- [ ] Ordena la tabla por una columna y haz **doble clic** en una fila:
      se abre la ficha de ESE track, no de otro.
- [ ] **"⬇️ Descargar pendientes" sin nada marcado** avisa de que va a
      bajarlo TODO. (Puedes cancelar.)
- [ ] Con algo marcado, el diálogo dice cuántos son.
- [ ] Si una descarga falla, el log dice **por qué**, no solo "FALLO".

## 2. Etiquetado por BPM (Sprint 4a)

- [ ] **"🏷️ Etiquetar por BPM"** abre la revisión con las propuestas.
- [ ] Los BPM corregidos se ven como `63 → 126`, y el ratón encima
      explica por qué.
- [ ] Desmarcar filas y aplicar: solo se etiquetan las marcadas.
- [ ] Un track que ya tenías etiquetado a mano **no** cambia.

## 3. Sets: flujo completo (Sprints 2, 3 y 4b)

Este es el ensayo importante. Hazlo entero.

- [ ] **Sin set seleccionado**, la ficha está apagada y el título dice
      qué hacer.
- [ ] **"＋ Nuevo set"** enciende la ficha y el cursor cae en el nombre.
- [ ] Rellena nombre, lugar, ciudad, fecha y horario. La duración se
      calcula sola al lado del horario.
- [ ] **Guardar** muestra `✓ Guardado a las HH:MM:SS` y el set aparece
      en la lista de la izquierda.
- [ ] Toca cualquier campo: aparece `● Cambios sin guardar`.
- [ ] Con cambios sin guardar, **pincha otro set**: avisa con Guardar /
      Descartar / Cancelar. Prueba **Cancelar** y comprueba que la lista
      vuelve al set en el que estabas.
- [ ] **"＋ Añadir tracks"**: el buscador filtra, y se pueden elegir
      varios a la vez.
- [ ] Reordena con **▲▼** y comprueba que el orden se mantiene al
      cambiar de set y volver.
- [ ] **"✨ Proponer tracklist"** sin horario puesto explica que faltan
      las horas.
- [ ] Con horario, propone. Cada fila dice **por qué** está ahí.
      ¿Te parece razonable el reparto?
- [ ] Con una tracklist ya hecha, propone y elige **"No"**: la propuesta
      se añade al final sin borrar lo tuyo.
- [ ] **"▶ Modo directo"**: letra grande, y el estado pasa a "en curso".
- [ ] Marca ✓ un par de tracks. El contador de la tracklist se actualiza.
- [ ] Añade un track con el set en curso: sale como **improvisado**.
- [ ] Pon aforo real y notas rápidas, estado "tocado", guarda.
- [ ] **Crea un segundo set en la misma sala** (escribe el nombre con
      otras mayúsculas, p. ej. "sala apolo"): el histórico muestra el
      anterior.
- [ ] En ese segundo set, propone tracklist: lo que sonó en el primero
      debería aparecer más abajo o no aparecer.

## 4. Buzón de incidencias (Sprint 5)

- [ ] **Ayuda → ✉ Reportar incidencia o sugerencia** abre el formulario
      **sin errores en el terminal**.
- [ ] La vista previa enseña el mensaje completo con los datos técnicos.
- [ ] Sin título, avisa y no envía.
- [ ] Con título, abre el cliente de correo con todo relleno y dice
      dónde quedó la copia local.
- [ ] Comprueba que el correo llega a **selektortracks@gmail.com**.
- [ ] Provoca un error (p. ej. importa una URL inválida), vuelve al
      buzón: la casilla del último error está activa y el error aparece
      en la vista previa.

## 5. Idiomas (Sprint 6)

- [ ] **Ajustes → 🌍 Idioma** ofrece Español, English, Italiano.
- [ ] Al cambiar, avisa de que se aplica al reabrir.
- [ ] Cierra y reabre: **toda** la interfaz está en el idioma elegido.
- [ ] Repasa pantalla por pantalla buscando texto en español olvidado.
      Mira sobre todo: las **tarjetas de Inicio**, las cabeceras de las
      tablas, los mensajes de aviso y los textos con números dentro
      (`3 de 12 pinchados`).
- [ ] ¿Se sale algún texto de su botón? El inglés y el italiano son más
      largos que el español en algunos sitios.
- [ ] Vuelve a español.

## 6. Tutorial (Sprint 7)

- [ ] **Ayuda → 🎓 Ver el tutorial otra vez** lo lanza.
- [ ] El recorte cae **sobre el elemento correcto** en cada paso.
- [ ] El globo **cabe en pantalla** y no tapa lo que está explicando.
      Prueba también con la ventana pequeña.
- [ ] Anterior / Siguiente / Saltar funcionan, y también las flechas,
      Enter y Escape.
- [ ] Al terminar el de una pestaña, cambia a otra: arranca el suyo.
- [ ] Cierra y reabre la app: **no** vuelve a salir.
- [ ] Los textos del tutorial se entienden sin conocer la app. Léelos
      como si fuera tu primera vez.

## 7. La versión empaquetada

Lo que solo falla al distribuir.

- [ ] `pyinstaller Selektor.spec` termina sin errores.
- [ ] El `.exe` arranca y ve tu biblioteca.
- [ ] **Cambia el idioma en el .exe, ciérralo y reábrelo**: sigue en el
      idioma elegido. (Si vuelve a español, las traducciones no se han
      empaquetado.)
- [ ] El icono se ve en la ventana y en la barra de tareas.

---

## Notas de esta pasada

Fecha:

Versión probada:

Qué falló:
