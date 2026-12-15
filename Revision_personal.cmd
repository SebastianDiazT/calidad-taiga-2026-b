@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONPATH="
set "API=..\._taiga\Scripts\python.exe"
if not exist "%API%" set "API=..\venv_taiga\Scripts\python.exe"
if not exist "%API%" (
  echo Prepara el entorno de Taiga siguiendo README.md
  pause
  exit /b 1
)
"%API%" scripts\revision_personal.py
if errorlevel 1 (
  echo No se completo la revision.
  pause
  exit /b 1
)
pause

