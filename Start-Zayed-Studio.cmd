@echo off
setlocal
set "PROJECT=%~f1"
cd /d "%~dp0"
for /d %%D in ("P1\cad\*") do if exist "%%~fD\bin\pythonw.exe" if exist "%%~fD\bin\FreeCAD.pyd" set "CAD=%%~fD"
if not defined CAD for /d %%D in ("P1\cad\*") do if exist "%%~fD\bin\pythonw.exe" set "CAD=%%~fD"
if not defined CAD (
 echo Missing CAD runtime in P1\cad
 pause
 exit /b 1
)
set "PATH=%CAD%\bin;%PATH%"
set "PYTHONPATH=%CAD%\bin;%CAD%\lib;%CD%;%CD%\Engine;%CD%\P2;%CAD%\Mod\Draft;%CAD%\Mod\PartDesign;%CAD%\Mod\Sketcher"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONUTF8=1"
set "PYTHONHOME="
set "QT_PLUGIN_PATH=%CAD%\lib\qt6\plugins"
set "QT_QPA_PLATFORM_PLUGIN_PATH=%QT_PLUGIN_PATH%\platforms"
set "FREECAD_USER_HOME=%CD%\P1\profile"
set "TEMP=%FREECAD_USER_HOME%\temp"
if not exist "%TEMP%\" mkdir "%TEMP%" || exit /b 1
set "TMP=%TEMP%"
set "TMPDIR=%TEMP%"
start "Zayed Studio" "%CAD%\bin\pythonw.exe" "%CD%\Studio.pyw" "%PROJECT%"
endlocal
