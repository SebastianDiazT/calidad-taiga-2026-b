"""Calcula evidencia/resumen.json desde los CSV y XML guardados. Solo usa Python estándar."""
import csv
import json
import xml.etree.ElementTree as et
from pathlib import Path

E = Path(__file__).resolve().parent / "evidencia"


def pruebas(nombre):
    estado = {}
    for t in et.parse(E / nombre).iter("testcase"):
        etiquetas = {h.tag for h in t}
        estado[(t.get("classname"), t.get("name"))] = (
            "fallo" if etiquetas & {"failure", "error"} else "omitida" if "skipped" in etiquetas else "ok")
    return estado


def main():
    ediciones = {}
    for variante in ("original", "corregida"):
        with (E / f"ediciones_{variante}.csv").open(encoding="utf-8", newline="") as fd:
            for f in csv.DictReader(fd):
                for modulo in (f["modulo"], "total"):
                    d = ediciones.setdefault(variante, {}).setdefault(f["modo"], {}).setdefault(
                        f["campos"], {}).setdefault(modulo, dict(repeticiones=0, con_perdida=0, ambas_aceptadas=0))
                    d["repeticiones"] += 1
                    d["con_perdida"] += int(f["cambios_perdidos"]) > 0
                    d["ambas_aceptadas"] += f["http_a"] == f["http_b"] == "200"
    antes, despues = pruebas("pytest_regresion_original.xml"), pruebas("pytest_regresion_corregida.xml")
    if set(antes) != set(despues):
        raise SystemExit("Las dos regresiones no contienen las mismas pruebas")
    resumen = dict(
        ediciones=ediciones,
        regresion=dict(pruebas=len(antes), aprobadas_original=sum(v == "ok" for v in antes.values()),
                       aprobadas_corregida=sum(v == "ok" for v in despues.values()),
                       nuevas_fallas=[" ".join(k) for k in antes if antes[k] == "ok" != despues[k]]),
        mutantes=json.loads((E / "mutantes_resumen.json").read_text(encoding="utf-8")))
    (E / "resumen.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in resumen.items() if k != "mutantes"}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
