"""Verifica las medidas de carga. --ejecutar usa exclusivamente Taiga y PostgreSQL locales."""
import argparse
import csv
import hashlib
import json
import os
import statistics
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
EVIDENCIAS = BASE / "evidencias"
NIVELES = (1, 5, 10)
MUESTRAS = 100
PREVIAS = 2


def leer(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def comprobar(ok, mensaje):
    if not ok:
        raise ValueError(mensaje)


def calcular(salida):
    entorno = leer(salida/"entorno.json")
    esperado = entorno["esperado"]
    comprobar(entorno["revision"] == leer(EVIDENCIAS/"repositorio.json")["corte_elegido"],
              "Versión de Taiga distinta de la seleccionada")
    comprobar(entorno["host"] == "127.0.0.1" and set(esperado) ==
              {"id", "project", "status", "version", "subject"} and
              entorno["ruta"] == "/api/v1/issues/"+str(esperado["id"]), "Escenario inesperado")
    with (salida/"muestras.csv").open(encoding="utf-8-sig", newline="") as f:
        datos = list(csv.DictReader(f))
    comprobar(len(datos) == MUESTRAS*len(NIVELES)+PREVIAS*sum(NIVELES), "Recuento incompleto")
    resumen = []
    fin_anterior = -1
    for nivel in NIVELES:
        lote = [r for r in datos if int(r["clientes"]) == nivel]
        plan = {(fase, i, n) for i in range(1, nivel+1)
                for fase, cantidad in (("previa", PREVIAS), ("medicion", MUESTRAS//nivel))
                for n in range(1, cantidad+1)}
        observado = [(r["fase"], int(r["cliente"]), int(r["n"])) for r in lote]
        comprobar(len(observado) == len(plan) and set(observado) == plan, "Muestras duplicadas o ausentes")
        finales = {}
        for r in lote:
            inicio, fin = int(r["inicio_ns"]), int(r["fin_ns"])
            comprobar(fin > inicio >= max(fin_anterior, finales.get(r["cliente"], 0)),
                      "Intervalos fuera de secuencia")
            finales[r["cliente"]] = fin
            comprobar((fin-inicio)/1e6 == float(r["ms"]), "Duración incorrecta")
            valida = (r["http"] == "200" and not r["fallo"] and
                      all(r[k] == str(v) for k, v in esperado.items()))
            comprobar(int(r["correcta"]) == int(valida), "Resultado de una respuesta incoherente")
        previas = [r for r in lote if r["fase"] == "previa"]
        medidas = [r for r in lote if r["fase"] == "medicion"]
        primer_inicio = min(int(r["inicio_ns"]) for r in medidas)
        fin_anterior = max(finales.values())
        comprobar(max(int(r["fin_ns"]) for r in previas) <= primer_inicio,
                  "Se mezclaron calentamiento y medición")
        # Los finales preceden a los inicios en caso de empate.
        eventos = [(int(r[k]), paso) for r in medidas for k, paso in (("inicio_ns",1), ("fin_ns",-1))]
        activas = pico = 0
        for _, paso in sorted(eventos):
            activas += paso
            pico = max(pico, activas)
        duracion = (fin_anterior-primer_inicio)/1e9
        ms = sorted(float(r["ms"]) for r in medidas)
        resumen.append(dict(clientes=nivel, pico=pico, previas=len(previas),
                            errores_previas=sum(r["correcta"] != "1" for r in previas),
                            medidas=len(ms), errores=sum(r["correcta"] != "1" for r in medidas),
                            media_ms=round(statistics.mean(ms), 3),
                            mediana_ms=round(statistics.median(ms), 3),
                            p95_ms=round(ms[(95*len(ms)+99)//100-1], 3), max_ms=round(ms[-1], 3),
                            segundos=round(duracion, 6), solicitudes_s=round(len(ms)/duracion, 3)))
    return resumen


def verificar(salida=EVIDENCIAS/"carga"):
    salida = Path(salida)
    resumen = calcular(salida)
    comprobar(resumen == leer(salida/"resumen.json"), "El resumen difiere de las muestras")
    casos = list(ET.parse(salida/"pytest_carga.xml").iter("testcase"))
    comprobar(len(casos) == 1 and casos[0].get("name") == "test_lecturas_concurrentes"
              and all(casos[0].find(estado) is None for estado in ("failure","error","skipped")),
              "Revisar el resultado JUnit del experimento")
    comprobar(not any(r["errores"] or r["errores_previas"] for r in resumen),
              "Hay peticiones con resultado inesperado")
    comprobar(all(r["pico"] == r["clientes"] for r in resumen), "No se alcanzó la concurrencia propuesta")
    return resumen


def ejecutar(salida):
    from integracion import cluster
    meta = leer(EVIDENCIAS/"repositorio.json")
    fuente = BASE/"taiga-base.zip"
    comprobar(hashlib.sha256(fuente.read_bytes()).hexdigest() == meta["sha256_zip"],
              "ZIP de Taiga distinto del registrado")
    salida.mkdir(exist_ok=False, parents=True)
    xml = salida/"pytest_carga.xml"
    with tempfile.TemporaryDirectory(prefix="cg_", dir=BASE.parent) as directorio:
        trabajo = Path(directorio)
        with zipfile.ZipFile(fuente) as z:
            z.extractall(trabajo)
        repo = trabajo/("taiga-back-"+meta["corte_elegido"])
        with cluster(trabajo) as pg:
            # Solo la carpeta de archivos de prueba debe quedar bajo MEDIA_ROOT.
            (trabajo/"media").mkdir()
            pg["CAS_MEDIA"] = str(trabajo/"media")
            env = dict(os.environ, **pg, CAS_OUT=str(salida), CAS_REVISION=meta["corte_elegido"],
                       DJANGO_SETTINGS_MODULE="cas_config", PYTHONPATH=os.pathsep.join(map(str,[repo,HERE])),
                       PYTHONUTF8="1", PYTHONHASHSEED="0", PYTHONDONTWRITEBYTECODE="1")
            intento = subprocess.run([sys.executable, "-m", "pytest", "-q", "-c", "pytest.ini",
                                      "-p", "no:cacheprovider", "--disable-warnings", "--tb=short",
                                      "--liveserver=127.0.0.1:0", HERE/"carga_escenario.py",
                                      "--junitxml="+str(xml)], cwd=repo, env=env)
    if xml.exists():
        tree = ET.parse(xml)
        for suite in tree.iter("testsuite"):
            suite.set("hostname","laboratorio")
        tree.write(xml, encoding="utf-8", xml_declaration=True)
    if (salida/"muestras.csv").exists():
        (salida/"resumen.json").write_text(json.dumps(calcular(salida), indent=2)+"\n", encoding="utf-8")
    intento.check_returncode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ejecutar", action="store_true", help="Crear un nuevo ensayo y comprobarlo")
    parser.add_argument("--salida", type=Path, help="Carpeta de la evidencia. Para ejecutar debe ser nueva")
    args = parser.parse_args()
    salida = args.salida.resolve() if args.salida else EVIDENCIAS/"carga"
    if args.ejecutar:
        if not args.salida or salida.exists():
            parser.error("--ejecutar requiere --salida con una nueva carpeta para conservar los ensayos previos")
        ejecutar(salida)
    for r in verificar(salida):
        print("Clientes: {clientes} | {medidas} GET | {errores} errores | p95 {p95_ms} ms | "
              "{solicitudes_s} solicitudes/s".format(**r))


if __name__ == "__main__":
    main()
