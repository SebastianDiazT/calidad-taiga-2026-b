"""Auditoría de la entrega con Python estándar. No inicia ni modifica la aplicación."""
import argparse
import csv
import hashlib
import json
import math
import re
import statistics
import xml.etree.ElementTree as et
import zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
E = BASE / "evidencias"
def leer(path):
    return json.loads((E/path).read_text(encoding="utf-8-sig"))
def filas(path):
    with (E/path).open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))
def huella(datos):
    return hashlib.sha256(datos).hexdigest()
def comprobar(ok, detalle):
    if not ok:
        raise ValueError("No coincide la evidencia de "+detalle)
def pruebas(fase):
    raiz=et.parse(E/"integracion"/("pytest_"+fase+".xml"))
    casos=list(raiz.iter("testcase"))
    confirmar=[(t.get("classname"),t.get("name")) for t in casos]
    comprobar(len(confirmar)==len(set(confirmar)),fase+" duplicados")
    comprobar(not any(t.find(tag) is not None for t in casos for tag in ("error","failure","skipped")),fase+" aprobadas")
    return set(confirmar)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extraer",type=Path,help="Extrae el ZIP ya verificado en una carpeta nueva")
    args=parser.parse_args()
    meta=leer("repositorio.json")
    zip_path=BASE/"taiga-base.zip"
    comprobar(huella(zip_path.read_bytes())==meta["sha256_zip"],"SHA-256 de Taiga")
    est=leer("estaticas/resumen.json")
    ais=leer("aisladas/resumen.json")
    pf=leer("funcional/resumen.json")
    api=leer("integracion/resumen.json")
    comprobar(all(d["commit"]==meta["corte_elegido"] for d in [est,ais,pf]),"commit")
    modulos=("tasks","issues","userstories")
    arch=filas("estaticas/archivos.csv")
    funcs=filas("estaticas/funciones.csv")
    prefix="taiga-back-"+meta["corte_elegido"]+"/"
    with zipfile.ZipFile(zip_path) as z:
        for a in arch:
            raw=z.read(prefix+a["archivo"]).replace(b"\r\n",b"\n")
            comprobar(huella(raw)==a["sha256"],a["archivo"])
            comprobar(int(a["ncloc"])+int(a["cloc"])==int(a["loc"]),"LOC "+a["archivo"])
        if args.extraer:
            dest=args.extraer.resolve()
            dest.mkdir(exist_ok=False,parents=True)
            z.extractall(dest)
            print("Código de Taiga:",dest/prefix)
    for k,s in est["alcances"].items():
        filtro=lambda i:k=="backend" or (k=="seleccion" and i["modulo"] in modulos) or i["modulo"]==k
        seleccion=[a for a in arch if filtro(a)]
        metodos=[f for f in funcs if filtro(f)]
        comprobar(len(seleccion)==s["archivos"] and sum(int(a["loc"]) for a in seleccion)==s["loc"],"tamaño de "+k)
        comprobar(len(metodos)==s["funciones"] and sum(int(f["cc"])>10 for f in metodos)==s["cc_mayor_10"],"CC "+k)
        comprobar(math.isclose(sum(float(a["volumen"]) for a in seleccion),s["volumen"],abs_tol=.001),"volumen "+k)
    print("1. Código e inventario estático verificados.",len(arch),"archivos.")
    ufc=sum(int(r["cantidad"])*int(r["peso"]) for r in filas("funcional/matriz.csv"))
    suma=sum(int(r["valor"]) for r in filas("funcional/factores.csv"))
    comprobar(pf["ufc"]==ufc and suma==pf["suma_fi"] and round(ufc*(.65+.01*suma),2)==pf["pf"],"PF")
    print("2. Tamaño funcional verificado.",pf["pf"],"PF.")
    mut=filas("aisladas/mutaciones.csv")
    casos=filas("aisladas/casos.csv")
    for fase,det in leer("aisladas/cobertura.json").items():
        s=ais["total"][fase]
        cnt=sum(bool(json.loads(m[fase])) for m in mut)
        comprobar(len(mut)==s["mutantes"] and cnt==s["detectados"],"mutantes "+fase)
        comprobar(sum(d["summary"]["covered_branches"] for d in det)==s["cubiertas"],"ramas "+fase)
        comprobar(sum(d["summary"]["num_branches"] for d in det)==s["ramas"],"total ramas "+fase)
        comprobar(sum(c["fase"]==fase and c["aprobado"]=="true" for c in casos)==s["casos"],"casos "+fase)
    print("3. Casos aislados, cobertura y mutaciones verificados.")
    pre,post=map(pruebas,("antes","despues"))
    dif=post-pre
    matriz=filas("integracion/trazabilidad.csv")
    comprobar(pre.issubset(post) and len(dif)==18 and len(pre)==api["total"]["pruebas_antes"] and len(post)==api["total"]["pruebas"],"identidad de las pruebas")
    comprobar({n for _,n in dif}=={fila["caso"] for fila in matriz} and len(matriz)==18,"matriz")
    series={}
    for fase in ("antes","despues"):
        datos=leer("integracion/cobertura_"+fase+".json")
        series[fase]={(k.replace("\\","/"),a,b) for k,v in datos["files"].items() for a,b in v["executed_branches"]}
        comprobar(len(series[fase])==api["total"]["cubiertas_"+fase] and datos["totals"]["num_branches"]==api["total"]["ramas"],"integración "+fase)
    print("4. JUnit e integración verificados.",len(pre),"originales y",len(dif),"adicionales.")
    perdidas=series["antes"]-series["despues"]
    nuevas=series["despues"]-series["antes"]
    print("   Cobertura:",len(nuevas),"nuevas,",len(perdidas),"ausentes en la segunda ejecución.")
    tiempos=[]
    comprobar(len(pruebas("rendimiento"))==3,"ejecución temporal")
    for mod in (*modulos,"total"):
        if mod!="total":
            rows=filas("integracion/tiempos_"+mod+".csv")
            tiempos+=rows
        else:
            rows=tiempos
        ts=sorted(float(r["ms"]) for r in rows)
        comprobar(len(ts)==api[mod]["peticiones"] and all(r["http"]=="200" and r["correcta"]=="1" for r in rows),"respuestas "+mod)
        comprobar(ts[math.ceil(.95*len(ts))-1]==api[mod]["p95_ms"] and round(statistics.mean(ts),7)==api[mod]["latencia_media_ms"] and round(statistics.median(ts),5)==api[mod]["p50_ms"],"tiempos "+mod)
    print("5. Todas las observaciones de desempeño se corresponden con sus indicadores.")
    html=(BASE/"Tablero.html").read_text(encoding="utf8")
    datos=json.loads(re.search(r'<script type="application/json" id="datos">(.*?)</script>',html,re.S)[1])
    comprobar(all(datos[k]==leer(k+"/resumen.json") for k in ["integracion","aisladas","estaticas","funcional"]),"tablero")
    print("6. El tablero refleja los cuatro conjuntos de datos.")
    if (E/"integracion/cobertura_control.json").is_file():
        control=leer("integracion/cobertura_control.json")
        ramas={(k.replace("\\","/"),a,b) for k,v in control["files"].items() for a,b in v["executed_branches"]}
        comprobar(len(pruebas("control"))==2,"control independiente")
        print("7. Ramas recuperadas en el control independiente:",len(perdidas & ramas),"de",len(perdidas))
    if (E/"integracion/pytest_coherencia.xml").is_file():
        comprobar(len(pruebas("coherencia"))==3,"coherencia tras el cambio")
        print("8. Tres pruebas de coherencia aprobadas en ejecución separada.")
    print("Auditoría finalizada. Esta comprobación contrasta archivos y cálculos, no repite las pruebas.")

if __name__=="__main__":
    main()
