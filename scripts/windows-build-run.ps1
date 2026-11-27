# Compila e avvia Ciao-GUI per Windows.
# Eseguire da PowerShell: .\scripts\windows-build-run.ps1

$ErrorActionPreference = "Stop"
if (-not (Get-Command cargo -ErrorAction SilentlyContinue)) {
    throw "Cargo non trovato. Installare Rust per Windows prima di continuare."
}

$RepoDir = Split-Path -Parent $PSScriptRoot
$WorkDir = Join-Path $env:USERPROFILE "source\windows\Ciao-GUI"
if ([string]::IsNullOrWhiteSpace($env:CARGO_TARGET_DIR)) {
    $env:CARGO_TARGET_DIR = $WorkDir
}
New-Item -ItemType Directory -Path $env:CARGO_TARGET_DIR -Force | Out-Null

Write-Host "========== CIAO-GUI WINDOWS DESKTOP =========="
Write-Host "Repository: $RepoDir"
Write-Host "Artefatti:  $env:CARGO_TARGET_DIR"
Push-Location $RepoDir
try {
    cargo run -p ciao-gui-native
    if ($LASTEXITCODE -ne 0) {
        throw "Compilazione o avvio di Ciao-GUI non riusciti (exit code $LASTEXITCODE)."
    }
}
finally {
    Pop-Location
}
