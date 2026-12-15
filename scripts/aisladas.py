"""Caja blanca sobre nueve funciones de taiga-back. Uso: python scripts/aisladas.py RUTA_RAIZ_TAIGA"""
import argparse
import ast
import csv
import hashlib
import io
import json
import platform
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace as Objeto

import coverage

COMMIT = "ac6755fa83cbeab3e713d4bccaa2530d3fe7e4f3"
SALIDA = Path(__file__).resolve().parents[1] / "evidencias" / "aisladas"
# SHA-256 de los seis archivos con saltos de línea LF. Se verifican antes de compilar.
HUELLAS = {
    "tasks/api.py": "4c96219d0d418b45b87b6f00b48b114890a830797027102ba3687d7d235b142d",
    "tasks/signals.py": "d2fa3a3604cebdd351e57b759e93f9a4d77ac0460ddca059b684863b45644778",
    "issues/api.py": "4b3af2e9acec4af679550d370f85def2c4d3a663727ab9edcc653f7a24eda072",
    "issues/signals.py": "e91f88c3a8a490b5b6e95ec507c810142575d4a97c31bf27c7dafc53c2f8c8c5",
    "userstories/api.py": "76d894c52febb1f724fa93dab14b9079461ae5f1f0963ac0adc62d481947e075",
    "userstories/services.py": "d98c311f81e935a5a03bf02ad8f4981ee868f91c8df7cef3b2a71cf8a3564daa",
}
TIPOS = {"tasks": "Task", "issues": "Issue", "userstories": "UserStory"}
RELACIONES = {
    "tasks": ["milestone", "user_story", "status"],
    "issues": ["milestone", "status", "severity", "priority", "type"],
    "userstories": ["milestone", "status", "swimlane"],
}
SELECTOR = "get_serializer_class"
GUARDA = "pre_conditions_on_save"
CIERRE = {"tasks": "set_finished_date_when_edit_task",
          "issues": "set_finished_date_when_edit_issue",
          "userstories": "calculate_userstory_is_closed"}
ANTERIOR = datetime(2025, 3, 1, tzinfo=timezone.utc)
AHORA = datetime(2025, 3, 2, tzinfo=timezone.utc)


class WrongArguments(Exception):
    pass


class PermissionDenied(Exception):
    pass


class Base:
    def pre_conditions_on_save(self, obj):
        # Se aísla la validación local del resto de la jerarquía de vistas.
        pass


def extraer(modulo, fuentes):
    """Mantiene nodos, números de línea y nombres de archivo de los métodos bajo prueba."""
    tipo = TIPOS[modulo]
    clase = tipo + "ViewSet"
    nombres = [tipo + sufijo + "Serializer" for sufijo in ("", "List", "Neighbors", "OnlyRef", "Light")]
    entorno = dict(Base=Base, serializers=Objeto(**{n: n for n in nombres}),
                   exc=Objeto(WrongArguments=WrongArguments, PermissionDenied=PermissionDenied),
                   _=lambda s: s, timezone=Objeto(now=lambda: AHORA))
    unidades = []
    for ruta, texto in fuentes.items():
        arbol = ast.parse(texto, filename=str(ruta))
        if ruta.name == "api.py":
            nodo = next(n for n in arbol.body if isinstance(n, ast.ClassDef) and n.name == clase)
            nodo.bases = [ast.Name(id="Base", ctx=ast.Load())]
            nodo.body = [f for f in nodo.body if isinstance(f, ast.FunctionDef) and f.name in (SELECTOR, GUARDA)]
            unidades.extend((ruta, clase + "." + f.name, f) for f in nodo.body)
        else:
            nodo = next(f for f in arbol.body if isinstance(f, ast.FunctionDef) and f.name == CIERRE[modulo])
            unidades.append((ruta, nodo.name, nodo))
        arbol.body = [nodo]
        exec(compile(ast.fix_missing_locations(arbol), str(ruta), "exec"), entorno)
    return entorno[clase], entorno[CIERRE[modulo]], unidades


