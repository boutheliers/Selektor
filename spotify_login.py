"""
Login real de Spotify (Authorization Code flow).

Abre el navegador para que inicies sesion y autorices la app UNA VEZ.
Guarda un refresh_token en .env para que las siguientes ejecuciones
no necesiten volver a abrir el navegador.

Solo da acceso a TUS PROPIAS playlists (y aquellas donde colabores) --
Spotify ya no permite leer el contenido de playlists ajenas por
ninguna via, ni con login.
"""

import os
import base64
import webbrowser
import http.server
import socketserver
import threading
import urllib.parse
import requests
from dotenv import load_dotenv

load_dotenv()

CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")
REDIRECT_URI = "http://127.0.0.1:3000"
SCOPES = "playlist-read-private playlist-read-collaborative"

if not CLIENT_ID or not CLIENT_SECRET:
    raise Exception("Faltan SPOTIFY_CLIENT_ID / SPOTIFY_CLIENT_SECRET en .env")

codigo_recibido = {"code": None, "error": None}


class ManejadorCallback(http.server.BaseHTTPRequestHandler):
    """
    Servidor local minimo que solo sabe atender UNA peticion: la
    redireccion que hace Spotify tras el login, con el codigo de
    autorizacion en la query string.
    """

    def do_GET(self):
        parseado = urllib.parse.urlparse(self.path)
        parametros = urllib.parse.parse_qs(parseado.query)

        if "code" in parametros:
            codigo_recibido["code"] = parametros["code"][0]
            mensaje = "Login correcto. Ya puedes cerrar esta ventana y volver a la terminal."
        else:
            codigo_recibido["error"] = parametros.get("error", ["desconocido"])[0]
            mensaje = f"Fallo el login: {codigo_recibido['error']}. Puedes cerrar esta ventana."

        self.send_response(200)
        self.send_header("Content-type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(f"<html><body><h2>{mensaje}</h2></body></html>".encode("utf-8"))

    def log_message(self, format, *args):
        pass


class ServidorCallback(socketserver.TCPServer):
    allow_reuse_address = True


def esperar_callback():
    with ServidorCallback(("127.0.0.1", 3000), ManejadorCallback) as servidor:
        servidor.handle_request()


def solicitar_login():
    hilo_servidor = threading.Thread(target=esperar_callback)
    hilo_servidor.start()

    params = {
        "client_id": CLIENT_ID,
        "response_type": "code",
        "redirect_uri": REDIRECT_URI,
        "scope": SCOPES,
    }
    url_auth = f"https://accounts.spotify.com/authorize?{urllib.parse.urlencode(params)}"

    print("Abriendo el navegador para iniciar sesion en Spotify...")
    print(f"Si no se abre solo, entra manualmente en:\n{url_auth}\n")
    webbrowser.open(url_auth)

    hilo_servidor.join(timeout=120)

    if codigo_recibido["error"]:
        raise Exception(f"Spotify devolvio un error: {codigo_recibido['error']}")

    if not codigo_recibido["code"]:
        raise Exception("No se recibio el codigo de autorizacion (timeout de 120s)")

    return codigo_recibido["code"]


def intercambiar_codigo_por_tokens(code):
    credenciales = f"{CLIENT_ID}:{CLIENT_SECRET}"
    b64 = base64.b64encode(credenciales.encode()).decode()

    r = requests.post(
        "https://accounts.spotify.com/api/token",
        data={
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": REDIRECT_URI,
        },
        headers={
            "Authorization": f"Basic {b64}",
            "Content-Type": "application/x-www-form-urlencoded",
        },
    )
    r.raise_for_status()
    return r.json()


def guardar_refresh_token(refresh_token):
    ruta = ".env"
    lineas = []

    if os.path.exists(ruta):
        with open(ruta, "r", encoding="utf-8") as f:
            lineas = [l for l in f.read().splitlines() if not l.startswith("SPOTIFY_REFRESH_TOKEN=")]

    lineas.append(f"SPOTIFY_REFRESH_TOKEN={refresh_token}")

    with open(ruta, "w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n")


if __name__ == "__main__":
    code = solicitar_login()
    print("Codigo recibido, intercambiando por tokens...")

    tokens = intercambiar_codigo_por_tokens(code)
    guardar_refresh_token(tokens["refresh_token"])

    print()
    print("Login completado. refresh_token guardado en .env")
    print("Ya no hara falta volver a iniciar sesion en el navegador.")