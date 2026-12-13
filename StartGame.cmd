@echo off
setlocal
cd /d "%~dp0"
if exist "dist\LastChamber3D\LastChamber3D.exe" (
    start "" "dist\LastChamber3D\LastChamber3D.exe"
    exit /b
)
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" main.py
) else if exist "D:\python\python.exe" (
    "D:\python\python.exe" main.py
) else (
    python main.py
)
if errorlevel 1 pause