def casos(modulo):
    """El resultado esperado se fija por caso, antes de invocar la implementación."""
    tipo = TIPOS[modulo]
    lista = []

    def agregar(codigo, base, funcion, entrada, esperado):
        lista.append(dict(id=f"CA-{tipo[0]}-{codigo}", modulo=modulo, base=base,
                          funcion=funcion, entrada=entrada, esperado=esperado))

    for accion, sufijo in [("retrieve", "Neighbors"), ("list", "List"), ("by_ref", "Neighbors"), ("create", "")]:
        agregar(accion, accion in ("retrieve", "list"), SELECTOR, [accion, {}], tipo + sufijo + "Serializer")
    if modulo == "userstories":
        for codigo, parametros, sufijo in [
            ("referencias", {"only_ref": "1"}, "OnlyRef"),
            ("panel", {"dashboard": "1"}, "Light"),
            ("prioridad", {"only_ref": "1", "dashboard": "1"}, "OnlyRef"),
        ]:
            agregar(codigo, False, SELECTOR, ["list", parametros], tipo + sufijo + "Serializer")

    agregar("valido", True, GUARDA, "válido", "acepta")
    agregar("sin_sprint", False, GUARDA, "sin sprint", "acepta")
    rechazo = "WrongArguments" if modulo == "tasks" else "PermissionDenied"
    for campo in RELACIONES[modulo]:
        agregar(campo, False, GUARDA, campo, rechazo)
    if modulo == "tasks":
        agregar("sprints", False, GUARDA, "sprints distintos", rechazo)

    if modulo != "userstories":
        for codigo, cerrado, fecha, esperado in [
            ("cerrar", True, None, "actual"),
            ("reabrir", False, "anterior", None),
            ("sin_estado", None, "anterior", "anterior"),
            ("ya_cerrado", True, "anterior", "anterior"),
            ("abierto", False, None, None),
        ]:
            agregar(codigo, codigo == "cerrar", CIERRE[modulo], [cerrado, fecha], esperado)
    else:
        for codigo, cerrado, tareas, esperado in [
            ("cerrar", True, [], True),
            ("abierto", False, [], False),
            ("sin_estado", None, [True], False),
            ("todas", False, [True, True], True),
            ("mixto", True, [True, False], False),
            ("tarea_sin_estado", True, [True, None], False),
            ("ninguna", True, [False, False], False),
        ]:
            agregar(codigo, codigo == "cerrar", CIERRE[modulo], [cerrado, tareas], esperado)
    return lista


def objeto(modulo, entrada):
    obj = Objeto(project=1)
    for i, campo in enumerate(RELACIONES[modulo], 1):
        relacion = Objeto(id=i, project=2 if campo == entrada else 1)
        if campo == "milestone" and entrada == "sin sprint":
            relacion = None
        setattr(obj, campo, relacion)
        setattr(obj, campo + "_id", relacion.id if relacion else None)
    if modulo == "tasks":
        obj.user_story.milestone = Objeto(id=9, project=1) if entrada == "sprints distintos" else obj.milestone
    return obj


def ejecutar(caso, vista, cierre):
    modulo, datos = caso["modulo"], caso["entrada"]
    if caso["funcion"] == SELECTOR:
        instancia = vista()
        instancia.action, parametros = datos
        instancia.request = Objeto(QUERY_PARAMS=parametros.copy())
        return instancia.get_serializer_class()
    if caso["funcion"] == GUARDA:
        try:
            vista().pre_conditions_on_save(objeto(modulo, datos))
        except (WrongArguments, PermissionDenied) as e:
            return type(e).__name__
        return "acepta"

    def estado(valor):
        return None if valor is None else Objeto(is_closed=valor)

    item = Objeto(status=estado(datos[0]))
    if modulo == "userstories":
        tareas = [Objeto(status=estado(valor)) for valor in datos[1]]
        item.tasks = Objeto(count=lambda: len(tareas), all=lambda: tareas)
        return cierre(item)
    item.finished_date = ANTERIOR if datos[1] else None
    cierre(None, item)
    return {ANTERIOR: "anterior", AHORA: "actual", None: None}[item.finished_date]


