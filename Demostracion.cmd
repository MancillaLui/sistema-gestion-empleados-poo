@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
    python main.py --demo
) else (
    py -3 main.py --demo
)
if errorlevel 1 (
    echo No se pudo iniciar. Revisa datos\aplicacion.log o comprueba que Python incluya Tkinter.
    pause
)
