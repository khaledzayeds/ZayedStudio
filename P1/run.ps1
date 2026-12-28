param([ValidateSet('ocp','fc','demo','check')] [string]$Mode='demo')
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$env:ZAYED_TRIAL=$PSScriptRoot
$env:TEMP=$PSScriptRoot
$env:TMP=$PSScriptRoot
if ($Mode -eq 'ocp') {
    & .\env\Scripts\python.exe -u bench.py ocp
    exit $LASTEXITCODE
}
$exe=Get-ChildItem '.\cad\*\bin\FreeCAD.exe','.\cad\bin\FreeCAD.exe' -ErrorAction SilentlyContinue |Select-Object -First 1
if (!$exe){throw 'Portable FreeCAD not found'}
$bin=$exe.DirectoryName
$env:FREECAD_USER_HOME=Join-Path $PSScriptRoot 'profile'
[void][IO.Directory]::CreateDirectory($env:FREECAD_USER_HOME)
$env:PATH="$bin;$env:PATH"
if ($Mode -eq 'fc') {
    $env:PYTHONPATH="$bin;$bin\..\lib;$bin\..\Mod\Part;$bin\..\Mod\Sketcher"
    & "$bin\python.exe" -u bench.py fc
    exit $LASTEXITCODE
}
if (!(Test-Path 'Panel.FCStd')){throw 'Run fc benchmark first'}
$env:ZAYED_CHECK=if($Mode -eq 'check'){'1'}else{'0'}
$root=$PSScriptRoot
$p=Start-Process -FilePath $exe.FullName -ArgumentList "-u `"$root\profile\user.cfg`" -s `"$root\profile\system.cfg`" `"$root\ZayedPanel.FCMacro`"" -PassThru
Write-Output "FreeCAD $($p.Id)"
