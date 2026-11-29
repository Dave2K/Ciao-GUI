#requires -Version 7.6
# Compila e avvia Ciao-GUI per Windows.
# Eseguire da PowerShell: .\scripts\windows-build-run.ps1

$ErrorActionPreference = "Stop"
if (-not (Get-Command cargo -ErrorAction SilentlyContinue)) {
    throw "Cargo non trovato. Installare Rust per Windows prima di continuare."
}

Write-Host "========== MODALITÀ DI COMPILAZIONE =========="
Write-Host "  1) Debug"
Write-Host "  2) Release"
$BuildChoice = Read-Host "Scelta [1-2]"
switch ($BuildChoice) {
    "1" { $BuildMode = "debug" }
    "2" { $BuildMode = "release" }
    default { throw "Scelta non valida. Selezionare 1 oppure 2." }
}
Write-Host "Modalità selezionata: $BuildMode"
$RepoDir = Split-Path -Parent $PSScriptRoot
$BuildRoot = Join-Path (Split-Path -Parent $RepoDir) ((Split-Path -Leaf $RepoDir) + "-build")
$WorkDir = Join-Path $BuildRoot "windows"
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
