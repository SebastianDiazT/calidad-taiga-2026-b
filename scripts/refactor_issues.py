"""Variante experimental de incidencias. Solo escribe en una copia de laboratorio."""
import argparse
import ast
import csv
import difflib
import hashlib
import io
import itertools
import json
import math
import zipfile
from pathlib import Path
from types import SimpleNamespace

RUTA = "taiga/projects/issues/api.py"
SHA_ORIGINAL = "4b3af2e9acec4af679550d370f85def2c4d3a663727ab9edcc653f7a24eda072"
SHA_VARIANTE = "42249f21c20e2c536df3b1fc46c45e64ad2c3876abebcb5b75aa51d7f692c5f1"
NOMBRE = "pre_conditions_on_save"
BASE = Path(__file__).resolve().parents[1]
SALIDA = BASE / "evidencias" / "refactor"
COMMIT = "ac6755fa83cbeab3e713d4bccaa2530d3fe7e4f3"
ZIP_SHA = "1e41e69ee5f71bc1486717c7eb31eeb9f2ddc9773e2be930e826d58ca77a7eca"
CAMPOS = ("milestone", "status", "severity", "priority", "type")
ETIQUETAS = ("sprint", "status", "severity", "priority", "type")


def sha(datos):
    return hashlib.sha256(datos).hexdigest()


def metodo(arbol):
    clase = next(n for n in arbol.body if isinstance(n, ast.ClassDef) and n.name == "IssueViewSet")
    return next(n for n in clase.body if isinstance(n, ast.FunctionDef) and n.name == NOMBRE)


def transformar(original):
    """Deriva la tabla de relaciones y textos de los literales del método original."""
    if sha(original) != SHA_ORIGINAL:
        raise ValueError("La fuente no coincide con issues/api.py del corte ac6755f (LF).")
    lineas = original.decode("utf8").splitlines(keepends=True)
    bloque = metodo(ast.parse(original))
    reglas = []
    for condicion in bloque.body[:-1]:
        campo = condicion.test.values[0].attr
        mensaje = condicion.body[0].exc.args[0].args[0].value
        reglas.append((campo, mensaje))
    if tuple(campo for campo, _ in reglas) != CAMPOS:
        raise ValueError("Cambió el orden de las relaciones.")
    reemplazo = ["        checks = (\n"]
    for campo, mensaje in reglas:
        reemplazo.append(f'            ("{campo}", gettext_noop("{mensaje}")),\n')
    reemplazo += [
        "        )\n",
        "        for field, message in checks:\n",
        "            relation = getattr(obj, field)\n",
        "            if relation and relation.project != obj.project:\n",
        "                raise exc.PermissionDenied(_(message))\n",
        "\n",
    ]
    lineas[bloque.body[0].lineno - 1:bloque.body[-1].lineno - 1] = reemplazo
    imp = "from django.utils.translation import gettext as _\n"
    lineas[lineas.index(imp)] = "from django.utils.translation import gettext as _, gettext_noop\n"
    resultado = "".join(lineas).encode("utf8")
    compile(resultado, RUTA, "exec")
    if sha(resultado) != SHA_VARIANTE:
        raise ValueError("Difiere la identidad de la variante.")
    return resultado


def aplicar(repo):
    """Parchea únicamente una copia desechable llamada variante o refactor."""
    raiz = Path(repo).resolve(strict=True)
    archivo = raiz / RUTA
    if (raiz.name not in ("variante", "refactor") or (raiz / ".git").exists()
            or archivo.resolve(strict=True) != archivo or archivo.stat().st_nlink != 1):
        raise ValueError("Use una copia independiente, sin enlaces ni .git, llamada variante o refactor.")
    datos = transformar(archivo.read_bytes())
    temporal = archivo.with_name("api.py.cas-nuevo")
    with temporal.open("xb") as f:
        f.write(datos)
    temporal.replace(archivo)
    return archivo


def original_zip():
    datos = (BASE / "taiga-base.zip").read_bytes()
    if sha(datos) != ZIP_SHA:
        raise ValueError("Cambió el ZIP de referencia. No se ejecutará código distinto al verificado.")
    with zipfile.ZipFile(io.BytesIO(datos)) as z:
        return z.read("taiga-back-" + COMMIT + "/" + RUTA)


class Denegado(Exception):
    pass


class Padre:
    def pre_conditions_on_save(self, obj):
        self.delegaciones.append(obj)


def aislar(fuente):
    """Ejecuta solo el método bajo prueba. No importa el proyecto ni llama a Django."""
    clase = ast.parse("class Vista(Padre): pass")
    clase.body[0].body = [metodo(ast.parse(fuente))]
    identidad = lambda texto: texto
    entorno = dict(Padre=Padre, exc=SimpleNamespace(PermissionDenied=Denegado),
                   gettext_noop=identidad, _=identidad)
    exec(compile(clase, RUTA, "exec"), entorno)
    return entorno["Vista"]


def ejecutar(clase, patron):
    instancia = clase()
    instancia.delegaciones = []
    caso = SimpleNamespace(project=1)
    for campo, valor in zip(CAMPOS, patron):
        setattr(caso, campo, None if valor == "0" else SimpleNamespace(project=int(valor)))
    try:
        resultado = instancia.pre_conditions_on_save(caso)
    except Denegado as err:
        if instancia.delegaciones:
            raise ValueError("Delegación indebida tras rechazo")
        return str(err)
    if resultado is not None or len(instancia.delegaciones) != 1 or instancia.delegaciones[0] is not caso:
        raise ValueError("La delegación esperada al método padre cambió")
    return "delega"


