"""Ejecuciones separadas sobre el paquete oficial y su variante temporal."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

from integracion import cluster
from refactor_issues import aplicar, RUTA

S = Path(__file__).resolve().parent
B = S.parent


def ejecutar(destino, rapido=False):
    destino = Path(destino).resolve()
    destino.mkdir(exist_ok=False, parents=True)
    original = B/"taiga-base.zip"
    meta = json.loads((B/"evidencias/repositorio.json").read_text(encoding="utf8"))
    if hashlib.sha256(original.read_bytes()).hexdigest() != meta["sha256_zip"]:
        raise ValueError("No coincide el ZIP de referencia")
    with tempfile.TemporaryDirectory(dir=B.parent, prefix="is_") as td:
        work = Path(td)
        with zipfile.ZipFile(original) as z:
            z.extractall(work)
        repo = work/("taiga-back-"+meta["corte_elegido"])
        repo = repo.rename(work/"variante")
        with cluster(work) as pg:
            env = dict(os.environ, **pg, PYTHONPATH=os.pathsep.join(map(str, [repo, S])),
                       DJANGO_SETTINGS_MODULE="cas_config", PYTHONDONTWRITEBYTECODE="1",
                       CAS_OUT=str(destino), PYTHONHASHSEED="0", PYTHONUTF8="1")
            cov = [sys.executable, "-m", "coverage"]
            base = ["tests/integration/test_issues.py"]
            base += [str(S/"test_flujos.py")+"::test_contrato["+a+"-issues]" for a in
                     ("alta", "lectura", "cambio", "csv", "filtros", "version")]
            control = [str(S/"test_propietarios.py")+"::test_propietario_sin_elementos[issues]",
                       str(S/"test_coherencia.py")+"::test_estado_en_tres_vistas[issues]"]
            extension = [str(S/"test_incidencias.py")]
            fases = [("base", base), ("ampliada",base+control+extension),
                     ("variante",base+control+extension)]
            if rapido:
                fases = [("ensayo", extension)]
            for fase, archivos in fases:
                if fase == "variante":
                    aplicar(repo)
                print("Fase", fase, "·", hashlib.sha256((repo/RUTA).read_bytes()).hexdigest(),flush=True)
                xml = destino/(fase+".xml")
                env["COVERAGE_FILE"] = str(work/("cov_"+fase))
                args = [*cov, "run", "--branch", "--source=taiga/projects/issues",
                        "--omit=*/migrations/*", "-m", "pytest", "-c", "pytest.ini", "-q",
                        "-p", "no:cacheprovider", "--reuse-db", "--tb=short", "--disable-warnings",
                        "-o", "junit_family=legacy", *archivos, "--junitxml="+str(xml)]
                estado = subprocess.run(args, cwd=repo, env=env).returncode
                if xml.is_file():
                    data = re.sub(r'hostname="[^"]*"', 'hostname="laboratorio"', xml.read_text(encoding="utf8"))
                    data = data.replace(str(S), "scripts").replace(str(repo), "taiga-back")
                    xml.write_text(data, encoding="utf8",newline="\n")
                if estado not in (0, 1):
                    raise SystemExit(estado)
                j = destino/(fase+".json")
                subprocess.run([*cov,"json","-o",str(j)], cwd=repo, env=env, check=True)
                datos = json.loads(j.read_text(encoding="utf8"))
                datos["estudio"] = {"commit":meta["corte_elegido"], "fase":fase,
                                    "sha256_api":hashlib.sha256((repo/RUTA).read_bytes()).hexdigest()}
                j.write_text(json.dumps(datos,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
                if estado:
                    raise SystemExit(estado)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--salida", type=Path,required=True, help="Carpeta nueva para evitar perder mediciones")
    p.add_argument("--rapido", action="store_true", help="Solo los 20 casos de aceptación en el original")
    opt = p.parse_args()
    ejecutar(opt.salida, opt.rapido)
    if not opt.rapido:
        subprocess.run([sys.executable, S/"verificar_incidencias.py", "--datos", opt.salida, "--generar"],check=True)

