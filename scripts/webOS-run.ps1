#requires -Version 5.1
param(
    [ValidateSet('Release', 'Debug')]
    [string]$Profile = 'Release'
)
$ErrorActionPreference = 'Stop'

if ($env:OS -ne 'Windows_NT') { throw 'Questo script va eseguito su Windows.' }

$RepoDir = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
if ((Split-Path -Leaf $RepoDir) -ne 'Ciao-GUI') { throw "Root repository inattesa: $RepoDir" }
$WebDir = Join-Path $RepoDir 'apps/web'
$BuildRoot = Join-Path (Split-Path -Parent $RepoDir) 'Ciao-GUI-build'
$CargoTargetDir = Join-Path $BuildRoot 'windows/web/cargo'
$TrunkBuildDist = Join-Path $BuildRoot 'windows/web/dist'

foreach ($Path in @($CargoTargetDir, $TrunkBuildDist)) {
    if (-not (Test-Path -LiteralPath $Path -PathType Container)) {
        throw 'Directory Web assenti. Esegui prima: powershell.exe -NoProfile -File scripts/setup-build.ps1'
    }
}
if (-not (Test-Path -LiteralPath (Join-Path $RepoDir 'Cargo.lock') -PathType Leaf)) { throw 'Cargo.lock non trovato.' }

$env:CARGO_TARGET_DIR = $CargoTargetDir
$env:TRUNK_BUILD_DIST = $TrunkBuildDist

foreach ($Command in @('cargo', 'rustup', 'trunk')) {
    if (-not (Get-Command $Command -ErrorAction SilentlyContinue)) { throw "Comando '$Command' non trovato." }
}
$TrunkVersionOutput = (& trunk --version | Out-String).Trim()
if ($TrunkVersionOutput -notmatch '^trunk 0\.22\.2$') {
    throw "Versione Trunk richiesta: 0.22.2. Versione trovata: $TrunkVersionOutput. Installa con: cargo install trunk --version 0.22.2 --locked"
}
$InstalledTargets = & rustup target list --installed
if ($LASTEXITCODE -ne 0 -or $InstalledTargets -notcontains 'wasm32-unknown-unknown') {
    throw 'Target WASM mancante. Installa con: rustup target add wasm32-unknown-unknown'
}

Set-Location $WebDir
if ($Profile -eq 'Debug') {
    & trunk --config Trunk.debug.toml serve
} else {
    & trunk --config Trunk.toml serve --release
}
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
) {
    throw "Versione Trunk richiesta: 0.22.2. Versione trovata: $TrunkVersionOutput. Installa con: cargo install trunk --version 0.22.2 --locked"
}
$InstalledTargets = & rustup target list --installed
if ($LASTEXITCODE -ne 0 -or $InstalledTargets -notcontains 'wasm32-unknown-unknown') {
    throw 'Target WASM mancante. Installa con: rustup target add wasm32-unknown-unknown'
}

Set-Location $WebDir
if ($Profile -eq 'Debug') {
    & trunk --config Trunk.debug.toml serve
} else {
    & trunk --config Trunk.toml serve --release
}
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
