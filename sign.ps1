# Firma digital del ejecutable o del instalador de DeskBuddy.
# Uso con un certificado real (.pfx):
#   powershell -ExecutionPolicy Bypass -File sign.ps1 -ExePath dist\DeskBuddy.exe -PfxPath C:\ruta\cert.pfx
# Prueba local con certificado autofirmado:
#   powershell -ExecutionPolicy Bypass -File sign.ps1 -ExePath dist\DeskBuddy.exe -SelfSigned -NoTimestamp
param(
    [string]$ExePath = (Join-Path $PSScriptRoot "dist\DeskBuddy.exe"),
    [string]$PfxPath = "",
    [System.Security.SecureString]$PfxPassword,
    [switch]$SelfSigned,
    [switch]$NoTimestamp,
    [string]$TimestampUrl = "http://timestamp.digicert.com"
)
$ErrorActionPreference = "Stop"

if (-not (Test-Path -LiteralPath $ExePath)) {
    throw "No existe el archivo a firmar: $ExePath"
}

$cert = $null
if ($PfxPath) {
    if (-not (Test-Path -LiteralPath $PfxPath)) {
        throw "No existe el certificado: $PfxPath"
    }
    if ($PfxPassword) {
        $cert = Get-PfxCertificate -FilePath $PfxPath -Password $PfxPassword
    } else {
        $cert = Get-PfxCertificate -FilePath $PfxPath
    }
} elseif ($SelfSigned) {
    $cert = Get-ChildItem Cert:\CurrentUser\My |
        Where-Object { $_.Subject -eq "CN=DeskBuddy Dev" -and $_.HasPrivateKey } |
        Select-Object -First 1
    if (-not $cert) {
        $cert = New-SelfSignedCertificate `
            -Type CodeSigningCert `
            -Subject "CN=DeskBuddy Dev" `
            -CertStoreLocation "Cert:\CurrentUser\My" `
            -KeyExportPolicy Exportable `
            -NotAfter (Get-Date).AddYears(1)
        Write-Host "Certificado autofirmado creado: $($cert.Thumbprint)"
    }
} else {
    throw "Indicá -PfxPath (certificado real) o -SelfSigned (solo pruebas locales)."
}

$signArgs = @{ FilePath = $ExePath; Certificate = $cert }
if (-not $NoTimestamp -and $TimestampUrl) {
    $signArgs.TimestampServer = $TimestampUrl
}

try {
    $result = Set-AuthenticodeSignature @signArgs
} catch {
    Write-Warning "Falló el timestamp; se firma sin timestamp. Detalle: $_"
    $result = Set-AuthenticodeSignature -FilePath $ExePath -Certificate $cert
}

$allowed = @("Valid")
if ($SelfSigned) {
    # Un certificado autofirmado queda "UnknownError" porque la raíz no es de confianza.
    $allowed += "UnknownError"
}
if ($result.Status -notin $allowed) {
    throw "La firma no quedó válida: $($result.Status) - $($result.StatusMessage)"
}

$check = Get-AuthenticodeSignature -FilePath $ExePath
Write-Host "Firma: $($check.Status)"
Write-Host "Firmante: $($check.SignerCertificate.Subject)"
Write-Host "Archivo: $ExePath"
if ($SelfSigned -and $check.Status -ne "Valid") {
    Write-Host "Aviso: el certificado es autofirmado, sirve para probar el flujo pero SmartScreen seguirá advirtiendo."
}
