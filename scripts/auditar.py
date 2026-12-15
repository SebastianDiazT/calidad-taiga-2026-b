"""Valida los dos cortes del estudio usando solo la biblioteca estándar."""
import csv
import io
import json
from pathlib import Path
import subprocess
import sys
from html.parser import HTMLParser
from urllib.parse import unquote, urlparse
import re

import carga
import refactor_issues
import verificar_incidencias
import panel_incidencias

BASE = Path(__file__).resolve().parents[1]
E = BASE/"evidencias"


def validar(cond, detalle):
    if not cond:
        raise ValueError(detalle)


def leer(archivo):
    return json.loads((E/archivo).read_text(encoding="utf8"))


def validar_demostracion():
    r = leer("demo/recorrido.json")
    validar(not r["error"] and r["commit"]==leer("repositorio.json")["corte_elegido"], "Referencia de la demostración")
    esperado = [("I-01",201),("I-02",200),("I-06",400),("I-03",200),("I-05",200),("I-04",200)]
    validar([(t["caso"],t["observado"]) for t in r["registros"]]==esperado, "Secuencia de la demostración")
    validar(all(t["observado"]==t["esperado"] and t["cumple"] for t in r["registros"]), "Reglas de la demostración")
    filas = list(csv.DictReader(io.StringIO(r["csv"])))
    validar(filas==[{"id":str(r["incidencia"]),"subject":"Revisión, equipo de calidad","status":r["estado"]}], "CSV de la demostración")
    validar(r["version"]==2 and r["estado"]=="Cerrada", "Persistencia final")
    print("Demostración verificada. Seis pasos y una fila exportada.")


class Referencias(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag in ["a","img","link","script"]:
            self.links.extend(v for k,v in attrs if k in ["href","src"] and v)


def enlaces():
    cantidad = 0
    for file in [*BASE.glob("*.md"), *(BASE/"anexos").glob("*.md"), *BASE.glob("*.html")]:
        s = file.read_text(encoding="utf8")
        if file.suffix==".md":
            links = re.findall(r"\]\(([^)]+)\)",s)
        else:
            html = Referencias()
            html.feed(s)
            links = html.links
        for l in links:
            url = urlparse(l)
            if url.scheme or not url.path:
                continue
            f = (file.parent/unquote(url.path)).resolve()
            validar(f.is_relative_to(BASE) and f.exists(), f"Revisar {l} en {file.name}")
            cantidad+=1
    print(cantidad, "enlaces locales estáticos comprobados.")


def main():
    subprocess.run([sys.executable, "-B", BASE/"scripts/verificar.py"],check=True,cwd=BASE)
    for name in ("pytest_control.xml","pytest_coherencia.xml","cobertura_control.json"):
        validar((E/"integracion"/name).is_file(),name)
    refactor_issues.verificar()
    resumen = verificar_incidencias.contrastar(E/"incidencias")
    print("Incidencias. Pruebas aprobadas por fase:",[s["aprobadas"] for s in resumen["fases"].values()])
    grupos = carga.verificar()
    print("Lecturas bajo carga comprobadas:",sum(g["medidas"] for g in grupos))
    validar_demostracion()
    validar((BASE/"Incidencias.html").read_bytes()==panel_incidencias.generar(), "Panel de incidencias desactualizado")
    enlaces()
    for nombre in ["Informe_Taiga.pdf","Articulo.pdf"]:
        validar((BASE/nombre).read_bytes().startswith(b"%PDF"),nombre)
    print("Entrega comprobada. Esta auditoría utiliza las mediciones archivadas.")


if __name__=="__main__":
    main()

