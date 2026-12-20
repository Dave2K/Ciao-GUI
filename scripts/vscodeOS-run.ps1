#requires -Version 5.1
# Avvia VS Code con CARGO_TARGET_DIR corretto per rust-analyzer su Windows.
$ErrorActionPreference = 'Stop'

if (Get-Process -Name Code -ErrorAction SilentlyContinue) {
    throw 'VS Code è già in esecuzione. Chiudere tutte le finestre e i processi VS Code, quindi rilanciare questo script.'
}

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    throw 'Git non è installato o non è nel PATH.'
}
if (-not (Get-Command code -ErrorAction SilentlyContinue)) {
    throw "CLI 'code' non trovata nel PATH. Abilitare il comando CLI di Visual Studio Code e riprovare."
}

$RepoDir = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
if ((Split-Path -Leaf $RepoDir) -ne 'Ciao-GUI') {
    throw "La root del repository deve chiamarsi Ciao-GUI: $RepoDir"
}

# Verifica la root Git senza confrontare percorsi PowerShell e Git:
# su drive di rete mappati Git può restituire il percorso UNC.
$GitPrefixOutput = & git -C $RepoDir rev-parse --show-prefix 2>$null
if ($LASTEXITCODE -ne 0) {
    throw "La cartella non appartiene a un repository Git: $RepoDir"
}
if (-not [string]::IsNullOrWhiteSpace(($GitPrefixOutput -join '').Trim())) {
    throw "La cartella dello script non coincide con la root Git: $RepoDir"
}

$BuildRoot = Join-Path $RepoDir 'build'
$CargoRoot = Join-Path $BuildRoot 'target'
if (-not (Test-Path -LiteralPath $CargoRoot -PathType Container)) {
    throw "Directory Cargo Native non trovata: $CargoRoot. Eseguire prima scripts/setup-build.ps1."
}
if (-not (Test-Path -LiteralPath (Join-Path $CargoRoot 'rust-analyzer') -PathType Container)) {
    throw "Directory rust-analyzer non trovata: $(Join-Path $CargoRoot 'rust-analyzer'). Eseguire prima scripts/setup-build.ps1."
}

$env:CARGO_TARGET_DIR = $CargoRoot
$WorkspaceFile = Join-Path $RepoDir 'Ciao-GUI.Windows.code-workspace'
if (-not (Test-Path -LiteralPath $WorkspaceFile -PathType Leaf)) {
    throw "Workspace VS Code non trovato: $WorkspaceFile"
}
Write-Host 'Avvio VS Code per Windows'
Write-Host "Workspace=$WorkspaceFile"
Write-Host "CARGO_TARGET_DIR=$env:CARGO_TARGET_DIR"
& code --new-window $WorkspaceFile
if ($LASTEXITCODE -ne 0) {
    throw "Avvio di VS Code non riuscito (exit code $LASTEXITCODE)."
}