def equivalencia(antes, despues):
    vistas = [aislar(f) for f in (antes, despues)]
    filas = []
    for i, patron in enumerate(itertools.product("012", repeat=len(CAMPOS)), start=1):
        esperado = "delega"
        if "2" in patron:
            primer_campo = ETIQUETAS[patron.index("2")]
            esperado = f"You don't have permissions to set this {primer_campo} to this issue."
        base, variante = (ejecutar(vista, patron) for vista in vistas)
        if base != esperado or variante != esperado:
            raise ValueError(f"Patrón {patron} inconsistente con el resultado esperado")
        filas.append(dict(id=f"EQ-{i:03}", **dict(zip(CAMPOS, patron)),
                          esperado=esperado, original=base, variante=variante))
    return filas


def calcular_halstead(h1, h2, n1, n2):
    volumen = (n1 + n2) * math.log2(h1 + h2)
    dificultad = h1 * n2 / (2 * h2)
    return dict(op_distintos=h1, operandos_distintos=h2, op_totales=n1, operandos_totales=n2,
                volumen=round(volumen, 6), dificultad=round(dificultad, 6),
                esfuerzo=round(volumen * dificultad, 6))


def medir_metodo(fuente, usar_radon):
    """Recuento independiente limitado a los nodos presentes en las dos versiones fijadas."""
    arbol = ast.parse(fuente)
    fn = metodo(arbol)
    cc, operadores, operandos = 1, [], []
    for n in ast.walk(fn):
        if isinstance(n, (ast.If, ast.For)):
            cc += 1
        elif isinstance(n, ast.BoolOp):
            cc += len(n.values) - 1
            operadores.append(type(n.op))
            operandos.extend(n.values)
        elif isinstance(n, ast.Compare):
            operadores.extend(map(type, n.ops))
            operandos.extend([n.left, *n.comparators])
    claves = [n.attr if isinstance(n, ast.Attribute) else n.id if isinstance(n, ast.Name)
              else n for n in operandos]
    hal = calcular_halstead(len(set(operadores)), len(set(claves)), len(operadores), len(claves))
    texto = ast.get_source_segment(fuente.decode("utf8"), fn)
    loc = sum(bool(linea.strip()) for linea in texto.splitlines())
    archivo_loc = sum(bool(linea.strip()) for linea in fuente.splitlines())
    if usar_radon:
        import estaticas
        if estaticas.radon.__version__ != "6.0.1":
            raise ValueError("El cálculo de referencia usa Radon 6.0.1.")
        medicion = next(m for m in estaticas.funciones(arbol)
                        if m["funcion"] == "IssueViewSet." + NOMBRE)
        if (cc != medicion["cc"] or any(round(medicion[k], 6) != v for k, v in hal.items())
                or loc != estaticas.lineas(texto)["loc"]):
            raise ValueError("El recuento de control no coincide con el análisis de Radon")
    return dict(linea=fn.lineno, fin=fn.end_lineno, loc=loc, cc=cc, **hal, loc_api=archivo_loc)


def como_csv(filas):
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=list(filas[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(filas)
    return buffer.getvalue()


def construir(usar_radon=False):
    original = original_zip()
    variante = transformar(original)
    parche = "".join(difflib.unified_diff(original.decode().splitlines(True),
                     variante.decode().splitlines(True), "a/" + RUTA, "b/" + RUTA))
    pruebas = equivalencia(original, variante)
    mediciones = [dict(version=nombre, **medir_metodo(fuente, usar_radon))
                  for nombre, fuente in (("original", original), ("variante", variante))]
    delega = sum(f["esperado"] == "delega" for f in pruebas)
    datos = dict(commit=COMMIT, archivo=RUTA, funcion="IssueViewSet." + NOMBRE,
                 sha256_original=sha(original), sha256_variante=sha(variante),
                 sha256_parche=sha(parche.encode("utf8")), radon="6.0.1",
                 casos_aislados=len(pruebas), delegaciones=delega, rechazos=len(pruebas) - delega,
                 original=mediciones[0], variante=mediciones[1])
    return {"issues.diff": parche, "comparacion.csv": como_csv(mediciones),
            "equivalencia.csv": como_csv(pruebas),
            "resumen.json": json.dumps(datos, indent=2, ensure_ascii=False) + "\n"}


def verificar():
    for archivo, esperado in construir().items():
        if (SALIDA / archivo).read_text(encoding="utf8") != esperado:
            raise ValueError("La evidencia no coincide con el control de refactorización en " + archivo)
    print("Refactor verificado. 243 patrones aislados y métricas contrastados con el código.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modos = parser.add_mutually_exclusive_group(required=True)
    modos.add_argument("--medir", action="store_true", help="Recalcula y guarda la evidencia con Radon.")
    modos.add_argument("--verificar", action="store_true", help="Contrasta las evidencias con Python estándar.")
    modos.add_argument("--aplicar", type=Path, metavar="COPIA", help="Parchea una copia llamada variante o refactor.")
    args = parser.parse_args()
    if args.aplicar:
        print(aplicar(args.aplicar))
        return
    if args.medir:
        datos = construir(usar_radon=True)
        SALIDA.mkdir(parents=True, exist_ok=True)
        for archivo, texto in datos.items():
            (SALIDA / archivo).write_bytes(texto.encode("utf8"))
    verificar()


if __name__ == "__main__":
    main()
