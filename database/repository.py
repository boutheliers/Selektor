from database.connection import get_connection
from models.track import Track
from models.tag import Tag


class TrackRepository:
    """
    Gestiona la persistencia de objetos Track y Tag en SQLite.
    """

    # Columnas de 'tracks' que ya usamos activamente (id primero).
    _COLUMNS = [
        "id", "artist", "track", "version", "label", "catalog",
        "year", "genre", "style", "country", "channel",
        "url", "source", "album", "release_date",
        "bpm", "key", "duration", "bitrate", "sample_rate",
        "audio_format", "downloaded", "file_path",
        "notes", "rating", "favorite",
    ]
    _COLUMNS_SQL = ", ".join(_COLUMNS)

    _CAMPOS_BOOLEANOS = {"downloaded", "favorite"}

    def initialize(self):
        """
        Crea todas las tablas necesarias si no existen.
        No elimina ni modifica los datos existentes: usa
        CREATE TABLE IF NOT EXISTS en todos los casos.
        """

        conn = get_connection()
        cursor = conn.cursor()

        try:

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS tracks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    artist TEXT DEFAULT '',
                    track TEXT DEFAULT '',
                    version TEXT DEFAULT '',

                    album TEXT DEFAULT '',
                    label TEXT DEFAULT '',
                    catalog TEXT DEFAULT '',
                    year INTEGER,
                    release_date TEXT DEFAULT '',

                    genre TEXT DEFAULT '',
                    style TEXT DEFAULT '',
                    substyle TEXT DEFAULT '',

                    bpm REAL,
                    "key" TEXT DEFAULT '',
                    duration REAL,
                    bitrate INTEGER,
                    sample_rate INTEGER,
                    audio_format TEXT DEFAULT '',

                    source TEXT DEFAULT '',
                    country TEXT DEFAULT '',
                    channel TEXT DEFAULT '',

                    url TEXT UNIQUE,
                    soundcloud_url TEXT DEFAULT '',
                    discogs_url TEXT DEFAULT '',
                    musicbrainz_url TEXT DEFAULT '',
                    bandcamp_url TEXT DEFAULT '',
                    spotify_url TEXT DEFAULT '',

                    musicbrainz_id TEXT DEFAULT '',
                    discogs_id TEXT DEFAULT '',

                    downloaded INTEGER DEFAULT 0,
                    file_path TEXT DEFAULT '',
                    cover_path TEXT DEFAULT '',

                    notes TEXT DEFAULT '',
                    rating INTEGER,
                    favorite INTEGER DEFAULT 0,

                    created_at TEXT DEFAULT '',
                    updated_at TEXT DEFAULT '',
                    last_played TEXT DEFAULT ''
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS tags (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    category TEXT DEFAULT '',
                    description TEXT DEFAULT '',
                    active INTEGER DEFAULT 1
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS track_tags (
                    track_id INTEGER NOT NULL,
                    tag_id INTEGER NOT NULL,

                    PRIMARY KEY (track_id, tag_id),

                    FOREIGN KEY (track_id)
                        REFERENCES tracks(id)
                        ON DELETE CASCADE,

                    FOREIGN KEY (tag_id)
                        REFERENCES tags(id)
                        ON DELETE CASCADE
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS wishlist (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    track_id INTEGER,
                    artist TEXT DEFAULT '',
                    title TEXT DEFAULT '',

                    format TEXT NOT NULL DEFAULT 'digital',
                    acquired INTEGER DEFAULT 0,
                    notes TEXT DEFAULT '',
                    added_at TEXT DEFAULT '',

                    FOREIGN KEY (track_id)
                        REFERENCES tracks(id)
                        ON DELETE SET NULL
                )
            """)

            conn.commit()

        except Exception:
            conn.rollback()
            raise

        finally:
            conn.close()

    def _find_row_by_identity(self, cursor, artist, title, version="", url=""):
        """
        Busca una fila existente.
        Si se indica 'url' y hay una fila con esa URL, tiene prioridad:
        es el identificador mas fiable entre reimportaciones, porque
        no depende de que el artista ya estuviera relleno.
        Si no hay coincidencia por URL, se busca por artista+titulo+version
        normalizados (comportamiento original de find_existing).
        Devuelve la fila cruda (con id en la posicion 0) o None.
        """

        row = None

        if url:
            cursor.execute(f"""
                SELECT {self._COLUMNS_SQL}
                FROM tracks
                WHERE url = ?
                LIMIT 1
            """, (url,))
            row = cursor.fetchone()

        if row is None:
            cursor.execute(f"""
                SELECT {self._COLUMNS_SQL}
                FROM tracks
                WHERE LOWER(TRIM(COALESCE(artist, ''))) = LOWER(TRIM(?))
                  AND LOWER(TRIM(COALESCE(track, ''))) = LOWER(TRIM(?))
                  AND LOWER(TRIM(COALESCE(version, ''))) = LOWER(TRIM(?))
                LIMIT 1
            """, (artist, title, version))
            row = cursor.fetchone()

        return row

    def _row_to_track(self, row) -> Track:
        """
        Convierte una fila (en el orden de _COLUMNS) en un objeto Track.
        row[0] es el id y no se guarda en Track (Track no tiene campo id).
        """

        return Track(
            id=row[0],
            artist=row[1] or "",
            title=row[2] or "",
            version=row[3] or "",
            label=row[4] or "",
            catalog=row[5] or "",
            year=row[6],
            genre=row[7] or "",
            style=row[8] or "",
            country=row[9] or "",
            channel=row[10] or "",
            youtube_url=row[11] or "",
            source=row[12] or "",
            album=row[13] or "",
            release_date=row[14] or "",
            bpm=row[15],
            key=row[16] or "",
            duration=row[17],
            bitrate=row[18],
            sample_rate=row[19],
            audio_format=row[20] or "",
            downloaded=bool(row[21]),
            file_path=row[22] or "",
            notes=row[23] or "",
            rating=row[24],
            favorite=bool(row[25]),
        )

    def _enriquecer_si_vacio(self, cursor, row, track: Track):
        """
        Actualiza en la fila existente SOLO los campos que estan vacios
        en la base de datos y tienen valor en el Track nuevo. Nunca
        sobrescribe un campo que ya tuviera dato. Imprime un aviso si
        hubo algun cambio.
        """

        track_id = row[0]
        actuales = dict(zip(self._COLUMNS, row))

        nuevos_valores = {
            "artist": track.artist,
            "track": track.title,
            "version": track.version,
            "label": track.label,
            "catalog": track.catalog,
            "year": track.year,
            "genre": track.genre,
            "style": track.style,
            "country": track.country,
            "channel": track.channel,
            "url": track.youtube_url,
            "source": track.source,
            "album": track.album,
            "release_date": track.release_date,
        }

        cambios = {}

        for campo, nuevo_valor in nuevos_valores.items():

            valor_actual = actuales.get(campo)

            vacio_en_bd = valor_actual is None or valor_actual == ""
            tiene_valor_nuevo = nuevo_valor is not None and nuevo_valor != ""

            if vacio_en_bd and tiene_valor_nuevo:
                cambios[campo] = nuevo_valor

        if not cambios:
            return

        set_clause = ", ".join(f"{campo} = ?" for campo in cambios)
        valores = list(cambios.values()) + [track_id]

        cursor.execute(
            f"UPDATE tracks SET {set_clause} WHERE id = ?",
            valores
        )

        nombre = track.artist or actuales.get("artist") or "(sin artista)"
        print(f"Enriquecido: {nombre} - {track.title} -> campos: {list(cambios.keys())}")

    def save(self, track: Track) -> bool:
        """
        Guarda un Track.
        - Si no existe un track equivalente (mismo url, o mismo
          artista+titulo+version), lo inserta y devuelve True.
        - Si ya existe, enriquece los campos vacios del registro
          existente con los datos nuevos y devuelve False (no cuenta
          como track nuevo).
        """

        conn = get_connection()
        cursor = conn.cursor()

        try:

            row = self._find_row_by_identity(
                cursor,
                artist=track.artist,
                title=track.title,
                version=track.version,
                url=track.youtube_url,
            )

            if row is not None:
                self._enriquecer_si_vacio(cursor, row, track)
                conn.commit()
                return False

            cursor.execute("""
                INSERT INTO tracks (
                    artist,
                    track,
                    version,
                    label,
                    catalog,
                    year,
                    genre,
                    style,
                    country,
                    channel,
                    url,
                    source,
                    album,
                    release_date
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                track.artist,
                track.title,
                track.version,
                track.label,
                track.catalog,
                track.year,
                track.genre,
                track.style,
                track.country,
                track.channel,
                track.youtube_url or None,
                track.source,
                track.album,
                track.release_date,
            ))

            conn.commit()

            return True

        except Exception:
            conn.rollback()
            return False

        finally:
            conn.close()

    def find_existing(
        self,
        artist: str,
        title: str,
        version: str = "",
        url: str = "",
    ) -> Track | None:
        """
        Busca un track por url (si se indica) o por artista+titulo+version.
        Mantiene la firma original (artist, title, version) para no romper
        scripts existentes; 'url' es un parametro nuevo, opcional.
        """

        conn = get_connection()
        cursor = conn.cursor()

        row = self._find_row_by_identity(cursor, artist, title, version, url)

        conn.close()

        if row is None:
            return None

        return self._row_to_track(row)

    def save_many(self, tracks: list[Track]) -> int:
        """
        Guarda varios tracks y devuelve cuantos son realmente nuevos
        (los que ya existian y se enriquecieron no cuentan como nuevos).
        """

        nuevos = 0

        for track in tracks:

            if self.save(track):
                nuevos += 1

        return nuevos

    def get_all(self) -> list[Track]:
        """
        Devuelve todos los tracks almacenados.
        """

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(f"""
            SELECT {self._COLUMNS_SQL}
            FROM tracks
            ORDER BY id
        """)

        rows = cursor.fetchall()

        conn.close()

        return [self._row_to_track(row) for row in rows]

    def get_all_with_tags(self) -> list[Track]:
        """
        Devuelve todos los tracks con sus tags ya cargados.
        Hace 2 consultas en total (no N+1): una para los tracks
        y otra para todas las relaciones track_tags de una vez.
        """

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(f"""
            SELECT {self._COLUMNS_SQL}
            FROM tracks
            ORDER BY id
        """)

        rows = cursor.fetchall()

        tracks = []
        ids = []

        for row in rows:
            tracks.append(self._row_to_track(row))
            ids.append(row[0])

        cursor.execute("""
            SELECT track_tags.track_id, tags.name
            FROM track_tags
            INNER JOIN tags
                ON tags.id = track_tags.tag_id
            ORDER BY tags.category, tags.name
        """)

        tag_rows = cursor.fetchall()

        conn.close()

        tags_por_track = {}

        for track_id, tag_name in tag_rows:
            tags_por_track.setdefault(track_id, []).append(tag_name)

        for track, track_id in zip(tracks, ids):
            track.tags = tags_por_track.get(track_id, [])

        return tracks

    def enriquecer_campos(self, track_id: int, campos: dict) -> list[str]:
        """
        Actualiza SOLO los campos de 'campos' que esten vacios en la
        BD para el track con ese id. Nunca sobreescribe un valor que
        ya exista. Devuelve la lista de campos que se actualizaron
        de verdad (util para reportar que cambio).

        Para campos booleanos (guardados como INTEGER 0/1, ej.
        'downloaded'), el valor 'vacio' es 0, no None/"" -- si no,
        un campo que ya vale 0 (su default) nunca podria pasar a 1.

        Generico: sirve para Discogs, MusicBrainz, el downloader, o
        cualquier otra fuente de enriquecimiento futura, siempre que
        los nombres de campo coincidan con columnas reales de 'tracks'.
        """

        campos_validos = {c for c in self._COLUMNS if c != "id"}
        entrada = {
            campo: valor
            for campo, valor in campos.items()
            if campo in campos_validos and valor not in (None, "")
        }

        if not entrada:
            return []

        conn = get_connection()
        cursor = conn.cursor()

        columnas = list(entrada.keys())
        cursor.execute(
            f"SELECT {', '.join(columnas)} FROM tracks WHERE id = ?",
            (track_id,)
        )
        row = cursor.fetchone()

        if row is None:
            conn.close()
            return []

        actuales = dict(zip(columnas, row))

        actualizar = {}
        for campo, valor in entrada.items():
            actual = actuales.get(campo)
            if campo in self._CAMPOS_BOOLEANOS:
                vacio = actual in (None, 0)
            else:
                vacio = actual in (None, "")
            if vacio:
                actualizar[campo] = valor

        if not actualizar:
            conn.close()
            return []

        set_clause = ", ".join(f"{campo} = ?" for campo in actualizar)
        valores = list(actualizar.values()) + [track_id]

        cursor.execute(
            f"UPDATE tracks SET {set_clause} WHERE id = ?",
            valores
        )

        conn.commit()
        conn.close()

        return list(actualizar.keys())

    def get_tags_for_track(self, track_id: int) -> list[str]:
        """
        Devuelve los nombres de los tags asociados a un track.
        """

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT tags.name
            FROM tags
            INNER JOIN track_tags
                ON tags.id = track_tags.tag_id
            WHERE track_tags.track_id = ?
            ORDER BY tags.category, tags.name
        """, (track_id,))

        rows = cursor.fetchall()

        conn.close()

        return [row[0] for row in rows]

    def get_track_with_tags(self, track_id: int) -> Track | None:
        """
        Devuelve un Track junto con sus tags.
        """

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(f"""
            SELECT {self._COLUMNS_SQL}
            FROM tracks
            WHERE id = ?
        """, (track_id,))

        row = cursor.fetchone()

        conn.close()

        if row is None:
            return None

        track = self._row_to_track(row)
        track.tags = self.get_tags_for_track(track_id)

        return track

    def save_tag(self, tag: Tag) -> bool:
        """
        Guarda un tag en el catalogo.
        """

        conn = get_connection()
        cursor = conn.cursor()

        try:

            cursor.execute("""
                INSERT INTO tags (
                    name,
                    category,
                    description,
                    active
                )
                VALUES (?, ?, ?, ?)
            """, (
                tag.name,
                tag.category,
                tag.description,
                int(tag.active)
            ))

            conn.commit()

            return True

        except Exception:
            conn.rollback()
            return False

        finally:
            conn.close()

    def save_tags(self, tags: list[Tag]) -> int:
        """
        Guarda varios tags.
        Devuelve cuantos se han anadido realmente.
        """

        nuevos = 0

        for tag in tags:

            if self.save_tag(tag):
                nuevos += 1

        return nuevos

    def get_all_tags(self) -> list[Tag]:
        """
        Devuelve todos los tags.
        """

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                name,
                category,
                description,
                active
            FROM tags
            WHERE active = 1
            ORDER BY category, name
        """)

        rows = cursor.fetchall()

        conn.close()

        return [
            Tag(
                name=row[0],
                category=row[1] or "",
                description=row[2] or "",
                active=bool(row[3])
            )
            for row in rows
        ]

    def add_tag_to_track(self, track_id: int, tag_name: str) -> bool:
        """
        Asocia un tag existente con un track.
        """

        conn = get_connection()
        cursor = conn.cursor()

        try:

            cursor.execute("""
                SELECT id
                FROM tags
                WHERE name = ?
            """, (tag_name,))

            tag = cursor.fetchone()

            if tag is None:
                return False

            tag_id = tag[0]

            cursor.execute("""
                INSERT OR IGNORE INTO track_tags (
                    track_id,
                    tag_id
                )
                VALUES (?, ?)
            """, (
                track_id,
                tag_id
            ))

            conn.commit()

            return True

        except Exception:
            conn.rollback()
            return False

        finally:
            conn.close()

    def remove_tag_from_track(self, track_id: int, tag_name: str) -> bool:
        """
        Quita la asociacion entre un tag y un track (si existia).
        """

        conn = get_connection()
        cursor = conn.cursor()

        try:

            cursor.execute("""
                DELETE FROM track_tags
                WHERE track_id = ?
                  AND tag_id = (SELECT id FROM tags WHERE name = ?)
            """, (track_id, tag_name))

            conn.commit()

            return True

        except Exception:
            conn.rollback()
            return False

        finally:
            conn.close()

    def get_or_create_tag(self, tag_name: str, category: str = "custom") -> int:
        """
        Devuelve el id del tag con ese nombre, creandolo en el
        catalogo si todavia no existe (para tags que el usuario
        escribe a mano desde la ficha de un track, fuera del
        catalogo predefinido en core/tag_catalog.py).
        """

        conn = get_connection()
        cursor = conn.cursor()

        try:

            cursor.execute("SELECT id FROM tags WHERE name = ?", (tag_name,))
            row = cursor.fetchone()

            if row is not None:
                return row[0]

            cursor.execute("""
                INSERT INTO tags (name, category, description, active)
                VALUES (?, ?, '', 1)
            """, (tag_name, category))

            conn.commit()

            return cursor.lastrowid

        finally:
            conn.close()

    def set_tags_for_track(self, track_id: int, tag_names: list[str]) -> None:
        """
        Deja al track exactamente con los tags de 'tag_names' (ni mas
        ni menos): anade los que faltan (creando el tag en el
        catalogo si es nuevo) y quita los que ya no esten en la
        lista. Pensado para la ficha de edicion de un track, donde
        el usuario marca/desmarca tags libremente y se guarda todo
        de una vez.
        """

        actuales = set(self.get_tags_for_track(track_id))
        deseados = {t.strip() for t in tag_names if t.strip()}

        for nombre in deseados - actuales:
            self.get_or_create_tag(nombre)
            self.add_tag_to_track(track_id, nombre)

        for nombre in actuales - deseados:
            self.remove_tag_from_track(track_id, nombre)

    def guardar_ficha(self, track_id: int, *, rating: int | None, favorite: bool, notes: str) -> None:
        """
        Guarda los datos personales de un track (rating, favorito,
        notas) tal cual vienen de la ficha de edicion: a diferencia
        de 'enriquecer_campos', esto SOBREESCRIBE siempre, porque es
        el usuario decidiendo el valor a mano (no un enriquecimiento
        automatico que solo debe rellenar huecos).
        """

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE tracks
            SET rating = ?, favorite = ?, notes = ?
            WHERE id = ?
        """, (rating, int(favorite), notes, track_id))

        conn.commit()
        conn.close()

    FORMATOS_WISHLIST = {"vinyl", "cd", "digital"}

    def anadir_a_wishlist(self, artist, title, formato, track_id=None, notes=""):
        """
        Anade un item a la wishlist. 'formato' debe ser 'vinyl', 'cd'
        o 'digital'. track_id es opcional (si ya existe en tracks).
        """

        if formato not in self.FORMATOS_WISHLIST:
            raise ValueError(f"Formato invalido: {formato!r}. Debe ser uno de {self.FORMATOS_WISHLIST}")

        from datetime import datetime

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO wishlist (track_id, artist, title, format, notes, added_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            track_id, artist, title, formato, notes,
            datetime.now().isoformat(timespec="seconds"),
        ))

        conn.commit()
        wishlist_id = cursor.lastrowid
        conn.close()

        return wishlist_id

    def get_wishlist(self, solo_pendientes=False):
        """
        Devuelve la wishlist completa como lista de dicts.
        Si solo_pendientes=True, excluye los ya marcados como
        adquiridos.
        """

        conn = get_connection()
        cursor = conn.cursor()

        sql = """
            SELECT id, track_id, artist, title, format, acquired, notes, added_at
            FROM wishlist
        """
        if solo_pendientes:
            sql += " WHERE acquired = 0"
        sql += " ORDER BY added_at DESC"

        cursor.execute(sql)
        rows = cursor.fetchall()
        conn.close()

        return [
            {
                "id": row[0], "track_id": row[1], "artist": row[2],
                "title": row[3], "format": row[4], "acquired": bool(row[5]),
                "notes": row[6], "added_at": row[7],
            }
            for row in rows
        ]

    def marcar_adquirido(self, wishlist_id, adquirido=True):
        """
        Marca (o desmarca) un item de la wishlist como adquirido.
        """

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            "UPDATE wishlist SET acquired = ? WHERE id = ?",
            (int(adquirido), wishlist_id)
        )

        conn.commit()
        filas_afectadas = cursor.rowcount
        conn.close()

        return filas_afectadas > 0

    def eliminar_de_wishlist(self, wishlist_id):
        """
        Elimina un item de la wishlist.
        """

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("DELETE FROM wishlist WHERE id = ?", (wishlist_id,))

        conn.commit()
        filas_afectadas = cursor.rowcount
        conn.close()

        return filas_afectadas > 0
