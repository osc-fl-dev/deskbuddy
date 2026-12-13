# Genera el instalador de DeskBuddy con Inno Setup.
# Requisitos: haber ejecutado antes build.ps1 y tener Inno Setup 6 instalado.
# Uso:  powershell -ExecutionPolicy Bypass -File build_installer.ps1
$ErrorActionPreference = "Stop"

$exe = Join-Path $PSScriptRoot "dist\DeskBuddy.exe"
if (-not (Test-Path -LiteralPath $exe)) {
    throw "No existe dist\DeskBuddy.exe. Ejecutá primero build.ps1."
}

$candidates = @(
    "C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
    "C:\Program Files\Inno Setup 6\ISCC.exe",
    (Join-Path $env:LOCALAPPDATA "Programs\Inno Setup 6\ISCC.exe")
)
$iscc = $candidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $iscc) {
    $cmd = Get-Command "ISCC.exe" -ErrorAction SilentlyContinue
    if ($cmd) { $iscc = $cmd.Source }
}
if (-not $iscc) {
    throw "No encontré Inno Setup. Instalalo desde https://jrsoftware.org/isdl.php"
}

& $iscc (Join-Path $PSScriptRoot "installer.iss")
if ($?) {
    Write-Host ""
    Write-Host "Listo. El instalador queda en: dist\DeskBuddy-Setup.exe"
}
