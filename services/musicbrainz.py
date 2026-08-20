from config import APP_NAME, VERSION
import time
import unicodedata
import requests

BASE_URL = "https://musicbrainz.org/ws/2/recording"
RELEASE_URL = "https://musicbrainz.org/ws/2/release"
USER_AGENT = f"{APP_NAME}/{VERSION} (contacto: enrique@example.com)"
RATE_LIMIT_SLEEP = 1.0
SCORE_MINIMO = 80


class ConexionFallida(Exception):
    """
    Se agotaron los reintentos sin poder conectar con MusicBrainz.
    Esto NO significa que no haya coincidencia: significa que no
    hemos podido preguntar. Hay que distinguirlo de un 'sin match'
    real para poder reintentar mas tarde solo lo que hizo falta.
    """
    pass


class MusicBrainzService:
    """
    Busca label, catalogo, pais y year para un track via MusicBrainz.

    Particularidades frente a Discogs:
      - No requiere token, pero exige User-Agent descriptivo y
        respeta estrictamente 1 peticion/segundo.
      - Usa UNA sola sesion HTTP persistente para todo el lote (se
        probo abrir sesion nueva en cada reintento y fue peor: mas
        fallos de conexion, no menos).
      - El 'score' de MusicBrainz mide similitud textual general, NO
        si es la version/remix concreta que buscamos. Cuando se
        conoce la version del track, se prioriza el candidato cuyo
        titulo la contenga, por encima del score.
      - label/catalogo no vienen en la busqueda de recordings; hace
        falta una segunda llamada al release concreto.
    """

    def __init__(self, sleep=RATE_LIMIT_SLEEP, score_minimo=SCORE_MINIMO):
        self.sleep = sleep
        self.score_minimo = score_minimo
        self.sesion = requests.Session()
        self.sesion.headers.update({"User-Agent": USER_AGENT})

    def _get(self, url, params, intentos=8):
        espera = 2

        for intento in range(1, intentos + 1):
            try:
                r = self.sesion.get(url, params=params, timeout=20)
                time.sleep(self.sleep)

                if r.status_code == 503:
                    time.sleep(espera * 3)
                    continue

                return r

            except requests.exceptions.RequestException:
                time.sleep(espera)
                espera = min(espera * 2, 30)

        raise ConexionFallida(f"No se pudo conectar a {url} tras {intentos} intentos")

    def _buscar_recordings(self, artist, track):
        query = f'artist:"{artist}" AND recording:"{track}"'
        params = {"query": query, "fmt": "json", "limit": 10}
        r = self._get(BASE_URL, params)
        if r.status_code != 200:
            return []
        return r.json().get("recordings", [])

    @staticmethod
    def _normalizar(texto):
        texto = (texto or "").lower()
        texto = unicodedata.normalize("NFKD", texto)
        return "".join(c for c in texto if not unicodedata.combining(c))

    def _elegir_candidato(self, recordings, version):
        if version:
            v_norm = self._normalizar(version)
            for rec in recordings:
                titulo_norm = self._normalizar(rec.get("title", ""))
                if v_norm in titulo_norm:
                    return rec

        if recordings:
            mejor = max(recordings, key=lambda r: r.get("score", 0))
            if mejor.get("score", 0) >= self.score_minimo:
                return mejor

        return None

    def _obtener_label_catalogo(self, release_id):
        if not release_id:
            return "", ""

        r = self._get(f"{RELEASE_URL}/{release_id}", {"inc": "labels", "fmt": "json"})
        if r.status_code != 200:
            return "", ""

        data = r.json()
        label_info = data.get("label-info", [])
        if not label_info:
            return "", ""

        primero = label_info[0]
        label = (primero.get("label") or {}).get("name", "") or ""
        catalogo = primero.get("catalog-number", "") or ""
        return label, catalogo

    @staticmethod
    def _extraer_year(fecha):
        if not fecha:
            return None
        try:
            return int(fecha[:4])
        except ValueError:
            return None

    def buscar_track(self, artist, track, version=""):
        """
        Devuelve un dict con los campos encontrados, o None si no hay
        coincidencia fiable. Puede lanzar ConexionFallida (distinto
        de 'sin match': significa que no se pudo ni preguntar).
        """
        recordings = self._buscar_recordings(artist, track)
        elegido = self._elegir_candidato(recordings, version)

        if elegido is None:
            return None

        releases = elegido.get("releases", [])
        primera_release = releases[0] if releases else {}
        release_id = primera_release.get("id")

        label, catalogo = self._obtener_label_catalogo(release_id)

        return {
            "label": label,
            "catalog": catalogo,
            "country": primera_release.get("country", "") or "",
            "year": self._extraer_year(primera_release.get("date", "")),
            "_fuente_titulo": elegido.get("title"),
            "_fuente_score": elegido.get("score"),
        }
