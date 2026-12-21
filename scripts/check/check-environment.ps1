#requires -Version 5.1
# Verifica non distruttiva dell'ambiente di sviluppo Ciao-GUI.
$ErrorActionPreference = 'Continue'
$script:PassCount = 0
$script:WarnCount = 0
$script:FailCount = 0
$script:PythonNeedsUpdate = $false
if (-not $env:PLAYWRIGHT_BROWSERS_PATH -and $env:LOCALAPPDATA) {
    $env:PLAYWRIGHT_BROWSERS_PATH = Join-Path $env:LOCALAPPDATA 'ms-playwright'
}

function Write-Ok([string]$Message) { Write-Host "[OK]      $Message" -ForegroundColor Green; $script:PassCount++ }
function Write-Warn([string]$Message) { Write-Host "[AVVISO]  $Message" -ForegroundColor Yellow; $script:WarnCount++ }
function Write-Fail([string]$Message) { Write-Host "[ERRORE]  $Message" -ForegroundColor Red; $script:FailCount++ }
function Write-Section([string]$Message) { Write-Host ''; Write-Host "==== $Message ====" -ForegroundColor Cyan }
function Test-Command([string]$Name) { return [bool](Get-Command $Name -ErrorAction SilentlyContinue) }
function Test-VersionAtLeast([string]$Actual, [string]$Required) {
    try { return ([version]$Actual -ge [version]$Required) } catch { return $false }
}
function Get-RustTargets {
    if (-not (Test-Command 'rustup')) { return @() }
    $items = & rustup target list --installed 2>$null
    return @($items | ForEach-Object { "$_".Trim() })
}

$RepoDir = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
if ((Split-Path -Leaf $RepoDir) -ne 'Ciao-GUI') { Write-Fail "Root repository inattesa: $RepoDir" }
if (Test-Command 'git') {
    # Verifica la root senza confrontare percorsi assoluti: una condivisione SMB
    # puo essere raggiunta sia tramite unita mappata (es. W:) sia tramite UNC.
    $gitPrefixOutput = & git -C $RepoDir rev-parse --show-prefix 2>$null
    $gitPrefixExitCode = $LASTEXITCODE
    if ($gitPrefixExitCode -eq 0 -and -not $gitPrefixOutput) {
        Write-Ok 'Root Git corretta'
    } elseif ($gitPrefixExitCode -eq 0) {
        Write-Fail "La cartella attesa non coincide con la root Git (percorso relativo: $gitPrefixOutput)."
    } else { Write-Fail "La cartella non appartiene a un repository Git: $RepoDir" }
} else { Write-Fail 'Git non trovato nel PATH.' }
if (-not (Test-Path -LiteralPath (Join-Path $RepoDir 'Cargo.toml') -PathType Leaf) -or
    -not (Test-Path -LiteralPath (Join-Path $RepoDir 'Cargo.lock') -PathType Leaf)) {
    Write-Fail 'Cargo.toml o Cargo.lock non trovato nella root del repository.'
}

Write-Host "Ciao-GUI | controllo ambiente | $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss K')"
Write-Host "Repository: $RepoDir"


Write-Section 'Python per gli script di test'
if (Test-Command 'python') {
    $pythonOutput = (& python --version 2>&1 | Out-String).Trim()
    if ($pythonOutput -match '^Python (\d+)\.(\d+)\.(\d+)') {
        $pythonVersion = [version]::new([int]$Matches[1], [int]$Matches[2], [int]$Matches[3])
        if ($pythonVersion -ge [version]'3.11.0') {
            Write-Ok "$pythonOutput (richiesto Python 3.11 o superiore)"
        } else {
            $script:PythonNeedsUpdate = $true
            Write-Warn "${pythonOutput}: richiesto Python 3.11 o superiore."
        }
    } else {
        $script:PythonNeedsUpdate = $true
        Write-Warn "Versione Python non riconosciuta: $pythonOutput"
    }
} else {
    $script:PythonNeedsUpdate = $true
    Write-Warn 'Python non trovato nel PATH.'
}

Write-Section 'Playwright e Chromium per Web E2E'
if (Test-Command 'python') {
    $playwrightVersion = (& python -c "from importlib.metadata import version; print(version('playwright'))" 2>$null | Select-Object -Last 1)
    $playwrightExit = $LASTEXITCODE
    if ($playwrightExit -eq 0 -and $playwrightVersion) {
        Write-Ok "Playwright Python $playwrightVersion"
        $chromiumPath = (& python -c "from playwright.sync_api import sync_playwright; p=sync_playwright().start(); print(p.chromium.executable_path); p.stop()" 2>$null | Select-Object -Last 1)
        $chromiumProbeExit = $LASTEXITCODE
        if ($chromiumProbeExit -eq 0 -and $chromiumPath -and (Test-Path -LiteralPath $chromiumPath -PathType Leaf)) {
            Write-Ok "Chromium Playwright presente: $chromiumPath"
        } else {
            Write-Fail 'Chromium Playwright mancante: eseguire scripts/setup/update-environment.ps1.'
        }
    } else {
        Write-Fail 'Pacchetto Python Playwright mancante: eseguire scripts/setup/update-environment.ps1.'
    }
} else {
    Write-Fail 'Impossibile verificare Playwright: Python non disponibile.'
}

