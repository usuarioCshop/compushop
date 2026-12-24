# Builds the Windows installer for Compushop Desktop.
# Requirements: Python 3.10+ (Windows), NSIS 3 (makensis.exe).
# Usage (from the repo root on Windows):
#   powershell -ExecutionPolicy Bypass -File desktop\installer\build_windows.ps1 -NsisDir C:\path\to\nsis-3.13
param(
  [string]$Python = 'python',
  [string]$NsisDir = (Join-Path $env:USERPROFILE 'compushop-build\nsis-3.13'),
  [string]$Version = '1.0.0'
)

$ErrorActionPreference = 'Stop'

$desktop = Split-Path -Parent $PSScriptRoot
$repo = Split-Path -Parent $desktop
$buildDir = Join-Path $desktop 'build'
$srcDir = Join-Path $buildDir 'src'
$venvDir = Join-Path $buildDir 'venv'
$distDir = Join-Path $buildDir 'dist'
$icon = Join-Path $repo 'frontend\public\favicon.ico'

if (Test-Path $srcDir) { Remove-Item $srcDir -Recurse -Force }
New-Item -ItemType Directory -Force -Path $srcDir | Out-Null
Copy-Item (Join-Path $desktop 'compushop_desktop') $srcDir -Recurse
Copy-Item (Join-Path $desktop 'main.py') $srcDir
Copy-Item (Join-Path $desktop 'requirements.txt') $srcDir
Get-ChildItem $srcDir -Recurse -Directory -Filter '__pycache__' | Remove-Item -Recurse -Force

if (-not (Test-Path $venvDir)) {
  & $Python -m venv $venvDir
  if ($LASTEXITCODE -ne 0) { throw 'venv creation failed' }
}
$vpy = Join-Path $venvDir 'Scripts\python.exe'
& $vpy -m pip install --upgrade pip --quiet
& $vpy -m pip install -r (Join-Path $srcDir 'requirements.txt') pyinstaller
if ($LASTEXITCODE -ne 0) { throw 'dependency install failed' }

& (Join-Path $venvDir 'Scripts\pyinstaller.exe') --noconfirm --clean --windowed --name CompushopDesktop --onedir --icon $icon --distpath $distDir --workpath (Join-Path $buildDir 'pyinstaller') --specpath (Join-Path $buildDir 'pyinstaller') (Join-Path $srcDir 'main.py')
if ($LASTEXITCODE -ne 0) { throw 'pyinstaller failed' }

$makensis = Join-Path $NsisDir 'makensis.exe'
if (-not (Test-Path $makensis)) { throw "makensis.exe not found at $makensis (use -NsisDir)" }
$outDir = Join-Path $desktop 'dist'
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$out = Join-Path $outDir "CompushopDesktop-Setup-$Version.exe"
& $makensis '/V2' "/DAPP_VERSION=$Version" "/DDIST_DIR=$(Join-Path $distDir 'CompushopDesktop')" "/DOUTFILE=$out" "/DICON_FILE=$icon" (Join-Path $PSScriptRoot 'compushop.nsi')
if ($LASTEXITCODE -ne 0) { throw 'makensis failed' }
Write-Output "Installer created: $out"
