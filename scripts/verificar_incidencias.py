"""Recalcula la cobertura del módulo y coteja las pruebas con los XML de pytest."""
import argparse
import csv
import io
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from criterios_incidencias import CASOS
from refactor_issues import SHA_ORIGINAL, SHA_VARIANTE

ROOT = Path(__file__).resolve().parents[1]
E = ROOT / "evidencias"
DATOS = E/"incidencias"
FASES = ("base", "ampliada", "variante")


def leer(p):
    return json.loads(p.read_text(encoding="utf8"))


def validar(condicion, detalle):
    if not condicion:
        raise ValueError(detalle)


def csv_texto(filas):
    buff = io.StringIO(newline="")
    csv.writer(buff, lineterminator="\n").writerows(filas)
    return buff.getvalue()


def casos_junit(f):
    xml = ET.parse(f)
    tests = list(xml.iter("testcase"))
    suite = next(xml.iter("testsuite"))
    validar(len(tests) == int(suite.get("tests")), f"Número de casos en {f.name}")
    guardar = {}
    for t in tests:
        nombre = t.get("name")
        validar(nombre not in guardar, f"Caso repetido {nombre}")
        validar(not any(t.find(n) is not None for n in ("failure", "skipped", "error")), f"Revisar {nombre}")
        guardar[nombre] = {p.get("name"): p.get("value") for p in t.iter("property")}
    return guardar


def contrastar(ruta, generar=False):
    ref = leer(E/"repositorio.json")["corte_elegido"]
    anotaciones = {}
    cobertura = {}
    globales = {}
    caminos = {}
    archivos = {}
    for fase in FASES:
        pruebas = anotaciones[fase] = casos_junit(ruta/(fase+".xml"))
        cov = cobertura[fase] = leer(ruta/(fase+".json"))
        sha = SHA_VARIANTE if fase == "variante" else SHA_ORIGINAL
        validar(cov["estudio"] == {"sha256_api":sha,"commit":ref,"fase":fase}, "Corte incorrecto en "+fase)
        archivos[fase] = {k.replace("\\","/"):v for k,v in cov["files"].items()}
        validar(len(archivos[fase]) == 11 and all(k.startswith("taiga/projects/issues/") for k in archivos[fase]),"Alcance inesperado")
        todos = {tipo:{(k,origen,destino) for k,v in archivos[fase].items() for origen,destino in v[tipo+"_branches"]}
                 for tipo in ["executed","missing"]}
        caminos[fase] = todos["executed"]
        cub = len(caminos[fase])
        ramas = len(caminos[fase] | todos["missing"])
        # Un __init__ vacío puede registrar una línea de importación y cero sentencias.
        lin = sum(v["summary"]["covered_lines"] for v in archivos[fase].values())
        num = lin + sum(len(v["missing_lines"]) for v in archivos[fase].values())
        validar([lin,num,cub,ramas]==[cov["totals"][k] for k in ["covered_lines","num_statements","covered_branches","num_branches"]],"Totales de "+fase)
        globales[fase] = {"pruebas":len(pruebas),"aprobadas":len(pruebas),"sentencias_cubiertas":lin,"sentencias":num,
                           "ramas_cubiertas":cub,"ramas":ramas,"cobertura_pct":round(100*cub/ramas,4)}
    validar(archivos["base"].keys()==archivos["ampliada"].keys()==archivos["variante"].keys(), "Archivos distintos")
    def universos(fase):
        return {(k, a, b) for k, fichero in archivos[fase].items()
                    for tipo in ("executed_branches","missing_branches") for a,b in fichero[tipo]}
    validar(universos("base")==universos("ampliada"), "No se puede comparar la misma rama entre las dos corridas del original")
    originales = {t.get("name") for t in ET.parse(E/"integracion/pytest_despues.xml").iter("testcase")
                  if t.get("classname","").endswith("test_issues") or
                  (t.get("name").startswith("test_contrato[") and t.get("name").endswith("-issues]"))}
    validar(len(originales)==55 and originales==set(anotaciones["base"]), "Identidad de las 55 pruebas de referencia")
    controles = {"test_propietario_sin_elementos[issues]", "test_estado_en_tres_vistas[issues]"}
    nuevos = {f"test_incidencia[{c}]" for c in CASOS}
    validar(set(anotaciones["ampliada"])==originales | controles | nuevos, "Identidad de los casos de ampliación")
    validar(anotaciones["ampliada"]==anotaciones["variante"], "Cambio de identificadores, HTTP o poscondiciones en la variante")
    matriz = [["id","metodo","escenario","http_esperado","http_original","http_variante","poscondicion","resultado","caso_pytest"]]
    for clave, (metodo,entrada,http,regla) in CASOS.items():
        nombre = f"test_incidencia[{clave}]"
        info = anotaciones["ampliada"][nombre]
        validar(info=={"criterio":clave,"esperado":str(http),"observado":str(http),"comprobacion":"ok"},nombre)
        matriz.append([clave,metodo,entrada,http,info["observado"],anotaciones["variante"][nombre]["observado"],regla,"cumple",nombre])
    movimientos = [["archivo","origen","destino","cambio"]]
    for a,b,t in [("ampliada","base","nueva"),("base","ampliada","ausente")]:
        for v in sorted(caminos[a]-caminos[b]):
            movimientos.append([*v,t])
    diff = len(caminos["ampliada"])-len(caminos["base"])
    resumen = {"commit":ref, "fases":globales, "nuevos":len(nuevos), "controles":len(controles),
               "ramas_nuevas":len(caminos["ampliada"]-caminos["base"]),
               "ramas_ausentes":len(caminos["base"]-caminos["ampliada"]),
               "variacion_pp":round(100*diff/globales["base"]["ramas"],4),
               "regresiones":0,"http_correctos":sum(int(r[4])==r[3] for r in matriz[1:])}
    productos = {"resumen.json":json.dumps(resumen,ensure_ascii=False,indent=2)+"\n",
                 "matriz.csv":csv_texto(matriz), "caminos.csv":csv_texto(movimientos)}
    for name, contenido in productos.items():
        p = ruta/name
        if generar:
            p.write_text(contenido,encoding="utf8",newline="\n")
        validar(p.read_text(encoding="utf8")==contenido, "Diferencia con el archivo "+name)
    return resumen


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--datos",type=Path,default=DATOS)
    p.add_argument("--generar",action="store_true")
    args = p.parse_args()
    info = contrastar(args.datos,args.generar)
    for etapa,s in info["fases"].items():
        print(etapa, s["aprobadas"],"aprobadas,",s["ramas_cubiertas"],"de",s["ramas"],"ramas.")
    print("Matriz de casos y poscondiciones coincidente en ambas versiones.")

