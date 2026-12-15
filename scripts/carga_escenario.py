"""Escenario local de lectura de incidencias. Ejecutar mediante carga.py --ejecutar."""
import csv
import datetime as dt
import http.client
import json
import os
import platform
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit

import django
import pytest
from django.conf import settings
from django.db import connection
from django.test import Client

from carga import NIVELES, MUESTRAS, PREVIAS
from test_flujos import preparar
from tests.fixtures import client


def consulta(puerto, ruta, sesion, origen):
    # La conexión es nueva para cada petición. No se usan proxies ni redirecciones.
    conexion = http.client.HTTPConnection("127.0.0.1", puerto, timeout=10)
    codigo = 0
    datos = {}
    fallo = ""
    inicio = time.perf_counter_ns()
    try:
        conexion.request("GET", ruta, headers={"Cookie": sesion, "Accept": "application/json",
                                               "Connection": "close"})
        respuesta = conexion.getresponse()
        codigo = respuesta.status
        cuerpo = respuesta.read()
        fin = time.perf_counter_ns()
        contenido = json.loads(cuerpo)
        if not isinstance(contenido, dict):
            raise ValueError("Se esperaba una ficha")
        datos = contenido
    except (OSError, http.client.HTTPException, ValueError) as exc:
        fin = time.perf_counter_ns()
        fallo = type(exc).__name__
    finally:
        conexion.close()
    return dict(inicio_ns=inicio-origen, fin_ns=fin-origen, ms=round((fin-inicio)/1e6, 6),
                http=codigo, fallo=fallo, **{campo: datos.get(campo, "") for campo in
                                             ("id", "project", "status", "version", "subject")})


def etapa(puerto, ruta, sesiones, origen):
    cantidad = len(sesiones)
    barrera = threading.Barrier(cantidad, timeout=60)

    def hilo(i):
        filas = []
        for fase, veces in (("previa", PREVIAS), ("medicion", MUESTRAS//cantidad)):
            barrera.wait()
            for posicion in range(1, veces+1):
                fila = consulta(puerto, ruta, sesiones[i], origen)
                filas.append(dict(clientes=cantidad, fase=fase, cliente=i+1, n=posicion, **fila))
        return filas

    with ThreadPoolExecutor(max_workers=cantidad) as grupo:
        filas = [fila for lote in grupo.map(hilo, range(cantidad)) for fila in lote]
    return sorted(filas, key=lambda r: r["inicio_ns"])


@pytest.mark.django_db(transaction=True)
def test_lecturas_concurrentes(client, live_server):
    salida = Path(os.environ["CAS_OUT"])
    servidor = urlsplit(live_server.url)
    assert servidor.hostname == "127.0.0.1" and servidor.port
    proyecto, inicial, _, titulo, objeto, ruta = preparar(client, "issues")
    esperado = dict(id=objeto["id"], project=proyecto.pk, status=inicial.pk,
                    version=objeto["version"], subject=titulo)
    sesiones = []
    for _ in range(max(NIVELES)):
        navegador = Client()
        navegador.force_login(proyecto.owner)
        nombre = settings.SESSION_COOKIE_NAME
        sesiones.append(nombre + "=" + navegador.cookies[nombre].value)
    assert len(set(sesiones)) == len(sesiones)

    with connection.cursor() as cursor:
        cursor.execute("SHOW server_version")
        postgres = cursor.fetchone()[0]
    config = dict(inicio=dt.datetime.now().astimezone().isoformat(timespec="seconds"),
                  revision=os.environ["CAS_REVISION"], python=platform.python_version(),
                  django=django.get_version(), pytest=pytest.__version__,
                  postgres=postgres, sistema=platform.system(), host=servidor.hostname,
                  ruta=ruta, esperado=esperado)
    (salida/"entorno.json").write_text(json.dumps(config, indent=2, ensure_ascii=False)+"\n",
                                       encoding="utf-8")

    origen = time.perf_counter_ns()
    errores = 0
    with (salida/"muestras.csv").open("w", newline="", encoding="utf-8-sig") as archivo:
        for nivel in NIVELES:
            lote = etapa(servidor.port, ruta, sesiones[:nivel], origen)
            for fila in lote:
                valida = (fila["http"] == 200 and not fila["fallo"]
                          and all(fila[k] == v for k, v in esperado.items()))
                fila["correcta"] = int(valida)
                errores += int(not valida)
            if nivel == NIVELES[0]:
                escritor = csv.DictWriter(archivo, fieldnames=list(lote[0]))
                escritor.writeheader()
            escritor.writerows(lote)
            archivo.flush()
    assert errores == 0, f"{errores} respuestas inesperadas. Revisar muestras.csv"