Write-Section 'Rust e workspace Cargo'
foreach ($command in @('git', 'rustup', 'rustc', 'cargo')) {
    if (Test-Command $command) { Write-Ok "$command disponibile" } else { Write-Warn "$command non trovato nel PATH." }
}
if ((Test-Command 'rustc') -and (Test-Command 'cargo') -and (Test-Command 'rustup')) {
    $rustOutput = (& rustc --version 2>&1 | Out-String).Trim()
    if ($rustOutput -match '^rustc ([0-9.]+)') {
        $rustVersion = $Matches[1]
        if (Test-VersionAtLeast $rustVersion '1.95.0') { Write-Ok "rustc $rustVersion (MSRV 1.95)" } else { Write-Fail "rustc $rustVersion e inferiore alla MSRV 1.95." }
    } else { Write-Warn "Versione rustc non riconosciuta: $rustOutput" }
    Write-Host ((& cargo --version 2>&1 | Out-String).Trim())
    $active = (& rustup show active-toolchain 2>$null | Out-String).Trim()
    if ($active -match 'stable') { Write-Ok "Toolchain attiva: $active" } else { Write-Warn "Toolchain attiva non stable: $active" }
    Write-Host 'Aggiornamenti Rust disponibili (rustup check):'
    & rustup check
    $components = & rustup component list --installed 2>$null
    if ($components -match '^rustfmt-') { Write-Ok 'rustfmt installato' } else { Write-Warn 'rustfmt mancante.' }
    if ($components -match '^clippy-') { Write-Ok 'clippy installato' } else { Write-Warn 'clippy mancante.' }
    $targets = Get-RustTargets
    if ($targets -contains 'wasm32-unknown-unknown') { Write-Ok 'Target WebAssembly installato' } else { Write-Warn 'Target wasm32-unknown-unknown mancante.' }
    Push-Location $RepoDir
    & cargo metadata --locked --no-deps --format-version 1 *> $null
    $metadataExit = $LASTEXITCODE
    Pop-Location
    if ($metadataExit -eq 0) { Write-Ok 'Workspace Cargo e Cargo.lock coerenti' } else { Write-Fail 'cargo metadata --locked non riuscito.' }
}

if (Test-Command 'trunk') {
    $trunkOutput = (& trunk --version 2>&1 | Out-String).Trim()
    if ($trunkOutput -match '^trunk 0\.22\.2$') { Write-Ok 'Trunk 0.22.2' } else { Write-Warn "Trunk rilevato '$trunkOutput'; richiesto esattamente 0.22.2." }
} else { Write-Warn 'Trunk non installato (richiesto per Web).' }

Write-Section 'Visual Studio, MSVC e Windows SDK'
$programFilesX86 = [Environment]::GetEnvironmentVariable('ProgramFiles(x86)')
$vswhere = Join-Path $programFilesX86 'Microsoft Visual Studio\Installer\vswhere.exe'
$vsInstall = $null
if (Test-Path -LiteralPath $vswhere) {
    $vsInstall = (& $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath 2>$null | Select-Object -First 1)
}
if ($vsInstall) {
    $vcTools = Join-Path $vsInstall 'VC\Tools\MSVC'
    $sdkInclude = Join-Path $programFilesX86 'Windows Kits\10\Include'
    if (Test-Path -LiteralPath $vcTools -PathType Container) { Write-Ok "MSVC C++ presente: $vcTools" } else { Write-Fail 'Visual Studio individuato ma MSVC C++ non presente.' }
    if (Test-Path -LiteralPath $sdkInclude -PathType Container) { Write-Ok "Windows SDK presente: $sdkInclude" } else { Write-Warn 'Windows SDK non rilevato nella cartella standard.' }
} else { Write-Fail 'Visual Studio Build Tools con componente VC.Tools.x86.x64 non trovato.' }
if ((Test-Command 'cl.exe') -and (Test-Command 'link.exe')) {
    Write-Ok 'cl.exe e link.exe disponibili nel PATH'
} else {
    Write-Warn 'cl.exe/link.exe assenti dal PATH corrente: aprire VS Code da Developer PowerShell for VS.'
}

Write-Section 'Git, VS Code e aggiornamenti software'
if (Test-Command 'winget') {
    Write-Host 'Inventario Git e Visual Studio tramite winget (sola lettura):'
    & winget list --id Git.Git --exact
    & winget list --id Microsoft.VisualStudio.2022.BuildTools --exact
} else { Write-Warn 'winget non disponibile: inventario Git/Visual Studio saltato.' }
if (Test-Command 'code') {
    $extensions = & code --list-extensions 2>$null
    foreach ($extension in @('openai.chatgpt', 'rust-lang.rust-analyzer', 'slint.slint', 'vadimcn.vscode-lldb', 'ms-vscode.wasm-dwarf-debugging')) {
        if ($extensions -contains $extension) { Write-Ok "Estensione VS Code $extension" } else { Write-Warn "Estensione mancante: $extension" }
    }
} else { Write-Warn 'CLI code non disponibile: controllo estensioni VS Code saltato.' }

Write-Host ''
Write-Host '==== Riepilogo ===='
Write-Host "OK: $script:PassCount | Avvisi: $script:WarnCount | Errori: $script:FailCount"
Write-Host 'Controllo non distruttivo: non installa, aggiorna, ripara o rimuove componenti.'
if ($script:PythonNeedsUpdate) {
    Write-Host ''
    Write-Host 'AZIONE RICHIESTA: la procedura di aggiornamento deve installare/aggiornare Python 3.11 o superiore.' -ForegroundColor Yellow
}
if ($script:FailCount -gt 0) { exit 1 }
exit 0
