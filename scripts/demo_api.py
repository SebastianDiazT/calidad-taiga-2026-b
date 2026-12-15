"""Controlador local de la demostración. Las vistas y la persistencia son de Taiga."""
import csv
import io
import json
import os
import secrets
import time
import uuid
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest
from django.urls import reverse
from tests import factories as f
from tests.fixtures import client
from test_flujos import MODS


# Orden pedagógico. Los identificadores corresponden a la matriz de aceptación.
PASOS = (
    ("alta", "I-01", "Crear incidencia", "POST", 201, "Guardar el asunto y asignar el estado inicial."),
    ("leer", "I-02", "Consultar ficha", "GET", 200, "Recuperar la misma incidencia y su versión."),
    ("rechazo", "I-06", "Omitir versión", "PATCH", 400, "Rechazar la edición sin modificar la incidencia."),
    ("editar", "I-03", "Cambiar estado", "PATCH", 200, "Cerrar la incidencia y recuperar una versión mayor."),
    ("filtros", "I-05", "Verificar filtros", "GET", 200, "Contar cero incidencias abiertas y una cerrada."),
    ("csv", "I-04", "Exportar CSV", "GET", 200, "Comprobar el estado final, la coma y la tilde del asunto.")
)
ASUNTO = "Revisión, equipo de calidad"


class Caso:
    def __init__(self, cliente):
        self.cliente = cliente
        self.historial = []
        self.csv = ""
        self.estado = "Sin crear"
        self.identificador = None
        self.version = None
        self.error = False

    def datos(self):
        return dict(incidencia=self.identificador, estado=self.estado, version=self.version,
                    registros=self.historial, csv=self.csv, error=self.error,
                    commit=os.environ["DEMO_VERSION"])

    def coincide(self, obj, estado):
        return (obj["id"] == self.identificador and obj["subject"] == ASUNTO and
                obj["project"] == self.proyecto.pk and obj["status"] == estado.pk)

    def ejecutar(self):
        paso, caso, nombre, metodo, esperado, regla = PASOS[len(self.historial)]
        c = self.cliente
        if paso == "alta":
            usuario = f.UserFactory.create()
            p = self.proyecto = f.ProjectFactory.create(owner=usuario)
            fabrica, defecto = MODS["issues"]
            self.inicial = fabrica.create(project=p, name="Abierta", is_closed=False)
            self.final = fabrica.create(project=p, name="Cerrada", is_closed=True)
            setattr(p, defecto, self.inicial)
            p.issues_csv_uuid = uuid.uuid4().hex
            p.default_priority = f.PriorityFactory.create(project=p)
            p.default_severity = f.SeverityFactory.create(project=p)
            p.default_issue_type = f.IssueTypeFactory.create(project=p)
            p.save()
            f.MembershipFactory.create(project=p, user=usuario, is_admin=True)
            assert c.login(usuario)
            ruta = reverse("issues-list")
            r = c.json.post(ruta, json.dumps({"project": p.pk, "subject": ASUNTO}))
            self.identificador = r.data["id"]
            self.url = reverse("issues-detail", kwargs={"pk": self.identificador})
            self.version = r.data["version"]
            ok = self.identificador > 0 and self.coincide(r.data, self.inicial)
            self.estado = self.inicial.name if ok else "Revisar"
            detalle = f'#{self.identificador} · {r.data["subject"]} · versión {self.version}'
        elif paso == "leer":
            ruta = self.url
            r = c.get(ruta)
            ok = self.coincide(r.data, self.inicial) and r.data["version"] == self.version
            detalle = f'#{r.data["id"]} · estado {r.data["status"]} · versión {r.data["version"]}'
        elif paso in ("rechazo", "editar"):
            ruta = self.url
            datos = {"status": self.final.pk}
            if paso == "editar":
                datos["version"] = self.version
            r = c.json.patch(ruta, json.dumps(datos))
            lectura = c.get(ruta)
            actual = lectura.data["version"]
            if paso == "rechazo":
                ok = ("version" in r.data and lectura.status_code == 200 and
                      self.coincide(lectura.data, self.inicial) and actual == self.version)
                detalle = (f'Campo version {"exigido" if "version" in r.data else "sin aviso"} · '
                           f'GET {lectura.status_code} · estado {lectura.data["status"]} · versión {actual}')
            else:
                ok = (lectura.status_code == 200 and self.coincide(r.data, self.final) and
                      self.coincide(lectura.data, self.final) and actual == r.data["version"] > self.version)
                detalle = f'GET {lectura.status_code} · estado {lectura.data["status"]} · versión {self.version} → {actual}'
                self.estado = self.final.name if ok else "Revisar"
                self.version = actual
        elif paso == "filtros":
            ruta = reverse("issues-filters-data")
            r = c.get(ruta, {"project": self.proyecto.pk})
            conteo = {s["id"]: s["count"] for s in r.data["statuses"]}
            a, b = conteo.get(self.inicial.pk), conteo.get(self.final.pk)
            ok = a == 0 and b == 1
            detalle = f"Abiertas {a} · Cerradas {b}"
        else:
            ruta = reverse("issues-csv")
            r = c.get(ruta, {"uuid": self.proyecto.issues_csv_uuid})
            filas = list(csv.DictReader(io.StringIO(r.content.decode("utf-8-sig"))))
            fila = filas[0]
            ok = (len(filas) == 1 and int(fila["id"]) == self.identificador and
                  fila["subject"] == ASUNTO and fila["status"] == self.final.name)
            detalle = f'{len(filas)} fila · {fila["subject"]} · {fila["status"]}'
            # Solo se distribuyen las tres columnas comprobadas, sin datos de la cuenta de prueba.
            salida = io.StringIO()
            escritor = csv.DictWriter(salida, fieldnames=("id", "subject", "status"), extrasaction="ignore")
            escritor.writeheader()
            escritor.writerow(fila)
            self.csv = salida.getvalue()
        self.error = not (ok and r.status_code == esperado)
        self.historial.append(dict(caso=caso, accion=nombre, metodo=metodo, ruta=ruta, esperado=esperado,
                                   observado=r.status_code, regla=regla, evidencia=detalle, cumple=not self.error))


