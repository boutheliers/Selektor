"""
core/spotify_auth.py

Login de Spotify usando el flujo PKCE (pensado para apps de escritorio
repartidas a otros usuarios): no necesita el CLIENT_SECRET en ningun
momento, asi que es seguro que este codigo (con el CLIENT_ID incluido)
vaya dentro del .exe que se distribuye.

Cada usuario inicia sesion con SU PROPIA cuenta de Spotify (se abre su
navegador), y el refresh_token resultante se guarda en su carpeta de
datos persistente (via core/user_config.py), no en un .env.
"""

import os
import base64
import hashlib
import secrets
import webbrowser
import http.server
import socketserver
import threading
import urllib.parse
import requests

from core.user_config import load_user_config, save_user_config

# El CLIENT_ID de Spotify NO es secreto (es la identidad publica de la
# app, no una credencial). Si tienes uno en tu .env se usara ese en
# modo desarrollo; para el .exe distribuido, sustituye el texto de
# abajo por tu CLIENT_ID real antes de compilar.
CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID") or "82d880afb3eb4930aac93c88c754b259"

REDIRECT_URI = "http://127.0.0.1:3000"
SCOPES = "playlist-read-private playlist-read-collaborative"
TOKEN_URL = "https://accounts.spotify.com/api/token"

_codigo_recibido = {"code": None, "error": None}


class _ManejadorCallback(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        parseado = urllib.parse.urlparse(self.path)
        parametros = urllib.parse.parse_qs(parseado.query)

        if "code" in parametros:
            _codigo_recibido["code"] = parametros["code"][0]
            mensaje = "Login correcto. Ya puedes cerrar esta ventana y volver a Selektor."
        else:
            _codigo_recibido["error"] = parametros.get("error", ["desconocido"])[0]
            mensaje = f"Fallo el login: {_codigo_recibido['error']}. Puedes cerrar esta ventana."

        self.send_response(200)
        self.send_header("Content-type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(f"<html><body><h2>{mensaje}</h2></body></html>".encode("utf-8"))

    def log_message(self, format, *args):
        pass


class _ServidorCallback(socketserver.TCPServer):
    allow_reuse_address = True


def _esperar_callback():
    with _ServidorCallback(("127.0.0.1", 3000), _ManejadorCallback) as servidor:
        servidor.handle_request()


def _generar_pkce_pair():
    verifier = base64.urlsafe_b64encode(secrets.token_bytes(64)).rstrip(b"=").decode("ascii")
    challenge = base64.urlsafe_b64encode(
        hashlib.sha256(verifier.encode("ascii")).digest()
    ).rstrip(b"=").decode("ascii")
    return verifier, challenge


def get_spotify_refresh_token() -> str:
    """Devuelve el refresh_token ya guardado del usuario, o "" si no existe todavia."""
    config = load_user_config()
    return config.get("spotify_refresh_token", "").strip()


def hacer_login_spotify(client_id=None, timeout=120) -> str:
    """
    Abre el navegador para que el usuario inicie sesion en Spotify y
    autorice la app. Devuelve el refresh_token resultante (tambien lo
    guarda ya en user_config.json). Devuelve "" si no se recibe nada
    dentro del tiempo de espera.

    Bloquea mientras espera (hasta 'timeout' segundos) -- se llama
    desde el hilo principal de la GUI, antes de lanzar el Worker.
    """
    client_id = client_id or CLIENT_ID
    if not client_id or client_id == "PON_AQUI_TU_CLIENT_ID_REAL":
        raise Exception("Falta configurar SPOTIFY_CLIENT_ID en core/spotify_auth.py")

    _codigo_recibido["code"] = None
    _codigo_recibido["error"] = None

    verifier, challenge = _generar_pkce_pair()

    hilo_servidor = threading.Thread(target=_esperar_callback)
    hilo_servidor.start()

    params = {
        "client_id": client_id,
        "response_type": "code",
        "redirect_uri": REDIRECT_URI,
        "scope": SCOPES,
        "code_challenge_method": "S256",
        "code_challenge": challenge,
    }
    url_auth = f"https://accounts.spotify.com/authorize?{urllib.parse.urlencode(params)}"
    webbrowser.open(url_auth)

    hilo_servidor.join(timeout=timeout)

    if _codigo_recibido["error"]:
        raise Exception(f"Spotify devolvio un error: {_codigo_recibido['error']}")
    if not _codigo_recibido["code"]:
        raise Exception("No se recibio respuesta de Spotify (tiempo agotado)")

    r = requests.post(
        TOKEN_URL,
        data={
            "grant_type": "authorization_code",
            "code": _codigo_recibido["code"],
            "redirect_uri": REDIRECT_URI,
            "client_id": client_id,
            "code_verifier": verifier,
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    r.raise_for_status()
    tokens = r.json()

    refresh_token = tokens.get("refresh_token", "")
    if refresh_token:
        config = load_user_config()
        config["spotify_refresh_token"] = refresh_token
        save_user_config(config)

    return refresh_token
