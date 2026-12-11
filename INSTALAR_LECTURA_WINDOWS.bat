@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (python -m pip install -r requirements.txt) else (py -3 -m pip install -r requirements.txt)
echo Instala Tesseract OCR con los idiomas spa y eng, y agrega su carpeta al PATH.
pause
