@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
    py -m venv .venv
    if errorlevel 1 goto error
)
.venv\Scripts\python.exe -m pip install -r requirements_dashboard.txt
if errorlevel 1 goto error
.venv\Scripts\python.exe -m streamlit run app.py
pause
exit /b
:error
echo No se pudo preparar el entorno. Revisa que Python este instalado.
pause
exit /b 1
