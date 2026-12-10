@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  python -m venv .venv
  if errorlevel 1 goto fallo
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fallo
".venv\Scripts\python.exe" servidor.py
pause
exit /b 0
:fallo
echo No se pudo preparar el entorno. Revisa el mensaje anterior.
pause
exit /b 1
