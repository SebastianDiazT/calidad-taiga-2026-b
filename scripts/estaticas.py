"""Auditoría estática de Taiga. Uso: python scripts/estaticas.py RUTA_RAIZ_TAIGA

Requiere Python 3.10+ y radon==6.0.1. Analiza el texto fuente sin ejecutar Taiga.
"""
import argparse
import ast
import csv
import hashlib
import io
import json
import math
import platform
import statistics
import tokenize
from importlib.util import resolve_name
from pathlib import Path

import radon
from radon.complexity import cc_rank
from radon.metrics import h_visit_ast
from radon.visitors import ComplexityVisitor

COMMIT = "ac6755fa83cbeab3e713d4bccaa2530d3fe7e4f3"
HUELLA = "4b0846903b779f1f28c749c83fe38061d3e34e7f4eb441df42a9f519f83fe872"
PAQUETES = ("tasks", "issues", "userstories")
EXCLUIR = {"migrations", "tests", "__pycache__"}
SALIDA = Path(__file__).resolve().parents[1] / "evidencias" / "estaticas"


def porcentaje(parte, total):
    return round(100 * parte / total, 4) if total else None


def lineas(texto):
    """Convención de clase. Código y comentario en una línea cuentan como código."""
    fisicas = texto.splitlines()
    loc = sum(bool(l.strip()) for l in fisicas)
    cloc = sum(t.type == tokenize.COMMENT and not t.line[:t.start[1]].strip()
               for t in tokenize.generate_tokens(io.StringIO(texto).readline))
    return dict(ncloc=loc - cloc, cloc=cloc, loc=loc, vacias=len(fisicas) - loc,
                comentarios_pct=porcentaje(cloc, loc))


def halstead(nodo):
    h = h_visit_ast(nodo).total
    volumen = (h.N1 + h.N2) * math.log2(h.h1 + h.h2) if h.h1 + h.h2 else 0
    dificultad = (h.h1 / 2) * (h.N2 / h.h2) if h.h2 else 0
    if not (math.isclose(h.volume, volumen) and math.isclose(h.difficulty, dificultad)
            and math.isclose(h.effort, volumen * dificultad)):
        raise ValueError("No coinciden los cálculos de Halstead")
    return dict(op_distintos=h.h1, operandos_distintos=h.h2, op_totales=h.N1,
                operandos_totales=h.N2, volumen=h.volume, dificultad=h.difficulty,
                esfuerzo=h.effort)


def funciones(arbol):
    """Incluye definiciones anidadas por separado, sin añadir CC de clases."""
    padres = {h: p for p in ast.walk(arbol) for h in ast.iter_child_nodes(p)}
    tipos = (ast.FunctionDef, ast.AsyncFunctionDef)
    definiciones = [n for n in ast.walk(arbol) if isinstance(n, tipos)]
    for fn in sorted(definiciones, key=lambda n: n.lineno):
        ruta = [fn.name]
        padre = padres[fn]
        while padre in padres:
            if isinstance(padre, (ast.ClassDef, *tipos)):
                ruta.append(padre.name)
            padre = padres[padre]
        cc = ComplexityVisitor.from_ast(fn).functions[0].complexity
        yield dict(funcion=".".join(reversed(ruta)), linea=fn.lineno, fin=fn.end_lineno,
                   cc=cc, rango=cc_rank(cc), **halstead(fn))


def mod_python(ruta):
    return ruta.removesuffix(".py").removesuffix("/__init__").replace("/", ".")


def dependencias(arbol, ruta, indice):
    """Resuelve imports estáticos al módulo propio más específico del inventario."""
    paquete = ruta.rpartition("/")[0].replace("/", ".")
    registros = set()
    for n in ast.walk(arbol):
        if isinstance(n, ast.Import):
            destinos = [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom):
            base = resolve_name("." * n.level + (n.module or ""), paquete)
            destinos = [f"{base}.{a.name}" if f"{base}.{a.name}" in indice
                        else base for a in n.names]
        else:
            continue
        for nombre in destinos:
            if nombre in indice and indice[nombre] != ruta:
                registros.add((n.lineno, indice[nombre]))
    return sorted(registros)


def alcance(nombre, archivos, metodos, deps):
    grupos = {"backend": set(PAQUETES) | {"resto"}, "seleccion": set(PAQUETES)}
    seleccion = grupos.get(nombre, {nombre})
    filas = [f for f in archivos if f["modulo"] in seleccion]
    rutas = {f["archivo"] for f in filas}
    fns = [f for f in metodos if f["modulo"] in seleccion]
    top = fns[0]
    cc = [f["cc"] for f in fns]
    mayores = sum(c > 10 for c in cc)
    totales = {clave: sum(f[clave] for f in filas)
               for clave in ("ncloc", "cloc", "loc", "vacias", "clases")}
    salientes = {d["destino"] for d in deps
                 if d["archivo"] in rutas and d["destino"] not in rutas}
    entrantes = {d["archivo"] for d in deps
                 if d["archivo"] not in rutas and d["destino"] in rutas}
    return dict(archivos=len(filas), **totales,
                comentarios_pct=porcentaje(totales["cloc"], totales["loc"]),
                funciones=len(cc), cc_mediana=statistics.median(cc), cc_max=max(cc),
                cc_mayor_10=mayores, cc_mayor_10_pct=porcentaje(mayores, len(cc)),
                cc_top=top["funcion"], cc_archivo=top["archivo"], cc_linea=top["linea"],
                volumen=round(math.fsum(f["volumen"] for f in filas), 6),
                dificultad_mediana=round(statistics.median(f["dificultad"] for f in filas), 6),
                esfuerzo=round(math.fsum(f["esfuerzo"] for f in filas), 6),
                dependencias_externas=len(salientes), dependientes_externos=len(entrantes))


