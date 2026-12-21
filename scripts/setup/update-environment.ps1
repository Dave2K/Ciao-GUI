#requires -Version 5.1
param([switch]$Elevated, [string]$PlaywrightBrowsersPath)

$ErrorActionPreference = 'Stop'

# Playwright deve usare la directory browser dell'utente che avvia la task,
# anche quando il resto della procedura viene eseguito con privilegi elevati.
if (-not $PlaywrightBrowsersPath -and $env:LOCALAPPDATA) {
    $PlaywrightBrowsersPath = Join-Path $env:LOCALAPPDATA 'ms-playwright'
}
if ($PlaywrightBrowsersPath) { $env:PLAYWRIGHT_BROWSERS_PATH = $PlaywrightBrowsersPath }

# Il task si auto-eleva: l'aggiornamento MSVC/Windows SDK richiede privilegi amministrativi.
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = New-Object Security.Principal.WindowsPrincipal($identity)
$isAdmin = $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    try {
        # Apri Windows Terminal elevato, come ambiente interattivo per la task.
        $wt = Get-Command 'wt.exe' -ErrorAction SilentlyContinue
        if ($wt) {
            $arguments = '-w new new-tab --title "Ciao-GUI - Aggiorna ambiente" pwsh.exe -NoProfile -ExecutionPolicy Bypass -File "' + $PSCommandPath + '" -Elevated -PlaywrightBrowsersPath "' + $PlaywrightBrowsersPath + '"'
            Start-Process -FilePath $wt.Source -Verb RunAs -WorkingDirectory (Get-Location).Path -ArgumentList $arguments
            exit 0
        }

        # Ripiego: se Windows Terminal non è disponibile, usa PowerShell elevato.
        $hostExe = (Get-Process -Id $PID).Path
        $arguments = '-NoProfile -ExecutionPolicy Bypass -File "' + $PSCommandPath + '" -Elevated -PlaywrightBrowsersPath "' + $PlaywrightBrowsersPath + '"'
        $process = Start-Process -FilePath $hostExe -Verb RunAs -Wait -PassThru -WorkingDirectory (Get-Location).Path -ArgumentList $arguments
        exit $process.ExitCode
    } catch {
        Write-Error "Impossibile avviare l'aggiornamento come amministratore: $_"
        Read-Host 'Premi INVIO per chiudere'
        exit 1
    }
}

trap {
    Write-Error $_
    Read-Host 'Premi INVIO per chiudere'
    exit 1
}

function Test-Command([string]$Name) { return [bool](Get-Command $Name -ErrorAction SilentlyContinue) }
function Invoke-Checked([string]$Name, [string[]]$Arguments) {
    Write-Host ''
    Write-Host "==> $Name $($Arguments -join ' ')" -ForegroundColor Cyan
    & $Name @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Comando '$Name' terminato con codice $LASTEXITCODE." }
}

$RepoDir = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
if ((Split-Path -Leaf $RepoDir) -ne 'Ciao-GUI') { throw "Root repository inattesa: $RepoDir" }
foreach ($command in @('rustup', 'cargo')) {
    if (-not (Test-Command $command)) { throw "$command non trovato. Installare prima Rust tramite https://rustup.rs/." }
}

Write-Host ''
Write-Host '==== Verifica iniziale ambiente (diagnostica, non blocca le correzioni) ====' -ForegroundColor Cyan
& pwsh.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot '..\check\check-environment.ps1')
$preCheckExit = $LASTEXITCODE
Write-Host "Verifica iniziale terminata (codice: $preCheckExit)." -ForegroundColor Yellow

Write-Host 'Ciao-GUI | aggiornamento componenti Windows' -ForegroundColor Cyan
Write-Host @'
Operazioni previste:
  - aggiornare Rust stable e rustfmt/clippy;
  - garantire il target WebAssembly;
  - installare/aggiornare Trunk 0.22.2;
  - installare/aggiornare Playwright per Python e il browser Chromium richiesto dagli E2E Web;
  - installare/aggiornare le estensioni VS Code raccomandate, inclusa Codex ufficiale OpenAI (openai.chatgpt), se la CLI code è disponibile;
  - aggiornare Git tramite winget, se disponibile;
  - aggiornare Visual Studio Build Tools con il Visual Studio Installer.

