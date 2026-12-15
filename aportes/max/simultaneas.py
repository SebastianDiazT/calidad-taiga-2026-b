"""Ejecuta las ediciones simultáneas sobre PostgreSQL temporal.

Uso: python simultaneas.py RUTA_RAIZ_TAIGA --variante original|corregida [--regresion | --rapido]

Sin más opciones reescribe evidencia/. Para una ejecución propia, usar --salida CARPETA.
"""
import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
SCRIPTS = AQUI.parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from integracion import cluster  # noqa: E402

CABECERA = ("variante,modo,campos,modulo,repeticion,http_a,http_b,asunto_final,descripcion_final,"
            "version_inicial,version_final,cambios_perdidos\n")
REGRESION = ["test_tasks.py", "test_issues.py", "test_userstories.py", "test_occ.py", "test_history.py",
             "resources_permissions/test_tasks_resources.py",
             "resources_permissions/test_issues_resources.py",
             "resources_permissions/test_userstories_resources.py"]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("repo", type=Path)
    cli.add_argument("--variante", choices=["original", "corregida"], required=True)
    cli.add_argument("--regresion", action="store_true", help="Solo pruebas originales de Taiga")
    cli.add_argument("--rapido", action="store_true", help="Demostración con 5 repeticiones en tareas")
    cli.add_argument("--salida", type=Path)
    cli.add_argument("--repeticiones", type=int)
    args = cli.parse_args()
    args.salida = args.salida or AQUI / ("demostracion" if args.rapido else "evidencia")
    args.repeticiones = args.repeticiones or (5 if args.rapido else 30)
    repo, salida = args.repo.resolve(), args.salida.resolve()
    corregida = "@model_pk_lock\n    @tx.atomic" in (repo / "taiga/base/api/mixins.py").read_text(encoding="utf-8")
    if corregida != (args.variante == "corregida"):
        cli.error("La carpeta de Taiga no corresponde a la variante indicada")
    salida.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="cas_", dir=repo.parent.parent) as tmp, cluster(Path(tmp)) as pg:
        env = dict(os.environ, **pg, DJANGO_SETTINGS_MODULE="cas_config", PYTHONUTF8="1",
                   PYTHONPATH=os.pathsep.join(map(str, [repo, SCRIPTS, AQUI])),
                   PYTHONDONTWRITEBYTECODE="1", PYTHONHASHSEED="0", CAS_OUT=str(salida),
                   CAS_VARIANTE=args.variante, CAS_REPETICIONES=str(args.repeticiones))
        if args.regresion:
            pruebas, nombre = ["tests/integration/" + r for r in REGRESION], "regresion"
        else:
            pruebas, nombre = [str(AQUI / "test_simultaneas.py")], "simultaneas"
            if args.rapido:
                pruebas += ["-k", "simultaneo-distintos-tasks", "--show-capture=no"]
            (salida / f"ediciones_{args.variante}.csv").write_text(CABECERA, encoding="utf-8")
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=short",
                            "--disable-warnings", "-c", "pytest.ini", *pruebas,
                            f"--junitxml={salida / f'pytest_{nombre}_{args.variante}.xml'}"], cwd=repo, env=env)
    if not args.regresion:
        print("Detalle:", salida / f"ediciones_{args.variante}.csv")
    raise SystemExit(r.returncode)


if __name__ == "__main__":
    main()
