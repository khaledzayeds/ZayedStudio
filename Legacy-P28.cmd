@echo off
setlocal
cd /d "%~dp0P2"
set "FREECAD_USER_HOME=%CD%\studio-profile"
set "ZAYED_P2=%CD%"
set "ZAYED_TEST=no"
if not exist "studio-profile" mkdir "studio-profile"
for /d %%D in (..\P1\cad\*) do if exist "%%D\bin\FreeCAD.exe" (
 start "" "%%D\bin\FreeCAD.exe" -u "%CD%\studio-profile\user.cfg" -s "%CD%\studio-profile\system.cfg" "%CD%\Studio.FCMacro"
 exit /b
)
echo Missing FreeCAD in P1\cad
pause
