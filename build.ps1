# Empaqueta DeskBuddy en un .exe con PyInstaller.
# Uso:  powershell -ExecutionPolicy Bypass -File build.ps1
# Firmar con un certificado real:
#   powershell -ExecutionPolicy Bypass -File build.ps1 -Sign -PfxPath C:\ruta\cert.pfx
# Firmar con certificado autofirmado (solo pruebas):
#   powershell -ExecutionPolicy Bypass -File build.ps1 -Sign -SelfSigned
param(
    [switch]$Sign,
    [string]$PfxPath = "",
    [switch]$SelfSigned
)
$ErrorActionPreference = "Stop"

Write-Host "Instalando dependencias de build..."
py -m pip install -r requirements-dev.txt

Write-Host "Construyendo DeskBuddy.exe..."
py -m PyInstaller --noconfirm --clean deskbuddy.spec

$exe = Join-Path $PSScriptRoot "dist\DeskBuddy.exe"
if ($Sign) {
    Write-Host "Firmando el ejecutable..."
    & (Join-Path $PSScriptRoot "sign.ps1") -ExePath $exe -PfxPath $PfxPath -SelfSigned:$SelfSigned
}

Write-Host ""
Write-Host "Listo. El ejecutable queda en: dist\DeskBuddy.exe"