def medir(modulo, fuentes, seleccion, fase):
    vista, cierre, unidades = extraer(modulo, fuentes)
    cov = coverage.Coverage(branch=True, config_file=False, data_file=None, include=list(map(str, fuentes)))
    resultados = []
    with cov.collect():
        for caso in seleccion:
            real = ejecutar(caso, vista, cierre)
            resultados.append(dict(fase=fase, **caso, observado=real, aprobado=real == caso["esperado"]))
    salida = io.StringIO()
    with redirect_stdout(salida):
        cov.json_report(outfile="-")
    archivos = {Path(k).resolve(): v for k, v in json.loads(salida.getvalue())["files"].items()}
    funciones = []
    for ruta, nombre, nodo in unidades:
        detalle = archivos[ruta]["functions"][nombre]
        # En este subconjunto solo hay if/elif, operadores booleanos y una comprensión sin filtros.
        cc = 1 + sum(1 for x in ast.walk(nodo) if isinstance(x, (ast.If, ast.comprehension)))
        cc += sum(len(x.values) - 1 for x in ast.walk(nodo) if isinstance(x, ast.BoolOp))
        funciones.append(dict(modulo=modulo, archivo=f"taiga/projects/{modulo}/{ruta.name}", funcion=nombre,
                              inicio=nodo.lineno, fin=nodo.end_lineno, complejidad=cc, **detalle))
    return resultados, funciones


def mutaciones(modulo):
    """Una sustitución por ejecución. Cada número de línea corresponde al archivo original."""
    tipo = TIPOS[modulo]
    inicio = {"tasks": 76, "issues": 81, "userstories": 95}[modulo]
    yield "api.py", inicio, ', "by_ref"', ""
    normal, lista = tipo + "Serializer", tipo + "ListSerializer"
    yield "api.py", inicio + (8 if modulo == "userstories" else 4), lista, normal
    yield "api.py", inicio + (10 if modulo == "userstories" else 6), normal, lista
    for linea in {"tasks": (101, 104, 107, 110), "issues": (160, 164, 168, 172, 176),
                  "userstories": (189, 193, 197)}[modulo]:
        yield "api.py", linea, "if ", "if False and "
    if modulo == "userstories":
        yield "api.py", 100, "UserStoryOnlyRefSerializer", lista
        yield "api.py", 102, "UserStoryLightSerializer", lista
        yield "services.py", 457, "False", "True"
        yield "services.py", 460, "user_story.status.is_closed", "False"
        yield "services.py", 462, "all(", "any("
    else:
        linea = 97 if modulo == "tasks" else 31
        yield "signals.py", linea, " and not instance.finished_date", ""
        yield "signals.py", linea + 1, "timezone.now()", "None"
        yield "signals.py", linea + 3, " = None", " = instance.finished_date"


def mutar(modulo, fuentes, pruebas):
    for n, (archivo, linea, origen, cambio) in enumerate(mutaciones(modulo), 1):
        ruta = next(p for p in fuentes if p.name == archivo)
        lineas = fuentes[ruta].splitlines(keepends=True)
        if lineas[linea - 1].count(origen) != 1:
            raise ValueError(f"Mutación ambigua en {ruta}:{linea}")
        lineas[linea - 1] = lineas[linea - 1].replace(origen, cambio)
        vista, cierre, _ = extraer(modulo, {**fuentes, ruta: "".join(lineas)})
        datos = dict(id=f"MU-{TIPOS[modulo][0]}-{n:02}", modulo=modulo, archivo=archivo,
                     linea=linea, original=origen, reemplazo=cambio)
        for fase, seleccion in pruebas.items():
            datos[fase] = [c["id"] for c in seleccion if ejecutar(c, vista, cierre) != c["esperado"]]
        yield datos


