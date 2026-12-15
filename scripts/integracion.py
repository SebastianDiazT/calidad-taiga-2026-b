"""Ejecuta una instancia privada y descartable de PostgreSQL para probar Taiga."""
import argparse, contextlib, csv, json, os, secrets, socket, subprocess, sys, tempfile
from pathlib import Path
import importlib.util

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "evidencias" / "integracion"
MODULES = ("tasks", "issues", "userstories")
def run(args, **kwargs):
    return subprocess.run(list(map(str, args)), check=True, **kwargs)

@contextlib.contextmanager
def cluster(work):
    pg = Path(importlib.util.find_spec("pgserver").origin).parent / "pginstall" / "bin"
    # La distribución portátil para Windows omite el directorio de zonas horarias.
    if os.name == "nt":
        zona = pg.parent / "share" / "postgresql" / "timezone" / "UTC"
        if not zona.exists():
            import tzdata, shutil
            shutil.copytree(Path(tzdata.__file__).parent/"zoneinfo", zona.parent, dirs_exist_ok=True,
                            ignore=shutil.ignore_patterns("*.py", "__pycache__"))
    exe = lambda name: pg / (name + (".exe" if os.name == "nt" else ""))
    data = work / "pgdata"
    key = secrets.token_hex(20)
    pwfile = work / "pw"
    pwfile.write_text(key + "\n", encoding="ascii")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    run([exe("initdb"), "-D", data, "--encoding=UTF8", "--locale=C", "--no-sync",
         "-U","caslab", "-A","scram-sha-256", "--pwfile", pwfile], stdout=subprocess.DEVNULL)
    pwfile.unlink()
    ctl = [exe("pg_ctl"),"-D",data,"-w"]
    run(ctl + ["-l", work/"pg.log", "-o", f"-h 127.0.0.1 -p {port}", "start"])
    try:
        yield {"CAS_PORT":str(port), "CAS_DB_KEY":key, "CAS_MEDIA":str(work)}
    finally:
        run(ctl+["stop","-m","fast"])

def ejecutar(repo,work,env,original,base):
    comun = ["-c","pytest.ini", *base[2:]]
    cov = [sys.executable,"-m","coverage"]
    origen = ",".join("taiga/projects/"+m for m in MODULES)
    for etapa,extra in [("antes",[]),("despues",[str(HERE/"test_flujos.py")+"::test_contrato"])]:
        env["COVERAGE_FILE"] = str(work/("cov_"+etapa))
        xml = OUT / f"pytest_{etapa}.xml"
        proc = subprocess.run([*cov,"run","--branch","--source="+origen,"--omit=*/migrations/*",
                               "-m","pytest",*comun,*original,*extra,"--junitxml="+str(xml)],
                              cwd=repo,env=env)
        if proc.returncode not in (0,1):
            raise SystemExit(proc.returncode)
        run([*cov,"json","-o",OUT/f"cobertura_{etapa}.json"],cwd=repo,env=env)
    run([sys.executable,"-m","pytest",*comun,str(HERE/"test_flujos.py")+"::test_tiempo",
         "--junitxml="+str(OUT/"pytest_rendimiento.xml")],cwd=repo,env=env)
    run([sys.executable,HERE/"resumir_api.py"],cwd=repo,env=env)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("--comprobar", action="store_true")
    parser.add_argument("--coherencia",action="store_true",help="Contrastar ficha, filtro y exportación después del cambio")
    parser.add_argument("--control", action="store_true",help="Revisar las ramas de propietarios en una ejecución independiente")
    args = parser.parse_args()
    repo = args.repo.resolve()
    original = [f"tests/integration/test_{m}.py" for m in MODULES]
    for name in original:
        if not (repo/name).is_file():
            parser.error(f"No se encontró {name}")
    OUT.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="cas_",dir=HERE.parent.parent) as tmp:
        work=Path(tmp)
        with cluster(work) as pg:
            env = dict(os.environ, **pg, DJANGO_SETTINGS_MODULE="cas_config",
                       PYTHONPATH=os.pathsep.join(map(str,[repo,HERE])), PYTHONUTF8="1",
                       PYTHONDONTWRITEBYTECODE="1", CAS_OUT=str(OUT), PYTHONHASHSEED="0")
            base=["-m","pytest","-q","-p","no:cacheprovider","--reuse-db","--tb=short","--disable-warnings"]
            if args.coherencia:
                run([sys.executable,*base,"-c","pytest.ini",HERE/"test_coherencia.py",
                     "--junitxml="+str(OUT/"pytest_coherencia.xml")],cwd=repo,env=env)
                return
            if args.comprobar or args.control:
                run([sys.executable,*base,original[0]+"::test_create_task_without_status"],cwd=repo,env=env)
                if args.control:
                    env["COVERAGE_FILE"] = str(work/"cov_control")
                    cov = [sys.executable,"-m","coverage"]
                    run([*cov,"run","--branch","--source=taiga/projects/issues,taiga/projects/tasks",
                         "--omit=*/migrations/*",*base,"-c","pytest.ini",HERE/"test_propietarios.py",
                         "--junitxml="+str(OUT/"pytest_control.xml")],cwd=repo,env=env)
                    run([*cov,"json","-o",OUT/"cobertura_control.json"],cwd=repo,env=env)
                return
            ejecutar(repo, work, env, original, base)
if __name__ == "__main__":
    main()
