import os
import base64
import requests


class SpotifyService:
    """
    Lee metadatos (NO audio) de playlists de Spotify.

    Desde febrero de 2026, Spotify solo devuelve el contenido de una
    playlist (la lista de tracks) si el usuario autenticado es el
    dueno o colabora en ella -- para cualquier otra playlist, aunque
    sea publica, solo llegan metadatos (nombre, descripcion), nunca
    la lista de canciones. Por eso hace falta login real de usuario
    (refresh_token), no basta con Client Credentials.

    Spotify cifra su audio: esto NUNCA descarga audio, solo lee
    artista/titulo/album. El audio real se busca y descarga despues
    desde YouTube con los servicios ya existentes.
    """

    TOKEN_URL = "https://accounts.spotify.com/api/token"
    API_BASE = "https://api.spotify.com/v1"

    def __init__(self, client_id=None, client_secret=None, refresh_token=None):
        self.client_id = client_id or os.getenv("SPOTIFY_CLIENT_ID")
        self.client_secret = client_secret or os.getenv("SPOTIFY_CLIENT_SECRET")
        self.refresh_token = refresh_token or os.getenv("SPOTIFY_REFRESH_TOKEN")

        if not self.client_id or not self.client_secret:
            raise Exception("Faltan SPOTIFY_CLIENT_ID / SPOTIFY_CLIENT_SECRET (revisa .env)")

        self._token = None

    def _autenticar(self):
        credenciales = f"{self.client_id}:{self.client_secret}"
        b64 = base64.b64encode(credenciales.encode()).decode()

        headers = {
            "Authorization": f"Basic {b64}",
            "Content-Type": "application/x-www-form-urlencoded",
        }

        if self.refresh_token:
            data = {"grant_type": "refresh_token", "refresh_token": self.refresh_token}
        else:
            data = {"grant_type": "client_credentials"}

        r = requests.post(self.TOKEN_URL, data=data, headers=headers)
        r.raise_for_status()
        respuesta = r.json()

        self._token = respuesta["access_token"]

        if "refresh_token" in respuesta:
            self.refresh_token = respuesta["refresh_token"]

    def _headers(self):
        if not self._token:
            self._autenticar()
        return {"Authorization": f"Bearer {self._token}"}

    @staticmethod
    def extraer_playlist_id(url_o_id):
        if url_o_id.startswith("spotify:playlist:"):
            return url_o_id.split(":")[-1]

        if "open.spotify.com" in url_o_id:
            partes = url_o_id.split("/playlist/")
            if len(partes) == 2:
                return partes[1].split("?")[0]

        return url_o_id

    def get_playlist_tracks(self, url_o_id):
        playlist_id = self.extraer_playlist_id(url_o_id)

        tracks = []
        url = f"{self.API_BASE}/playlists/{playlist_id}/items"
        params = {"limit": 100}

        while url:
            r = requests.get(url, headers=self._headers(), params=params)

            if r.status_code == 401:
                self._token = None
                r = requests.get(url, headers=self._headers(), params=params)

            if r.status_code == 403:
                raise Exception(
                    "Spotify devolvio 403 al leer esta playlist. Normalmente "
                    "significa que no es tuya ni colaboras en ella -- desde "
                    "febrero de 2026 Spotify solo permite leer el contenido "
                    "de playlists propias."
                )

            r.raise_for_status()
            data = r.json()

            for entry in data.get("items", []):
                item = entry.get("item")

                if item is None:
                    continue

                artistas = ", ".join(a["name"] for a in item.get("artists", []))

                tracks.append({
                    "artist": artistas,
                    "title": item.get("name", ""),
                    "album": (item.get("album") or {}).get("name", ""),
                    "spotify_url": (item.get("external_urls") or {}).get("spotify", ""),
                })

            url = data.get("next")
            params = {}

        return tracks

    def get_my_playlists(self):
        playlists = []
        url = f"{self.API_BASE}/me/playlists"
        params = {"limit": 50}

        while url:
            r = requests.get(url, headers=self._headers(), params=params)
            r.raise_for_status()
            data = r.json()

            for p in data.get("items", []):
                playlists.append({
                    "id": p["id"],
                    "name": p["name"],
                    "owner": (p.get("owner") or {}).get("display_name", ""),
                    "total": (p.get("items") or {}).get("total", 0),
                })

            url = data.get("next")
            params = {}

        return playlists
