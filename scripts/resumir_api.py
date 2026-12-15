"""Deriva métricas de integración desde JUnit, cobertura con ramas y las observaciones."""
import csv, json, math, statistics, xml.etree.ElementTree as ET
from pathlib import Path

E=Path(__file__).resolve().parents[1]/"evidencias"
D=E/"integracion"
MODS=("tasks","issues","userstories")
REQ={
 "alta": "Crear con asunto y estado inicial del proyecto",
 "lectura":"Recuperar el mismo identificador, asunto y estado",
 "cambio":"Persistir el nuevo estado e incrementar la versión",
 "csv":"Exportar un único registro y preservar su asunto con coma y tilde",
 "filtros":"Contar uno en el estado inicial y cero en el final",
 "version":"Rechazar una edición sin versión y conservar el estado",
}
def guardar(nombre,filas):
    with (D/nombre).open("w",encoding="utf-8-sig",newline="") as fd:
        w=csv.DictWriter(fd,fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)

def pruebas(fase):
    items=[]
    for t in ET.parse(D/f"pytest_{fase}.xml").iter("testcase"):
        nombre=t.get("name")
        clase=t.get("classname")
        mod=next((m for m in MODS if clase.endswith("test_"+m) or nombre.endswith("-"+m+"]") or nombre.endswith("["+m+"]")),None)
        assert mod,(nombre,clase)
        resultado=next((c.tag for c in t if c.tag in ("failure","error","skipped")),"ok")
        # Los casos externos a la raíz de pytest pueden llegar con classname vacío.
        extra = nombre.startswith(("test_contrato[", "test_tiempo["))
        items.append(dict(fase=fase,modulo=mod,origen="adicional" if extra else "Taiga",
                          prueba=nombre,resultado=resultado,segundos=t.get("time")))
    return items

def cobertura(fase):
    files = json.loads((D/f"cobertura_{fase}.json").read_text(encoding="utf8"))["files"]
    return {k.replace("\\","/"):v for k,v in files.items() if "migrations" not in k}

def main():
    antes,despues=map(pruebas,("antes","despues"))
    from collections import Counter
    def originales(casos):
        return Counter((i["modulo"],i["prueba"]) for i in casos if i["origen"]=="Taiga")
    assert originales(antes) == originales(despues)
    assert len(despues) - len(antes) == len(MODS)*len(REQ)
    guardar("pruebas.csv",antes+despues+pruebas("rendimiento"))
    trazas=[]
    for mod in MODS:
        for j,(acc,desc) in enumerate(REQ.items(),1):
            nombre=f"test_contrato[{acc}-{mod}]"
            caso=next(t for t in despues if t["prueba"]==nombre)
            trazas.append(dict(id=mod.upper()[0]+f"-{j:02}",modulo=mod,requisito=desc,caso=nombre,
                 commit="ac6755fa83cbeab3e713d4bccaa2530d3fe7e4f3",resultado=caso["resultado"],
                 decision="aceptado" if caso["resultado"]=="ok" else "revisar",evidencia="pytest_despues.xml"))
    guardar("trazabilidad.csv",trazas)
    pre,post=map(cobertura,("antes","despues"))
    assert set(pre)==set(post)
    for name in pre:
        for k in ("num_statements","num_branches"):
            assert pre[name]["summary"][k]==post[name]["summary"][k]
    filas=[]
    for name in sorted(pre):
        a,b=[c[name]["summary"] for c in (pre,post)]
        filas.append(dict(archivo=name,lineas=a["num_statements"],lineas_antes=a["covered_lines"],
            lineas_despues=b["covered_lines"],ramas=a["num_branches"],cubiertas_antes=a["covered_branches"],
            cubiertas_despues=b["covered_branches"]))
    guardar("cobertura_por_archivo.csv",filas)
    diferencias=[]
    for archivo in sorted(pre):
        a,b=[set(map(tuple,datos[archivo]["executed_branches"])) for datos in (pre,post)]
        for tipo,pares in [("ganada",b-a),("perdida",a-b)]:
            for origen,destino in sorted(pares):
                diferencias.append(dict(archivo=archivo,origen=origen,destino=destino,cambio=tipo))
    if diferencias:
        guardar("cambios_ramas.csv",diferencias)
    resumen={}
    for m in (*MODS,"total"):
        mods=MODS if m=="total" else (m,)
        tiempos=[]
        for mod in mods:
            with (D/f"tiempos_{mod}.csv").open(encoding="utf8") as fd:
                tiempos.extend(csv.DictReader(fd))
        xs=sorted(float(t["ms"]) for t in tiempos)
        assert len(xs)==50*len(mods)
        def cuantos(items,clave=None,valor="ok"):
            return sum(i["modulo"] in mods and (clave is None or i[clave]==valor) for i in items)
        info=dict(pruebas_antes=cuantos(antes), aprobadas_antes=cuantos(antes,"resultado"),
            pruebas=cuantos(despues),aprobadas=cuantos(despues,"resultado"),
            omitidas=cuantos(despues,"resultado","skipped"),requisitos=cuantos(trazas),cumplidos=cuantos(trazas,"resultado"),
            peticiones=len(xs),errores=sum(i["correcta"]!="1" for i in tiempos),
            latencia_media_ms=round(statistics.mean(xs),7),p50_ms=round(statistics.median(xs),5),
            p95_ms=xs[math.ceil(.95*len(xs))-1],max_ms=max(xs),
            cpu_media_ms=round(statistics.mean(float(i["cpu_proceso_ms"]) for i in tiempos),7),
            rss_max_mib=max(float(i["rss_proceso_MiB"]) for i in tiempos))
        files=[r for r in filas if any("projects/"+u+"/" in r["archivo"] for u in mods)]
        assert files,filas[0]
        info["archivos"]=len(files)
        for key in list(filas[0])[1:]:
            info[key]=sum(r[key] for r in files)
        resumen[m]=info
    (D/"resumen.json").write_text(json.dumps(resumen,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(resumen["total"])
if __name__=="__main__":
    main()