def csv_salida(nombre, filas):
    with (SALIDA / nombre).open("w", encoding="utf-8", newline="") as salida:
        escritor = csv.DictWriter(salida, fieldnames=list(filas[0]))
        escritor.writeheader()
        escritor.writerows(filas)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raiz", type=Path, help="Directorio que contiene taiga/ y tests/")
    args = parser.parse_args()
    if radon.__version__ != "6.0.1":
        parser.error("Para reproducir el análisis se requiere radon==6.0.1.")
    raiz = args.raiz.resolve()
    rutas = sorted(f.relative_to(raiz).as_posix() for f in (raiz / "taiga").rglob("*.py"))
    excluidos, inventario = [], {}
    for ruta in rutas:
        motivo = next((p for p in ruta.split("/") if p in EXCLUIR), None)
        if motivo:
            excluidos.append(dict(archivo=ruta, motivo=motivo))
            continue
        datos = (raiz / ruta).read_bytes().replace(b"\r\n", b"\n")
        inventario[ruta] = (hashlib.sha256(datos).hexdigest(), datos.decode("utf-8-sig"))
    huella = hashlib.sha256("".join(
        f"{r}\t{v[0]}\n" for r, v in inventario.items()).encode()).hexdigest()
    if huella != HUELLA:
        parser.error(f"Los archivos difieren del corte {COMMIT}. Verifica la carpeta y la versión.")
    indice = {mod_python(r): r for r in inventario}
    if len(indice) != len(inventario):
        parser.error("Dos archivos corresponden al mismo nombre de importación.")
    archivos, metodos, deps = [], [], []
    for ruta, (sha, texto) in inventario.items():
        arbol = ast.parse(texto, filename=ruta)
        modulo = next((m for m in PAQUETES if ruta.startswith(f"taiga/projects/{m}/")), "resto")
        ref = dict(modulo=modulo, archivo=ruta)
        locales = [dict(**ref, **reg) for reg in funciones(arbol)]
        metodos.extend(locales)
        relaciones = dependencias(arbol, ruta, indice)
        deps.extend(dict(**ref, linea=l, destino=d) for l, d in relaciones)
        archivos.append(dict(**ref, **lineas(texto),
                    clases=sum(isinstance(n, ast.ClassDef) for n in ast.walk(arbol)),
                    funciones=len(locales), cc_max=max((f["cc"] for f in locales), default=None),
                    dependencias=len({d for _, d in relaciones}), **halstead(arbol), sha256=sha))
    metodos.sort(key=lambda m: (-m["cc"], m["archivo"], m["linea"]))
    resumen = {n: alcance(n, archivos, metodos, deps)
               for n in ("backend", "seleccion", *PAQUETES)}
    ejemplo = next(f for f in metodos if f["archivo"] == "taiga/projects/tasks/api.py"
                   and f["funcion"] == "TaskViewSet.get_serializer_class")
    if (ejemplo["linea"], ejemplo["cc"], ejemplo["op_distintos"], ejemplo["operandos_distintos"],
        ejemplo["op_totales"], ejemplo["operandos_totales"]) != (75, 3, 2, 3, 2, 4):
        raise ValueError("Difiere la muestra de control de McCabe y Halstead.")
    for campo in ("loc", "ncloc", "cloc", "archivos", "clases", "funciones", "cc_mayor_10"):
        if sum(resumen[m][campo] for m in PAQUETES) != resumen["seleccion"][campo]:
            raise ValueError(f"Incoherencia en la suma de {campo}")
    salida = dict(commit=COMMIT, radon=radon.__version__, python=platform.python_version(),
                  huella_sha256=huella, archivos_excluidos=len(excluidos),
                  alcances=resumen, muestra=ejemplo)
    SALIDA.mkdir(exist_ok=True, parents=True)
    csv_salida("archivos.csv", archivos)
    csv_salida("funciones.csv", metodos)
    csv_salida("dependencias.csv", deps)
    csv_salida("excluidos.csv", excluidos)
    csv_salida("resumen.csv", [dict(alcance=k, **v) for k, v in resumen.items()])
    (SALIDA / "resumen.json").write_text(json.dumps(salida, indent=2, ensure_ascii=False)
                                        + "\n", encoding="utf-8")
    print(f"Taiga {COMMIT[:7]} / {len(archivos)} archivos / {len(metodos)} funciones")
    print(SALIDA)


if __name__ == "__main__":
    main()