Non verranno eseguiti Windows Update, SFC /scannow, DISM /RestoreHealth, pulizie o rimozioni.
'@
Write-Host ''
Write-Host '==> Aggiornamento rustup' -ForegroundColor Cyan
& rustup self update
if ($LASTEXITCODE -ne 0) { Write-Warning 'rustup e gestito da un package manager esterno o non puo auto-aggiornarsi; verificare con il gestore che lo ha installato.' }
Invoke-Checked 'rustup' @('update', 'stable')
Invoke-Checked 'rustup' @('component', 'add', '--toolchain', 'stable', 'rustfmt', 'clippy')
Invoke-Checked 'rustup' @('target', 'add', '--toolchain', 'stable', 'wasm32-unknown-unknown')
$trunkVersion = $null
if (Test-Command 'trunk') {
    $trunkVersionOutput = (& trunk --version 2>$null | Select-Object -First 1)
    if ($trunkVersionOutput -match '^trunk\s+([0-9]+\.[0-9]+\.[0-9]+)') {
        $trunkVersion = $Matches[1]
    }
}

if ($trunkVersion -eq '0.22.2') {
    Write-Host 'Trunk 0.22.2 è già installato: compilazione non necessaria.' -ForegroundColor Green
} else {
    $detectedTrunkVersion = if ($trunkVersion) { $trunkVersion } else { 'assente o non riconosciuta' }
    Write-Host "==> Installazione/aggiornamento Trunk 0.22.2 (versione rilevata: $detectedTrunkVersion)" -ForegroundColor Cyan
    Invoke-Checked 'cargo' @('+stable', 'install', '--locked', '--version', '0.22.2', '--force', 'trunk')
}

# Python 3.11 è il runtime richiesto per gli script di test del repository.
$pythonVersion = $null
if (Test-Command 'python') {
    $pythonOutput = (& python --version 2>&1 | Out-String).Trim()
    if ($pythonOutput -match '^Python (\d+)\.(\d+)\.(\d+)') { $pythonVersion = [version]::new([int]$Matches[1], [int]$Matches[2], [int]$Matches[3]) }
}
if (-not $pythonVersion -or $pythonVersion -lt [version]'3.11.0') {
    if (Test-Command 'winget') {
        Write-Host ''
        Write-Host '==> Installazione/aggiornamento Python 3.11 tramite winget' -ForegroundColor Cyan
        if (-not $pythonVersion) { & winget install --id Python.Python.3.11 --exact --scope user --accept-source-agreements --accept-package-agreements }
        else { & winget upgrade --id Python.Python.3.11 --exact --accept-source-agreements --accept-package-agreements }
        if ($LASTEXITCODE -ne 0) { throw "Installazione/aggiornamento Python 3.11 fallito (codice $LASTEXITCODE)." }
        Write-Host 'Python 3.11 gestito da winget. Aprire un nuovo terminale PowerShell per aggiornare il PATH.' -ForegroundColor Yellow
    } else { Write-Warning 'winget non disponibile: installare Python 3.11 dal sito ufficiale https://www.python.org/downloads/windows/.' }
} else { Write-Host "Python $pythonVersion già conforme: nessun intervento." -ForegroundColor Green }

# Playwright e Chromium sono prerequisiti gestiti dalla task, non installazioni manuali.
if (-not (Test-Command 'python')) { throw 'Python non disponibile dopo la fase di installazione: impossibile predisporre Playwright.' }
$pythonVersionOutput = (& python --version 2>&1 | Out-String).Trim()
if ($pythonVersionOutput -notmatch '^Python (\d+)\.(\d+)\.(\d+)') { throw "Versione Python non riconosciuta: $pythonVersionOutput" }
$playwrightPythonVersion = [version]::new([int]$Matches[1], [int]$Matches[2], [int]$Matches[3])
if ($playwrightPythonVersion -lt [version]'3.11.0') { throw "Playwright richiede Python 3.11 o superiore; rilevato $pythonVersionOutput." }
if (-not $env:PLAYWRIGHT_BROWSERS_PATH) { throw "PLAYWRIGHT_BROWSERS_PATH non configurato: impossibile garantire l'installazione Chromium nel profilo utente corretto." }
Write-Host ''
Write-Host '==> Installazione/aggiornamento Playwright per Python' -ForegroundColor Cyan
Invoke-Checked 'python' @('-m', 'pip', 'install', '--upgrade', 'playwright')
Write-Host ''
Write-Host "==> Installazione/aggiornamento Chromium Playwright in $env:PLAYWRIGHT_BROWSERS_PATH" -ForegroundColor Cyan
Invoke-Checked 'python' @('-m', 'playwright', 'install', 'chromium')

