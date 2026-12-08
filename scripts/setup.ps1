$ErrorActionPreference = "Stop"
$configPath = Join-Path (Split-Path $PSScriptRoot -Parent) ".env"

if (Test-Path -LiteralPath $configPath) {
    Write-Output "Локальная конфигурация уже существует: $configPath"
    exit 0
}

function New-Secret([int]$byteCount) {
    $bytes = New-Object byte[] $byteCount
    $generator = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $generator.GetBytes($bytes)
    } finally {
        $generator.Dispose()
    }
    return [BitConverter]::ToString($bytes).Replace("-", "").ToLowerInvariant()
}

@(
    "FINFAMILY_DB_PASSWORD=$(New-Secret 24)"
    "FINFAMILY_RABBITMQ_PASSWORD=$(New-Secret 24)"
    "FINFAMILY_DJANGO_SECRET=$(New-Secret 48)"
) | Set-Content -LiteralPath $configPath -Encoding ascii

Write-Output "Локальная конфигурация создана: $configPath"