def ensayo(puerto, origen, token):
    def llamar(accion, esperado=200, autorizado=True):
        conexion = HTTPConnection("127.0.0.1", puerto, timeout=25)
        try:
            if accion:
                cabeceras = {"Origin": origen, "X-Demo": token if autorizado else ""}
                conexion.request("POST", "/" + accion, body=b"", headers=cabeceras)
            else:
                conexion.request("GET", "/")
            r = conexion.getresponse()
            contenido = r.read()
            assert r.status == esperado, (accion, r.status)
            if not accion:
                assert token.encode() in contenido and b"Incidencias" in contenido
            elif esperado == 200:
                return json.loads(contenido)
        finally:
            conexion.close()

    llamar("")
    llamar("alta", 403, False)
    llamar("editar", 409)
    for accion, caso, _, _, esperado, _ in PASOS:
        datos = llamar(accion)
        ultimo = datos["registros"][-1]
        assert ultimo["caso"] == caso and ultimo["observado"] == esperado and ultimo["cumple"]
        print(caso, accion, ultimo["observado"], ultimo["evidencia"], flush=True)
    assert datos["estado"] == "Cerrada" and len(datos["registros"]) == 6
    assert next(csv.DictReader(io.StringIO(datos["csv"])))["subject"] == ASUNTO
    assert llamar("reiniciar")["registros"] == []
    llamar("salir")
    return datos


@pytest.mark.django_db
def test_demostracion(client):
    modo = os.environ["DEMO_MODO"]
    token = secrets.token_hex(24)
    vista = Path(__file__).with_name("demo.html").read_text(encoding="utf-8").replace("@TOKEN@", token)
    vista = vista.replace("@PASOS@", json.dumps(PASOS, ensure_ascii=False))
    caso = Caso(client)
    activo = True
    ultimo = time.monotonic()

    class Handler(BaseHTTPRequestHandler):
        timeout = 1.5

        def log_message(self, *args):
            pass

        def enviar(self, estado, datos, html=False):
            cuerpo = (datos if html else json.dumps(datos, ensure_ascii=False)).encode("utf-8")
            self.send_response(estado)
            tipo = "text/html" if html else "application/json"
            self.send_header("Content-Type", tipo + "; charset=utf-8")
            self.send_header("Content-Length", str(len(cuerpo)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", "default-src 'none'; connect-src 'self'; "
                             "style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; "
                             f"form-action 'none'; script-src 'nonce-{token}'")
            self.end_headers()
            self.wfile.write(cuerpo)

        def do_GET(self):
            if self.headers.get("Host") != host or self.path != "/":
                return self.enviar(404, {})
            self.enviar(200, vista, True)

        def do_POST(self):
            nonlocal activo, caso, ultimo
            if (self.headers.get("Host") != host or self.headers.get("Origin") != origen or
                    self.headers.get("X-Demo") != token or self.headers.get("Content-Length", "0") != "0" or
                    "Transfer-Encoding" in self.headers):
                return self.enviar(403, {})
            ultimo = time.monotonic()
            if self.path == "/salir":
                activo = False
                return self.enviar(200, {"fin": True})
            if self.path == "/reiniciar":
                caso = Caso(client)
            elif self.path != "/estado":
                pos = len(caso.historial)
                if caso.error or pos >= len(PASOS) or self.path != "/" + PASOS[pos][0]:
                    return self.enviar(409, {})
                try:
                    caso.ejecutar()
                except Exception:
                    caso.error = True
                    return self.enviar(500, {"error": True})
            self.enviar(200, caso.datos())

    with HTTPServer(("127.0.0.1", 0), Handler) as servidor, ThreadPoolExecutor(max_workers=1) as auxiliar:
        servidor.timeout = 0.5
        puerto = servidor.server_port
        host = f"127.0.0.1:{puerto}"
        origen = "http://" + host
        prueba = None
        if modo == "auto":
            prueba = auxiliar.submit(ensayo, puerto, origen, token)
        else:
            print(f"\nDemostración de incidencias disponible en {origen}/\n"
                  "Usa Cerrar sesión o Ctrl+C para detenerla. Expira tras 20 minutos de inactividad.", flush=True)
            if modo == "abrir":
                auxiliar.submit(webbrowser.open, origen + "/")
        # Mantener Django en el hilo de pytest permite reutilizar su transacción aislada.
        while activo and time.monotonic() - ultimo < 1200:
            servidor.handle_request()
            if prueba and prueba.done():
                break
        if prueba:
            resultado = prueba.result(timeout=30)
            assert not activo
            Path(os.environ["CAS_OUT"], "ensayo.json").write_text(
                json.dumps(resultado, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
