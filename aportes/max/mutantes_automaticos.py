"""Mutantes generados por reglas sobre las nueve funciones del estudio, sin elegirlos a mano.

Uso: python mutantes_automaticos.py RUTA_RAIZ_TAIGA [--salida CARPETA]
Reglas: quitar un operando de and, cambiar una comparación, negar una condición, invertir True o
False, cambiar all por any, vaciar una acción de una lista y quitar una asignación o un raise.
"""
import argparse
import ast
import copy
import csv
import hashlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace as Objeto

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1] / "scripts"))
import aisladas as A  # noqa: E402

COMPARACION = {ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Is: ast.IsNot, ast.IsNot: ast.Is,
               ast.In: ast.NotIn, ast.NotIn: ast.In}

# Casos añadidos después de revisar los supervivientes. (código, función, entrada, esperado)
NUEVOS = {
    "tasks": [("sin_historia", A.GUARDA, {"user_story": None}, "acepta"),
              ("sin_estado_guardar", A.GUARDA, {"status": None}, "acepta"),
              ("solo_historia_con_sprint", A.GUARDA, {"milestone": None, "sprint_historia": True}, "acepta")],
    "issues": [("sin_" + c, A.GUARDA, {c: None}, "acepta") for c in ("status", "severity", "priority", "type")],
    "userstories": [("sin_" + c, A.GUARDA, {c: None}, "acepta") for c in ("status", "swimlane")],
}


def cambios(nodo):
    """Devuelve (regla, aplicar) para un nodo. aplicar modifica el nodo copiado."""
    if isinstance(nodo, ast.BoolOp):
        for i in range(len(nodo.values)):
            def quitar(n, i=i):
                del n.values[i]
            yield f"quitar operando {i + 1}", quitar
    if isinstance(nodo, ast.Compare) and type(nodo.ops[0]) in COMPARACION:
        yield "cambiar comparación", lambda n: n.ops.__setitem__(0, COMPARACION[type(n.ops[0])]())
    if isinstance(nodo, (ast.If, ast.IfExp)):
        yield "negar condición", lambda n: setattr(n, "test", ast.UnaryOp(ast.Not(), n.test))
    if isinstance(nodo, ast.Constant) and isinstance(nodo.value, bool):
        yield "invertir booleano", lambda n: setattr(n, "value", not n.value)
    if isinstance(nodo, ast.Call) and isinstance(nodo.func, ast.Name) and nodo.func.id == "all":
        yield "all por any", lambda n: setattr(n.func, "id", "any")
    if isinstance(nodo, ast.List) and nodo.elts and all(isinstance(e, ast.Constant) for e in nodo.elts):
        for i in range(len(nodo.elts)):
            def vaciar(n, i=i):
                del n.elts[i]
            yield f"quitar elemento {i + 1}", vaciar
    if isinstance(nodo, (ast.If, ast.FunctionDef)):
        for campo in ("body", "orelse"):
            for i, s in enumerate(getattr(nodo, campo, [])):
                if isinstance(s, (ast.Assign, ast.Raise)):
                    def anular(n, campo=campo, i=i):
                        getattr(n, campo)[i] = ast.copy_location(ast.Pass(), getattr(n, campo)[i])
                    yield "quitar " + ("asignación" if isinstance(s, ast.Assign) else "raise"), anular


def generar(texto, nombre):
    """Una modificación por mutante, en orden de aparición."""
    arbol = ast.parse(texto)
    for pos, nodo in enumerate(ast.walk(arbol)):
        if not (isinstance(nodo, ast.FunctionDef) and nodo.name == nombre[0]):
            continue
        if nombre[1] and nodo not in next(c for c in arbol.body if isinstance(c, ast.ClassDef)
                                          and c.name == nombre[1]).body:
            continue
        for j, interno in enumerate(ast.walk(nodo)):
            for regla, aplicar in cambios(interno):
                nuevo = copy.deepcopy(arbol)
                objetivo = list(ast.walk(list(ast.walk(nuevo))[pos]))[j]
                antes = ast.unparse(objetivo).splitlines()[0]
                aplicar(objetivo)
                for n in ast.walk(nuevo):   # un and con un solo operando es el operando
                    for campo, valor in ast.iter_fields(n):
                        if isinstance(valor, ast.BoolOp) and len(valor.values) == 1:
                            setattr(n, campo, valor.values[0])
                        elif isinstance(valor, list):
                            valor[:] = [v.values[0] if isinstance(v, ast.BoolOp) and len(v.values) == 1
                                        else v for v in valor]
                yield regla, interno.lineno, antes, ast.unparse(nuevo)


