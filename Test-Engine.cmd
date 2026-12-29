@echo off
setlocal
cd /d "%~dp0"
set "PYTHONHOME="
set "PYTHONPATH="
set "PYTHONUTF8=1"
"P1\cad\FreeCAD_26.3-Windows-x86_64\bin\python.exe" -B Tests\run_engines.py %*
exit /b %errorlevel%
