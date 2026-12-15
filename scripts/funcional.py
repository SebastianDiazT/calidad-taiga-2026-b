"""Reproduce el conteo manual acotado del anexo Tamano_funcional.md con Python 3.10+."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from decimal import Decimal
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
COMMIT = "ac6755fa83cbeab3e713d4bccaa2530d3fe7e4f3"
FUENTE = BASE.parent / f"taiga-back-{COMMIT}"
DESTINO = BASE / "evidencias" / "funcional"
HUELLA = "cc084f19792ff7931c3c5444e4b6e454f7d587b2bd3d3f682edd9408710376ec"

# Transcripción de la diapositiva 17. Conservar el orden externo/interno del curso.
PESOS = {"EE": (3, 4, 6), "SE": (4, 5, 7), "CE": (3, 4, 6),
         "FE": (7, 10, 15), "FI": (5, 7, 10)}
CLASES = ("simple", "medio", "complejo")

# Cada referencia incluye el intervalo de líneas y un texto comprobable en ese intervalo.
REFERENCIAS = {
    "RUT": ("taiga/routers.py", 194, 210, "IssueViewSet"),
    "MAP": ("taiga/base/routers.py", 78, 103, "partial_update"),
    "API": ("taiga/base/api/viewsets.py", 177, 191, "ModelCrudViewSet"),
    "ALT": ("taiga/base/api/mixins.py", 77, 96, "force_insert=True"),
    "CON": ("taiga/base/api/mixins.py", 135, 148, "def retrieve"),
    "CAM": ("taiga/base/api/mixins.py", 151, 193, "force_update=True"),
    "VER": ("taiga/projects/occ/mixins.py", 21, 84, "both_modified"),
    "EST": ("taiga/projects/mixins/serializers.py", 49, 70, "obj.status.name"),
    "CFG": ("taiga/projects/models.py", 130, 164, "default_issue_type"),
    "CAT": ("taiga/routers.py", 79, 90, "TaskStatusViewSet"),
    "CFG1": ("taiga/projects/models.py", 603, 615, "UserStoryStatus"),
    "CFG2": ("taiga/projects/models.py", 704, 714, "TaskStatus"),
    "CFG3": ("taiga/projects/models.py", 774, 869, "IssueStatus"),
    "TM": ("taiga/projects/tasks/models.py", 23, 120, "default_task_status"),
    "IM": ("taiga/projects/issues/models.py", 23, 136, "default_severity"),
    "HM": ("taiga/projects/userstories/models.py", 65, 167, "default_us_status"),
    "TS": ("taiga/projects/tasks/serializers.py", 25, 82, "description = Field"),
    "IS": ("taiga/projects/issues/serializers.py", 24, 71, "description = Field"),
    "HS": ("taiga/projects/userstories/serializers.py", 37, 162, "description = Field"),
    "TV": ("taiga/projects/tasks/api.py", 40, 111, "obj.status.project"),
    "IV": ("taiga/projects/issues/api.py", 41, 180, "obj.status.project"),
    "HV": ("taiga/projects/userstories/api.py", 49, 207, "obj.status.project"),
    "TT": ("tests/integration/test_tasks.py", 112, 126, "default_task_status"),
    "IT": ("tests/integration/test_issues.py", 127, 149, "default_issue_status"),
    "HT": ("tests/integration/test_userstories.py", 181, 195, "default_us_status"),
    "OCC": ("tests/integration/test_occ.py", 37, 63, "response.status_code == 400"),
    "LOG1": ("CHANGELOG.md", 889, 894, "story, task or issue"),
    "LOG2": ("CHANGELOG.md", 962, 969, "Change status"),
    "LOG3": ("CHANGELOG.md", 128, 144, "tg-4600"),
    "ASY": ("settings/common.py", 47, 53, "CELERY_ENABLED = False"),
    "ARR": ("docker/entrypoint.sh", 11, 32, "manage.py migrate"),
    "INS": ("docker/Dockerfile", 7, 52, "COPY requirements.txt"),
}

# Valoraciones del escenario, no datos de producción ni respuestas de usuarios.
FACTORES = [
    ("Copias de seguridad y recuperación fiables", 0, "Fuera del escenario de operaciones unitarias. No se presupone ningún objetivo de recuperación.", "ALT CON CAM"),
    ("Comunicación de datos", 5, "Las nueve operaciones requieren intercambio entre el cliente y la API.", "MAP RUT"),
    ("Funciones distribuidas", 1, "Hay soporte asíncrono opcional, desactivado en la configuración común. No se presupone un clúster.", "ASY"),
    ("Rendimiento", 2, "La lectura de detalle incluye carga de relaciones con select_related. No se conoce un objetivo de latencia.", "TV IV HV"),
    ("Configuración muy usada", 0, "No se ha definido saturación ni una carga de producción para esta estimación.", "ARR"),
    ("Entrada interactiva de datos", 4, "Seis operaciones permiten a la persona registrar o modificar datos. Se supone un cliente interactivo.", "ALT CAM"),
    ("Facilidad operativa", 2, "El arranque automatiza migraciones y carga de plantillas. Se desconoce el esfuerzo real de operación.", "ARR"),
    ("Actualización interactiva", 5, "Guardar cambios de estado con control de versiones es central para el flujo.", "VER CAM"),
    ("Interfaces complejas", 2, "La vista de detalle combina datos principales y del estado. No se incluyen paneles ni integraciones externas.", "EST TS IS HS"),
    ("Procesamiento complejo", 3, "Hay reglas de proyecto, valores predeterminados y comparación de campos en ediciones concurrentes.", "VER TV IV HV"),
    ("Reusabilidad", 4, "Los tres recursos comparten operaciones y componentes de serialización.", "API TV IV HV EST"),
    ("Facilidad de instalación", 2, "Existen instrucciones para construir una imagen y arrancar el servicio. No se ha cronometrado la instalación.", "INS ARR"),
    ("Múltiples sitios", 0, "El escenario presupone una sola instalación. No se requieren sedes coordinadas.", "ARR"),
    ("Facilidad de cambios", 3, "Los proyectos pueden configurar estados y valores por defecto. Se conserva lógica específica por recurso.", "CFG CAT TV IV HV"),
]


def inventario():
    # Proyección funcional seleccionada. No son todos los atributos del JSON.
    for clave, modulo, nombre in (("T", "tasks", "tarea"), ("I", "issues", "incidencia"),
                                  ("H", "userstories", "historia de usuario")):
        extra = ["type", "priority", "severity"] if clave == "I" else []
        base = ["project", "subject", "description", "status"] + extra
        ficha = ["id", "ref", *base, "version"]
        refs = [f"{clave}-D", "P-D"]
        src = clave + "M " + clave + "V"
        yield clave+"-A", modulo, "Alta de "+nombre, "EE", base, refs, src+" "+clave+"T ALT CFG"
        yield clave+"-Q", modulo, "Consulta de "+nombre, "CE", ficha+["status_extra_info.name"], refs, clave+"S "+clave+"V EST CON"
        yield clave+"-C", modulo, "Cambio de estado de "+nombre, "EE", ["id", "status", "version"], refs, src+" VER CAM"
        yield clave+"-D", modulo, "Ficha de "+nombre, "FI", ficha, [nombre], clave+"M "+clave+"S VER"
    campos = ["project.id", "default_task_status", "default_issue_status", "default_us_status",
              "default_issue_type", "default_priority", "default_severity"]
    campos += [tipo+"."+campo for tipo in ("TaskStatus", "IssueStatus", "UserStoryStatus")
               for campo in ("id", "name")]
    campos += ["IssueType.id", "Priority.id", "Severity.id"]
    grupos = ["Project", "TaskStatus", "IssueStatus", "UserStoryStatus", "IssueType", "Priority", "Severity"]
    yield "P-D", "compartido", "Configuración del flujo por proyecto", "FI", campos, grupos, "CFG CAT CFG1 CFG2 CFG3"


def clasificar(tipo, n_datos, n_grupos):
    # Matriz operativa local publicada en el anexo. La clase no fija estos umbrales.
    cortes = {"EE": ((4, 15), (1, 2)), "CE": ((5, 19), (1, 3)), "FI": ((19, 50), (1, 5))}
    datos, grupos = cortes[tipo]
    columna = sum(n_datos > c for c in datos)
    fila = sum(n_grupos > c for c in grupos)
    return ((0, 0, 1), (0, 1, 2), (1, 2, 2))[fila][columna]


def comprobar_fuentes(raiz):
    entradas = []
    firmas = {}
    for clave, (ruta, lo, hi, ancla) in REFERENCIAS.items():
        datos = (raiz / ruta).read_bytes().replace(b"\r\n", b"\n")
        lineas = datos.decode("utf-8-sig").splitlines()
        if hi > len(lineas) or not any(ancla in s for s in lineas[lo-1:hi]):
            raise ValueError(f"Revisar {clave}, {ruta}, líneas {lo}-{hi}")
        firmas[ruta] = hashlib.sha256(datos).hexdigest()
        entradas.append([clave, ruta, lo, hi, ancla, firmas[ruta]])
    inventario_archivos = "".join(f"{ruta}\t{firmas[ruta]}\n" for ruta in sorted(firmas))
    if hashlib.sha256(inventario_archivos.encode()).hexdigest() != HUELLA:
        raise ValueError("Las fuentes difieren de la versión auditada. Revisar el conteo manual antes de continuar.")
    return entradas


def guardar(destino, archivo, cabecera, filas):
    with (destino / archivo).open("w", newline="", encoding="utf-8-sig") as salida:
        escritor = csv.writer(salida)
        escritor.writerow(cabecera.split())
        escritor.writerows(filas)


def calcular(raiz, destino):
    fuentes = comprobar_fuentes(raiz)
    items = list(inventario())
    datos_ids = {i[0] for i in items if i[3] in ("FI", "FE")}
    conteo, por_modulo, filas = Counter(), Counter(), []
    for codigo, modulo, nombre, tipo, campos, grupos, fuentes_item in items:
        if len(set(campos)) != len(campos) or len(grupos) != len(set(grupos)):
            raise ValueError(f"Dato o grupo duplicado en {codigo}")
        if tipo in ("EE", "CE", "SE") and set(grupos) - datos_ids:
            raise ValueError(f"Fichero ausente en {codigo}")
        if set(fuentes_item.split()) - REFERENCIAS.keys():
            raise ValueError(f"Fuente desconocida en {codigo}")
        clase = clasificar(tipo, len(campos), len(grupos))
        peso = PESOS[tipo][clase]
        conteo[tipo, clase] += 1
        por_modulo[modulo] += peso
        filas.append([codigo, modulo, nombre, tipo, len(campos), " | ".join(campos),
                      "RET" if tipo == "FI" else "FTR", len(grupos), " | ".join(grupos),
                      CLASES[clase], peso, fuentes_item])
    matriz = [[t, c, conteo[t, k], PESOS[t][k], conteo[t, k]*PESOS[t][k]]
              for t in PESOS for k, c in enumerate(CLASES)]
    ufc = sum(x[-1] for x in matriz)
    if ufc != sum(por_modulo.values()) or len(set(x[0] for x in items)) != len(items):
        raise ValueError("Descuadre entre inventario y matriz")
    if len(FACTORES) != 14 or any(not 0 <= v <= 5 or set(ref.split()) - REFERENCIAS.keys()
                                 for _, v, _, ref in FACTORES):
        raise ValueError("Revisar los 14 factores")
    factores = [[f"F{i}", nombre, valor, motivo, refs]
                for i, (nombre, valor, motivo, refs) in enumerate(FACTORES, 1)]
    suma = sum(f[2] for f in factores)
    def escenario(nombre, puntos, ajuste):
        tcf = Decimal(65 + ajuste) / 100
        return [nombre, puntos, ajuste, tcf, puntos * tcf]
    escenarios = [
        escenario("Base", ufc, suma),
        escenario("Fi menos 1 con piso 0", ufc, sum(max(0, f[2]-1) for f in factores)),
        escenario("Fi más 1 con techo 5", ufc, sum(min(5, f[2]+1) for f in factores)),
        escenario("Agrupar P-D como un único subgrupo", ufc-PESOS["FI"][1]+PESOS["FI"][0], suma),
        escenario("Contar solo las tres fichas propias como datos", ufc-PESOS["FI"][1], suma),
    ]
    resumen = dict(commit=COMMIT, alcance="Alta, detalle y cambio de estado de tareas, incidencias e historias de usuario",
                   naturaleza="Estimación manual de la proyección funcional. No es un conteo integral del producto.",
                   transacciones=sum(conteo[t, k] for t in ("EE", "SE", "CE") for k in range(3)),
                   ficheros=len(datos_ids), ufc=ufc, suma_fi=suma, tcf=float(escenarios[0][3]),
                   pf=float(escenarios[0][4]), ufc_por_modulo=dict(por_modulo),
                   sensibilidad_fi_menos_uno=float(escenarios[1][4]), sensibilidad_fi_mas_uno=float(escenarios[2][4]))
    destino.mkdir(parents=True, exist_ok=True)
    guardar(destino, "inventario.csv", "id modulo funcion tipo det campos unidad cantidad grupos complejidad peso_ufc referencias", filas)
    guardar(destino, "matriz.csv", "tipo complejidad cantidad peso subtotal_ufc", matriz)
    guardar(destino, "factores.csv", "id factor valor justificacion referencias", factores)
    guardar(destino, "fuentes.csv", "id archivo linea_desde linea_hasta ancla sha256", fuentes)
    guardar(destino, "sensibilidad.csv", "escenario ufc suma_fi tcf pf", escenarios)
    (destino / "resumen.json").write_text(json.dumps(resumen, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    return resumen


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fuente", type=Path, nargs="?", default=FUENTE, help="Copia descomprimida del commit indicado")
    parser.add_argument("--destino", type=Path, default=DESTINO, help="Directorio de los cálculos")
    args = parser.parse_args()
    print(json.dumps(calcular(args.fuente, args.destino), ensure_ascii=False, indent=2))
