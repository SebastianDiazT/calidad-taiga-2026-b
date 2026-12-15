"""Inicia la demostración con una copia verificada y una base local temporal."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

from integracion import cluster

HERE = Path(__file__).resolve().parent
BASE = HERE.parent


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    modo = cli.add_mutually_exclusive_group()
    modo.add_argument("--autoensayo", action="store_true", help="Recorre la demostración automáticamente y cierra el servidor")
    modo.add_argument("--sin-navegador", action="store_true", help="Muestra la URL en la terminal sin abrirla")
    cli.add_argument("--salida", type=Path, help="Guarda el resultado del autoensayo en un JSON nuevo")
    args = cli.parse_args()
    if args.salida and (not args.autoensayo or args.salida.exists()):
        cli.error("La salida requiere --autoensayo y un archivo que todavía no exista.")
    meta = json.loads((BASE / "evidencias/repositorio.json").read_text(encoding="utf-8-sig"))
    zip_path = BASE / "taiga-base.zip"
    if hashlib.sha256(zip_path.read_bytes()).hexdigest() != meta["sha256_zip"]:
        cli.error("La huella del ZIP de Taiga difiere de la registrada.")
    print("Preparando una copia de Taiga y aplicando migraciones en PostgreSQL local…", flush=True)
    with tempfile.TemporaryDirectory(prefix="dt_", dir=BASE.parent) as name:
        work = Path(name)
        with zipfile.ZipFile(zip_path) as z:
            z.extractall(work)
        repo = work / ("taiga-back-" + meta["corte_elegido"])
        with cluster(work) as pg:
            env = dict(os.environ, **pg, DJANGO_SETTINGS_MODULE="cas_config",
                       PYTHONPATH=os.pathsep.join(map(str, [repo, HERE])), PYTHONUTF8="1",
                       PYTHONDONTWRITEBYTECODE="1", PYTHONHASHSEED="0", CAS_OUT=name,
                       DEMO_VERSION=meta["corte_elegido"],
                       DEMO_MODO="auto" if args.autoensayo else ("manual" if args.sin_navegador else "abrir"))
            result = subprocess.run([sys.executable, "-m", "pytest", "-sq", "-p", "no:cacheprovider",
                                     "--tb=short", "--disable-warnings", "-c", "pytest.ini",
                                     str(HERE / "demo_api.py") + "::test_demostracion"], cwd=repo, env=env)
            if result.returncode:
                raise SystemExit(result.returncode)
        if args.salida:
            args.salida.parent.mkdir(exist_ok=True, parents=True)
            with args.salida.open("x", encoding="utf-8", newline="\n") as dest:
                dest.write((work / "ensayo.json").read_text(encoding="utf-8"))
    print("Sesión cerrada. Se descartaron la base y la copia de Taiga.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Demostración interrumpida.")
        raise SystemExit(130)
