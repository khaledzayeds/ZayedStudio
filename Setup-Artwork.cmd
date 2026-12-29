@echo off
setlocal
cd /d "%~dp0"
set "TEMP=%CD%\P1\profile\temp"
if not exist "%TEMP%" mkdir "%TEMP%"
set "TMP=%TEMP%"
set "TMPDIR=%TEMP%"
set "PYTHONHOME="
set "PYTHONPATH="
"P1\cad\FreeCAD_26.3-Windows-x86_64\bin\python.exe" -B -m pip install --disable-pip-version-check --no-cache-dir --only-binary=:all: --no-deps --target P1\vector_deps ezdxf==1.4.3 svgelements==1.9.6
exit /b %errorlevel%
