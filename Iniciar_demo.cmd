@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONPATH="
set "API=..\._taiga\Scripts\python.exe"
if not exist "%API%" set "API=..\venv_taiga\Scripts\python.exe"
if not exist "%API%" (
  echo Falta el entorno Python de Taiga. Abre README.md y sigue la preparacion de la demo.
  pause
  exit /b 1
)
echo Taiga - Laboratorio de incidencias
echo Espera a que se abra el navegador. Usa Cerrar sesion para terminar.
"%API%" scripts\demo.py %*
if errorlevel 1 (
  echo No se pudo completar la sesion. Consulta anexos\Demo.md
  if "%~1"=="" pause
  exit /b 1
)
exit /b 0

