# Compila e avvia Ciao-GUI per Windows.
# Eseguire da PowerShell: .\scripts\windows-build-run.ps1

$ErrorActionPreference = "Stop"
if (-not (Get-Command cargo -ErrorAction SilentlyContinue)) {
    throw "Cargo non trovato. Installare Rust per Windows prima di continuare."
}

$BuildMode = if ([string]::IsNullOrWhiteSpace($env:BUILD_MODE)) { "debug" } else { $env:BUILD_MODE.ToLowerInvariant() }
if ($BuildMode -notin @("debug", "release")) { throw "BUILD_MODE deve essere debug oppure release." }
$RepoDir = Split-Path -Parent $PSScriptRoot
$WorkDir = Join-Path $env:USERPROFILE "source\windows\Ciao-GUI"
if ([string]::IsNullOrWhiteSpace($env:CARGO_TARGET_DIR)) {
    $env:CARGO_TARGET_DIR = $WorkDir
}
New-Item -ItemType Directory -Path $env:CARGO_TARGET_DIR -Force | Out-Null

Write-Host "========== CIAO-GUI WINDOWS DESKTOP =========="
Write-Host "Repository: $RepoDir"
Write-Host "Modalità:   $BuildMode"
Write-Host "Artefatti:  $env:CARGO_TARGET_DIR"
Push-Location $RepoDir
try {
    if ($BuildMode -eq "release") {
        cargo run --release -p ciao-gui-native
    } else {
        cargo run -p ciao-gui-native
    }
    if ($LASTEXITCODE -ne 0) {
        throw "Compilazione o avvio di Ciao-GUI non riusciti (exit code $LASTEXITCODE)."
    }
}
finally {
    Pop-Location
}
