from __future__ import annotations

import json
import socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from model.rng.transformada_inversa import SEMILLA_MAXIMA
from view.web.experimentos import comparar, configuracion, referencia_webster, simular
from view.web.variables import generar_variables


STATIC = Path(__file__).with_name("static")
ARCHIVOS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/styles.css": ("styles.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/graphics.js": ("graphics.js", "text/javascript; charset=utf-8"),
    "/variables.js": ("variables.js", "text/javascript; charset=utf-8"),
    "/variables_charts.js": ("variables_charts.js", "text/javascript; charset=utf-8"),
}


class ServidorSimulacion(ThreadingHTTPServer):
    # En Windows, reservar el puerto para una sola instancia del simulador.
    allow_reuse_address = not hasattr(socket, "SO_EXCLUSIVEADDRUSE")

    def server_bind(self) -> None:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

    def __init__(self, puerto: int, semilla: int, directorio_salidas: str = "salidas") -> None:
        self.semilla = semilla
        self.directorio_salidas = directorio_salidas
        super().__init__(("127.0.0.1", puerto), InterfazWeb)


class InterfazWeb(BaseHTTPRequestHandler):
    server: ServidorSimulacion

    def responder(self, contenido: bytes, tipo: str, estado: int = 200) -> None:
        self.send_response(estado)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(contenido)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(contenido)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def responder_json(self, datos: dict, estado: int = 200) -> None:
        contenido = json.dumps(datos, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        self.responder(contenido.encode("utf-8"), "application/json; charset=utf-8", estado)

    def do_GET(self) -> None:
        ruta = urlsplit(self.path).path
        if ruta in ARCHIVOS:
            nombre, tipo = ARCHIVOS[ruta]
            self.responder((STATIC / nombre).read_bytes(), tipo)
        elif ruta == "/api/config":
            self.responder_json(configuracion(self.server.semilla))
        elif ruta == "/api/webster":
            self.responder_json(referencia_webster(self.server.directorio_salidas))
        else:
            self.responder_json({"error": "Recurso no encontrado."}, 404)

    def do_POST(self) -> None:
        ruta = urlsplit(self.path).path
        operaciones = {"/api/simular": simular, "/api/comparar": comparar,
                       "/api/variables": generar_variables}
        if ruta not in operaciones:
            self.responder_json({"error": "Recurso no encontrado."}, 404)
            return

        if self.headers.get_content_type() != "application/json":
            self.responder_json({"error": "Envía los parámetros como JSON."}, 415)
            return

        try:
            longitud = int(self.headers.get("Content-Length", "0"))
            if not 0 < longitud <= 8192:
                raise ValueError("El tamaño de los parámetros es inválido.")
            datos = json.loads(self.rfile.read(longitud))
            if not isinstance(datos, dict):
                raise ValueError("Se esperaba un objeto de configuración.")
        except (ValueError, UnicodeError):
            self.responder_json({"error": "La configuración recibida no es válida."}, 400)
            return

        try:
            resultado = operaciones[ruta](datos)
        except ValueError as error:
            self.responder_json({"error": str(error)}, 400)
        else:
            self.responder_json(resultado)


def iniciar_web(puerto: int, semilla: int, directorio_salidas: str = "salidas") -> None:
    if not 0 <= puerto <= 65535:
        raise SystemExit("Selecciona un puerto entre 0 y 65535.")
    if not 0 <= semilla <= SEMILLA_MAXIMA:
        raise SystemExit("La semilla para la web está fuera de rango.")
    try:
        servidor = ServidorSimulacion(puerto, semilla, directorio_salidas)
    except OSError as error:
        raise SystemExit(f"No se pudo iniciar la interfaz web local: {error}") from error
    with servidor:
        print(f"Simulador web v1.0 disponible en http://127.0.0.1:{servidor.server_port}", flush=True)
        try:
            servidor.serve_forever()
        except KeyboardInterrupt:
            print("\nSimulador detenido.")
