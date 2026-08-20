from config import APP_NAME, VERSION
import os
import time
import unicodedata
import requests

BASE_URL = "https://api.discogs.com"
RATE_LIMIT_SLEEP = 1.1


class DiscogsService:
    """
    Busca metadatos de catalogo (label, catalogo, genero, estilo, pais,
    year) para un track, siguiendo una cascada de estrategias validada
    empiricamente:

      1. catno         -> si el 'album' parece un numero de catalogo,
                           busqueda directa (alta confianza).
      2. artist+titulo  -> Discogs ya filtra por artista (alta confianza).
      3. release_title  -> busqueda suelta, verificada contra la
                           tracklist real de cada candidato.
      4. busqueda libre -> igual que 3, ultimo recurso.

    Los caminos 3 y 4 exigen que el track aparezca de verdad en la
    tracklist de la release antes de aceptarla (evita falsos positivos
    por coincidencia de titulo con artistas/generos no relacionados).
    Si un track aparece en varias releases legitimas (reediciones,
    compilaciones), se elige la de year mas antiguo y, en caso de
    empate, la que tenga menos pistas (mas probable que sea el
    lanzamiento original, no una recopilacion).
    """

    def __init__(self, token=None, sleep=RATE_LIMIT_SLEEP):
        self.token = token or os.getenv("DISCOGS_TOKEN")
        if not self.token:
            raise Exception("No se encontro DISCOGS_TOKEN")
        self.headers = {
            "Authorization": f"Discogs token={self.token}",
            "User-Agent": f"{APP_NAME}/{VERSION}",
        }
        self.sleep = sleep

    def _get(self, url, params=None):
        r = requests.get(url, params=params, headers=self.headers)
        time.sleep(self.sleep)
        if r.status_code != 200:
            return None
        return r.json()

    def _buscar(self, params):
        params = dict(params)
        params["per_page"] = 50
        data = self._get(f"{BASE_URL}/database/search", params=params)
        if data is None:
            return []
        return data.get("results", [])

    def _detalle_release(self, release_id):
        return self._get(f"{BASE_URL}/releases/{release_id}")

    @staticmethod
    def _normalizar(texto):
        texto = (texto or "").lower()
        texto = unicodedata.normalize("NFKD", texto)
        return "".join(c for c in texto if not unicodedata.combining(c))

    @classmethod
    def _artista_coincide(cls, artista_conocido, resultado):
        """
        Comprueba si el artista conocido aparece en el resultado.
        Si 'artista_conocido' trae varios nombres separados por coma
        (creditos combinados, alias de canal + nombre completo, etc.),
        basta con que UNO de ellos aparezca: Discogs suele acreditar
        solo con uno de los nombres, no con la cadena completa.
        """
        if not artista_conocido:
            return False
        titulo = cls._normalizar(resultado.get("title", ""))
        partes = [p.strip() for p in artista_conocido.split(",") if p.strip()]
        return any(cls._normalizar(p) in titulo for p in partes)

    @classmethod
    def _track_en_tracklist(cls, detalle_release, track_conocido):
        objetivo = cls._normalizar(track_conocido)
        for pista in detalle_release.get("tracklist", []):
            titulo_pista = cls._normalizar(pista.get("title", ""))
            if not titulo_pista:
                continue
            if objetivo in titulo_pista or titulo_pista in objetivo:
                return True
        return False

    @staticmethod
    def _parece_catalogo(texto):
        if not texto or " " in texto or len(texto) > 15:
            return False
        return any(c.isalpha() for c in texto) and any(c.isdigit() for c in texto)

    @staticmethod
    def _extraer_campos(detalle_release):
        labels = detalle_release.get("labels") or []
        catalogo = labels[0].get("catno", "") if labels else ""
        if catalogo.strip().lower() == "none":
            catalogo = ""
        return {
            "label": labels[0].get("name", "") if labels else "",
            "catalog": catalogo,
            "genre": ", ".join(detalle_release.get("genres") or []),
            "style": ", ".join(detalle_release.get("styles") or []),
            "country": detalle_release.get("country", "") or "",
            "year": detalle_release.get("year"),
            "_fuente_release_id": detalle_release.get("id"),
            "_fuente_titulo": detalle_release.get("title"),
        }

    @staticmethod
    def _elegir_mejor(candidatos_detalle):
        def clave(d):
            year = d.get("year") or 9999
            num_tracks = len(d.get("tracklist", [])) or 9999
            return (year, num_tracks)
        return sorted(candidatos_detalle, key=clave)[0]

    def _verificar_candidatos(self, resultados, artist, track):
        verificados = []
        for r in resultados:
            if not self._artista_coincide(artist, r):
                continue
            release_id = r.get("id")
            if not release_id:
                continue
            detalle = self._detalle_release(release_id)
            if detalle is None:
                continue
            if self._track_en_tracklist(detalle, track):
                verificados.append(detalle)
        return verificados

    def buscar_track(self, artist, track, album):

        if self._parece_catalogo(album):
            resultados = self._buscar({"catno": album, "type": "release"})
            if resultados:
                detalle = self._detalle_release(resultados[0]["id"])
                if detalle:
                    return self._extraer_campos(detalle)

        if artist and album:
            resultados = self._buscar({"artist": artist, "release_title": album, "type": "release"})
            if resultados:
                detalle = self._detalle_release(resultados[0]["id"])
                if detalle:
                    return self._extraer_campos(detalle)

        if not artist:
            return None

        titulo_busqueda = album or track
        resultados = self._buscar({"release_title": titulo_busqueda, "type": "release"})
        candidatos = self._verificar_candidatos(resultados, artist, track)
        if candidatos:
            return self._extraer_campos(self._elegir_mejor(candidatos))

        consulta = f"{artist} {track}".strip()
        resultados = self._buscar({"q": consulta, "type": "release"})
        candidatos = self._verificar_candidatos(resultados, artist, track)
        if candidatos:
            return self._extraer_campos(self._elegir_mejor(candidatos))

        return None
