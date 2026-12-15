"""Guarda una ejecución individual y solicita al estudiante su propio análisis."""
from datetime import datetime
from pathlib import Path
import hashlib
import json

from ejecutar_incidencias import ejecutar
from verificar_incidencias import casos_junit
from criterios_incidencias import CASOS

B = Path(__file__).resolve().parents[1]


def pedir(pregunta):
    while True:
        valor = input(pregunta+" ").strip()
        if valor:
            return valor
        print("Escribe una respuesta o pulsa Ctrl+C para cancelar.")


def revisar():
    print("Revisión personal de incidencias · Taiga")
    print("Los resultados se conservarán en ensayos. Ningún archivo se publica automáticamente.")
    persona = pedir("¿Quién realiza esta revisión?")
    for k,(_, escenario,_,_) in CASOS.items():
        print(k, escenario)
    caso = pedir("Elige un caso, por ejemplo IS06.").upper()
    while caso not in CASOS:
        caso = pedir("Selecciona un código de la lista.").upper()
    prediccion = pedir("Antes de ejecutar, ¿qué respuesta y qué dato persistido esperas? ¿Por qué?")
    fecha = datetime.now().astimezone()
    dest = B/"ensayos"/fecha.strftime("revision-%Y%m%d-%H%M%S-%f")
    print("Preparando las 20 comprobaciones en PostgreSQL local…",flush=True)
    ejecutar(dest,rapido=True)
    tests = casos_junit(dest/"ensayo.xml")
    if set(tests) != {f"test_incidencia[{k}]" for k in CASOS}:
        raise ValueError("La batería no está completa")
    t = tests[f"test_incidencia[{caso}]"]
    metodo, escenario, esperado, regla = CASOS[caso]
    if t["observado"]!=str(esperado) or t["comprobacion"]!="ok":
        raise ValueError("Hay una discrepancia. Revisar XML.")
    print(f"20/20 aprobadas · {caso} · HTTP {t['observado']} · {regla}")
    decision = pedir("¿Qué conclusión sacas del resultado y qué evidencia respalda tu decisión?")
    mejora = pedir("¿Qué otro caso propones para cubrir un riesgo pendiente?")
    repo = json.loads((B/"evidencias/repositorio.json").read_text(encoding="utf8"))
    huella = hashlib.sha256((dest/"ensayo.xml").read_bytes()).hexdigest()
    texto = f"""# Revisión individual de incidencias

{persona} · {fecha.isoformat(timespec='seconds')} · Taiga {repo['corte_elegido']}

**{caso} · {metodo}** {escenario}

## Predicción registrada antes de la ejecución

{prediccion}

## Resultado de laboratorio

Pasaron {len(tests)} de {len(CASOS)} pruebas. El caso seleccionado esperaba HTTP {esperado} y obtuvo {t['observado']}. Se verificó la siguiente condición. {regla}.

[JUnit](ensayo.xml) · [Cobertura de esta ejecución](ensayo.json)

SHA-256 del XML `{huella}`

## Interpretación de la persona revisora

{decision}

## Caso nuevo sugerido

{mejora}

La batería se preparó con asistencia de IA. La predicción, la interpretación y la propuesta son las respuestas introducidas durante esta sesión. Este archivo local no certifica la identidad del participante.
"""
    (dest/"Revision.md").write_text(texto,encoding="utf8")
    print("Revisión guardada en",dest/"Revision.md")


if __name__=="__main__":
    try:
        revisar()
    except (EOFError,KeyboardInterrupt):
        print("\nRevisión cancelada.")
        raise SystemExit(130)

