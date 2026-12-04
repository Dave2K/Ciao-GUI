# Avvia l'app nativa Windows con il profilo Cargo scelto dall'utente.
# Lo script esegue il programma senza collegare un debugger.
$ErrorActionPreference = 'Stop'

if ($env:OS -ne 'Windows_NT') {
    throw 'Questo script va eseguito su Windows.'
}

$RepoDir = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$ProjectName = Split-Path -Leaf $RepoDir
$BuildRoot = Join-Path (Split-Path -Parent $RepoDir) "$ProjectName-build"
# Usa una destinazione condivisa per gli artefatti, salvo override dell'ambiente.
if ([string]::IsNullOrWhiteSpace($env:CARGO_TARGET_DIR)) {
    $env:CARGO_TARGET_DIR = Join-Path (Join-Path $BuildRoot 'windows') 'desktop'
}

# Un Invio senza valore seleziona Release.
Write-Host 'Profilo di esecuzione:'
Write-Host '  1) Release'
Write-Host '  2) Debug'
$ProfileChoice = Read-Host 'Seleziona [1/2] (default 1)'
if ([string]::IsNullOrWhiteSpace($ProfileChoice)) {
    $ProfileChoice = '1'
}

switch ($ProfileChoice) {
    '1' { $ProfileArgs = @('--release'); $ProfileName = 'Release' }
    '2' { $ProfileArgs = @(); $ProfileName = 'Debug' }
    default { throw 'Scelta non valida.' }
}

Write-Host "Avvio Ciao-GUI Windows ($ProfileName)"
cargo run @ProfileArgs --package ciao-gui-native --bin ciao-gui-native
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}
$# commento-placeholder
