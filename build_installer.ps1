# Genera el instalador de DeskBuddy con Inno Setup.
# Requisitos: haber ejecutado antes build.ps1 y tener Inno Setup 6 instalado.
# Incluye Tesseract automáticamente si lo encuentra. Ruta explícita:
#   powershell -ExecutionPolicy Bypass -File build_installer.ps1 -TesseractPath "C:\ruta\Tesseract-OCR"
# Para generar un instalador sin OCR:
#   powershell -ExecutionPolicy Bypass -File build_installer.ps1 -SkipTesseract
param(
    [string]$TesseractPath = "",
    [switch]$SkipTesseract
)
$ErrorActionPreference = "Stop"

$exe = Join-Path $PSScriptRoot "dist\DeskBuddy.exe"
if (-not (Test-Path -LiteralPath $exe)) {
    throw "No existe dist\DeskBuddy.exe. Ejecutá primero build.ps1."
}

$tessSource = ""
if (-not $SkipTesseract) {
    if ($TesseractPath) {
        if (Test-Path -LiteralPath (Join-Path $TesseractPath "tesseract.exe")) {
            $tessSource = (Resolve-Path -LiteralPath $TesseractPath).Path
        } else {
            throw "No encontré tesseract.exe en '$TesseractPath'."
        }
    } else {
        $cmd = Get-Command "tesseract.exe" -ErrorAction SilentlyContinue
        if ($cmd) {
            $tessSource = Split-Path -Parent $cmd.Source
        }
        if (-not $tessSource) {
            $candidates = @(
                "${env:ProgramFiles}\Tesseract-OCR",
                "${env:ProgramFiles(x86)}\Tesseract-OCR",
                "${env:LOCALAPPDATA}\Programs\Tesseract-OCR",
                "${env:LOCALAPPDATA}\Tesseract-OCR"
            )
            foreach ($candidate in $candidates) {
                if (Test-Path -LiteralPath (Join-Path $candidate "tesseract.exe")) {
                    $tessSource = $candidate
                    break
                }
            }
        }
    }
}

$tessDest = Join-Path $PSScriptRoot "dist\Tesseract-OCR"
if (Test-Path -LiteralPath $tessDest) {
    Remove-Item -LiteralPath $tessDest -Recurse -Force
}

$bundleTesseract = 0
if ($tessSource) {
    Write-Host "Incluyendo Tesseract desde: $tessSource"
    New-Item -ItemType Directory -Path $tessDest | Out-Null
    Copy-Item -LiteralPath (Join-Path $tessSource "tesseract.exe") -Destination $tessDest
    Copy-Item -Path (Join-Path $tessSource "*.dll") -Destination $tessDest

    $tessdataSource = Join-Path $tessSource "tessdata"
    $tessdataDest = Join-Path $tessDest "tessdata"
    New-Item -ItemType Directory -Path $tessdataDest | Out-Null
    if (Test-Path -LiteralPath $tessdataSource) {
        Copy-Item -Path (Join-Path $tessdataSource "*.traineddata") -Destination $tessdataDest
    }

    $spa = Join-Path $tessdataDest "spa.traineddata"
    if (-not (Test-Path -LiteralPath $spa)) {
        try {
            Write-Host "Descargando spa.traineddata..."
            Invoke-WebRequest `
                -Uri "https://github.com/tesseract-ocr/tessdata_fast/raw/main/spa.traineddata" `
                -OutFile $spa `
                -UseBasicParsing
        } catch {
            Write-Warning "No se pudo descargar spa.traineddata; el OCR usará inglés."
        }
    }
    $bundleTesseract = 1
} else {
    Write-Warning "No se encontró Tesseract; el instalador se generará sin OCR."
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

& $iscc "/DBundleTesseract=$bundleTesseract" (Join-Path $PSScriptRoot "installer.iss")
if ($LASTEXITCODE -ne 0) {
    throw "Inno Setup falló con código $LASTEXITCODE."
}

Write-Host ""
Write-Host "Listo. El instalador queda en: dist\DeskBuddy-Setup.exe"
if ($bundleTesseract -eq 1) {
    Write-Host "Tesseract quedó incluido en {app}\Tesseract-OCR."
}
