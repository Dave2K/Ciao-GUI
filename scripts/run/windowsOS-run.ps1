#requires -Version 5.1
# Compila e avvia l'app nativa desktop su Windows.
$ErrorActionPreference = 'Stop'

if ($env:OS -ne 'Windows_NT') { throw 'Questo script va eseguito su Windows.' }

$RepoDir = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
if ((Split-Path -Leaf $RepoDir) -ne 'Ciao-GUI') { throw "Root repository inattesa: $RepoDir" }
$BuildRoot = Join-Path $RepoDir 'build'
$CargoTargetDir = Join-Path $BuildRoot 'windows/native/cargo'
if (-not (Test-Path -LiteralPath $CargoTargetDir -PathType Container)) {
    throw 'Directory build assente. Esegui prima: powershell.exe -NoProfile -File scripts/setup/setup-build.ps1'
}
if (-not (Test-Path -LiteralPath (Join-Path $RepoDir 'Cargo.lock') -PathType Leaf)) { throw 'Cargo.lock non trovato.' }

$env:CARGO_TARGET_DIR = $CargoTargetDir
$env:CIAO_GUI_LOG_DIR = $null
Write-Host 'Profilo di esecuzione:'
Write-Host '  1) Release'
Write-Host '  2) Debug'
$ProfileChoice = Read-Host 'Seleziona [1/2] (default 1)'
if ([string]::IsNullOrWhiteSpace($ProfileChoice)) { $ProfileChoice = '1' }

switch ($ProfileChoice) {
    '1' { $ProfileArgs = @('--release'); $ProfileName = 'Release' }
    '2' { $ProfileArgs = @(); $ProfileName = 'Debug' }
    default { throw 'Scelta non valida.' }
}
$LogProfile = if ($ProfileName -eq 'Release') { 'release' } else { 'debug' }
$env:CIAO_GUI_LOG_DIR = Join-Path $BuildRoot "windows/native/logs/$LogProfile"
New-Item -ItemType Directory -Force -Path $env:CIAO_GUI_LOG_DIR | Out-Null

Set-Location $RepoDir
Write-Host "Avvio Ciao-GUI Windows ($ProfileName)"
& cargo run --locked @ProfileArgs --package ciao-gui-native --bin ciao-gui
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
