# Compila el inventario para Windows con PyInstaller.
#
# Uso: powershell -ExecutionPolicy Bypass -File packaging\build.ps1
# Requiere el .venv del proyecto (ver README).

$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Error "No encuentro .venv. Creálo con: py -m venv .venv"
    exit 1
}

& ".venv\Scripts\Activate.ps1"
pip install -r requirements-dev.txt

if (Test-Path build) { Remove-Item build -Recurse -Force }
if (Test-Path dist) { Remove-Item dist -Recurse -Force }

pyinstaller --noconfirm --clean packaging\inventario.spec

Write-Host ""
Write-Host "Listo. El ejecutable quedó en: dist\Stock86\Stock86.exe"