if (Test-Command 'code') {
    $installedExtensions = @(& code --list-extensions 2>$null)
    foreach ($extension in @('openai.chatgpt', 'rust-lang.rust-analyzer', 'slint.slint', 'vadimcn.vscode-lldb', 'ms-vscode.wasm-dwarf-debugging')) {
        if ($installedExtensions -contains $extension) { Write-Host "Estensione già presente: $extension (aggiornamenti automatici gestiti da VS Code)." -ForegroundColor Green }
        else { Invoke-Checked 'code' @('--install-extension', $extension) }
    }
} else {
    Write-Warning 'Comando code non disponibile: aggiornamento estensioni VS Code saltato.'
}

if (Test-Command 'winget') {
    if (Test-Command 'git') {
        Write-Host ''
        Write-Host '==> Aggiornamento Git for Windows tramite winget' -ForegroundColor Cyan
        & winget upgrade --id Git.Git --exact --accept-source-agreements --accept-package-agreements
        if ($LASTEXITCODE -ne 0) { Write-Warning "winget non ha aggiornato Git (codice $LASTEXITCODE); verificare manualmente." }
    } else {
        Invoke-Checked 'winget' @('install', '--id', 'Git.Git', '--exact', '--accept-source-agreements', '--accept-package-agreements')
    }
} else {
    Write-Warning 'winget non disponibile: installare/aggiornare Git for Windows dal sito ufficiale.'
}

$programFilesX86 = [Environment]::GetEnvironmentVariable('ProgramFiles(x86)')
$vswhere = Join-Path $programFilesX86 'Microsoft Visual Studio\Installer\vswhere.exe'
$installer = Join-Path $programFilesX86 'Microsoft Visual Studio\Installer\setup.exe'
if ((Test-Path -LiteralPath $vswhere) -and (Test-Path -LiteralPath $installer)) {
    $instances = @(& $vswhere -all -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath 2>$null | Where-Object { $_ -and (Test-Path -LiteralPath $_) })
    if ($instances.Count -gt 0) {
        foreach ($instance in $instances) {
                Write-Host ''
                Write-Host "==> Aggiornamento Visual Studio: $instance" -ForegroundColor Cyan
                $arguments = @('update', '--installPath', ('"' + $instance + '"'), '--passive', '--norestart')
                $process = Start-Process -FilePath $installer -ArgumentList $arguments -Wait -PassThru
                if ($process.ExitCode -notin @(0, 3010)) { throw "Visual Studio Installer codice $($process.ExitCode) per $instance." }
                if ($process.ExitCode -eq 3010) { Write-Warning "Visual Studio aggiornato: Windows richiede un riavvio per completare l'aggiornamento." }
        }
    } else {
        Write-Warning 'Nessuna istanza Visual Studio con MSVC rilevata: installare il workload Desktop development with C++ tramite Visual Studio Installer.'
    }
} else {
    Write-Warning 'Visual Studio Installer/vswhere non trovato: aggiornare MSVC/Windows SDK con Visual Studio Installer.'
}

Write-Host ''
Write-Host ''
Write-Host '==== Verifica finale ambiente ====' -ForegroundColor Cyan
& (Join-Path $PSScriptRoot '..\check\check-environment.ps1')
$postCheckExit = $LASTEXITCODE
if ($postCheckExit -ne 0) { throw "La verifica finale ha rilevato errori (codice $postCheckExit)." }
Write-Host 'Verifica e aggiornamento ambiente completati.' -ForegroundColor Green
Write-Host 'Gli aggiornamenti generali di Windows restano gestiti da Windows Update.'

Read-Host 'Premi INVIO per chiudere'