def resumen(fases, resultados, funciones, mutantes):
    informe = {}
    for fase in fases:
        pruebas = [r for r in resultados if r["fase"] == fase]
        metricas = [f["summary"] for f in funciones[fase]]
        ramas = sum(m["num_branches"] for m in metricas)
        cubiertas = sum(m["covered_branches"] for m in metricas)
        detectados = sum(bool(m[fase]) for m in mutantes)
        informe[fase] = dict(casos=len(pruebas), aprobados=sum(p["aprobado"] for p in pruebas),
                            ramas=ramas, cubiertas=cubiertas, cobertura_pct=round(100*cubiertas/ramas, 2),
                            mutantes=len(mutantes), detectados=detectados,
                            mutacion_pct=round(100*detectados/len(mutantes), 2))
    a, d = informe["antes"], informe["despues"]
    informe["ganancia_pp"] = round(100*(d["cubiertas"]-a["cubiertas"])/a["ramas"], 2)
    return informe


def guardar_csv(nombre, filas):
    with (SALIDA / nombre).open("w", encoding="utf-8-sig", newline="") as archivo:
        tabla = csv.DictWriter(archivo, fieldnames=list(filas[0]))
        tabla.writeheader()
        for fila in filas:
            tabla.writerow({k: v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
                            for k, v in fila.items()})


def guardar_json(nombre, valor):
    (SALIDA / nombre).write_text(json.dumps(valor, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("raiz", type=Path, help="Carpeta que contiene taiga/ y tests/")
    raiz = cli.parse_args().raiz.resolve() / "taiga" / "projects"
    archivos = {}
    for nombre, huella in HUELLAS.items():
        ruta = raiz / nombre
        datos = ruta.read_bytes().replace(b"\r\n", b"\n")
        if hashlib.sha256(datos).hexdigest() != huella:
            cli.error(f"{nombre} difiere del commit {COMMIT}")
        archivos[ruta] = datos.decode("utf-8")

    informe = dict(commit=COMMIT, python=platform.python_version(), coverage=coverage.__version__,
                   sha256_lf=HUELLAS, modulos={})
    fases = ("antes", "despues", "sin_by_ref")
    resultados, mutantes = [], []
    funciones = {fase: [] for fase in fases}
    for modulo in TIPOS:
        fuentes = {p: t for p, t in archivos.items() if p.parent.name == modulo}
        todos = casos(modulo)
        pruebas = {"antes": [c for c in todos if c["base"]], "despues": todos,
                   "sin_by_ref": [c for c in todos if not c["id"].endswith("-by_ref")]}
        casos_modulo, detalle = [], {}
        for fase in fases:
            filas, detalle[fase] = medir(modulo, fuentes, pruebas[fase], fase)
            casos_modulo.extend(filas)
            funciones[fase].extend(detalle[fase])
        for base, final, control in zip(*detalle.values(), strict=True):
            def universo(f):
                return (f["funcion"], sorted(f["executed_branches"] + f["missing_branches"]))
            if not universo(base) == universo(final) == universo(control):
                raise RuntimeError("El conjunto de ramas cambió entre mediciones")
        if not all(r["aprobado"] for r in casos_modulo):
            raise RuntimeError(f"Fallo en el original, no se puntúan mutantes: {casos_modulo}")
        cambios = list(mutar(modulo, fuentes, pruebas))
        informe["modulos"][modulo] = resumen(fases, casos_modulo, detalle, cambios)
        mutantes.extend(cambios)
        resultados.extend(casos_modulo)
    informe["total"] = resumen(fases, resultados, funciones, mutantes)
    SALIDA.mkdir(exist_ok=True, parents=True)
    guardar_csv("casos.csv", resultados)
    guardar_csv("mutaciones.csv", mutantes)
    guardar_json("cobertura.json", funciones)
    guardar_json("resumen.json", informe)
    print(json.dumps(informe, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