def ejecutar(caso, vista, cierre):
    """Igual que el estudio original. Una excepción inesperada también delata el cambio."""
    try:
        if not isinstance(caso["entrada"], dict):
            return A.ejecutar(caso, vista, cierre)
        obj = A.objeto(caso["modulo"], "válido")
        datos = dict(caso["entrada"])
        sprint = datos.pop("sprint_historia", False)
        for campo, valor in datos.items():
            setattr(obj, campo, valor)
            setattr(obj, campo + "_id", None)
        if sprint:
            obj.user_story.milestone = Objeto(id=9, project=1)
        try:
            vista().pre_conditions_on_save(obj)
        except (A.WrongArguments, A.PermissionDenied) as e:
            return type(e).__name__
        return "acepta"
    except Exception as e:
        return "error " + type(e).__name__


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("raiz", type=Path)
    cli.add_argument("--salida", type=Path, default=AQUI / "evidencia")
    args = cli.parse_args()
    raiz = args.raiz.resolve() / "taiga" / "projects"
    filas, resumen = [], {"commit": A.COMMIT, "modulos": {}}
    fases = ("base", "sin_by_ref", "ampliada", "ampliada_mas_nuevos")
    for modulo, tipo in A.TIPOS.items():
        fuentes = {}
        for ruta, h in A.HUELLAS.items():
            if ruta.startswith(modulo + "/"):
                crudo = (raiz / ruta).read_bytes().replace(b"\r\n", b"\n")
                if hashlib.sha256(crudo).hexdigest() != h:
                    cli.error(ruta + " difiere del corte estudiado")
                fuentes[raiz / ruta] = crudo.decode("utf-8")
        todos = A.casos(modulo)
        extra = [dict(id=f"MX-{tipo[0]}-{c}", modulo=modulo, base=False, funcion=f, entrada=e, esperado=r)
                 for c, f, e, r in NUEVOS[modulo]]
        suites = {"base": [c for c in todos if c["base"]],
                  "sin_by_ref": [c for c in todos if not c["id"].endswith("-by_ref")],
                  "ampliada": todos, "ampliada_mas_nuevos": todos + extra}
        vista, cierre, _ = A.extraer(modulo, fuentes)
        for c in todos + extra:
            real = ejecutar(c, vista, cierre)
            if real != c["esperado"]:
                raise RuntimeError(f"{c['id']} falla en el código original: {real}")
        total = 0
        for ruta, texto in fuentes.items():
            nombres = ([(A.SELECTOR, tipo + "ViewSet"), (A.GUARDA, tipo + "ViewSet")]
                       if ruta.name == "api.py" else [(A.CIERRE[modulo], None)])
            for nombre in nombres:
                for regla, linea, antes, mutado in generar(texto, nombre):
                    total += 1
                    vista, cierre, _ = A.extraer(modulo, {**fuentes, ruta: mutado})
                    fila = dict(id=f"MA-{tipo[0]}-{total:02}", modulo=modulo, archivo=ruta.name, funcion=nombre[0],
                                linea=linea, regla=regla, codigo=antes)
                    for fase, casos in suites.items():
                        fila[fase] = " ".join(c["id"] for c in casos if ejecutar(c, vista, cierre) != c["esperado"])
                    filas.append(fila)
        resumen["modulos"][modulo] = {"mutantes": total, "casos": {k: len(v) for k, v in suites.items()}}
    for modulo, r in resumen["modulos"].items():
        r["detectados"] = {f: sum(bool(x[f]) for x in filas if x["modulo"] == modulo) for f in fases}
    resumen["total"] = {"mutantes": len(filas),
                        "casos": {f: sum(r["casos"][f] for r in resumen["modulos"].values()) for f in fases},
                        "detectados": {f: sum(bool(x[f]) for x in filas) for f in fases}}
    resumen["supervivientes_finales"] = [x["id"] for x in filas if not x["ampliada_mas_nuevos"]]
    args.salida.mkdir(parents=True, exist_ok=True)
    with (args.salida / "mutantes_automaticos.csv").open("w", newline="", encoding="utf-8-sig") as fd:
        w = csv.DictWriter(fd, list(filas[0]))
        w.writeheader()
        w.writerows(filas)
    (args.salida / "mutantes_resumen.json").write_text(
        json.dumps(resumen, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(resumen["total"], ensure_ascii=False, indent=2))
    for x in filas:
        if not x["ampliada"]:
            estado = "lo detecta un caso nuevo" if x["ampliada_mas_nuevos"] else "SOBREVIVE"
            print(f"{x['id']} {x['archivo']}:{x['linea']} {x['regla']} | {x['codigo']} -> {estado}")


if __name__ == "__main__":
    main()
