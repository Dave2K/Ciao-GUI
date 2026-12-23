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

function Write-Ok([string]$Message) { Write-Host "[OK]      $Message" -ForegroundColor Green; $script:PassCount++ }
function Write-Warn([string]$Message) { Write-Host "[AVVISO]  $Message" -ForegroundColor Yellow; $script:WarnCount++ }
function Write-Fail([string]$Message) { Write-Host "[ERRORE]  $Message" -ForegroundColor Red; $script:FailCount++ }
function Write-RepairableIssue([string]$Message, [bool]$BeforeCorrections) {
    if ($BeforeCorrections) { Write-Warn $Message } else { Write-Fail $Message }
}
function Write-Section([string]$Message) { Write-Host ''; Write-Host "==== $Message ====" -ForegroundColor Cyan }
function Test-VersionAtLeast([string]$Actual, [string]$Required) {
    try { return ([version]$Actual -ge [version]$Required) } catch { return $false }
}
function Get-RustTargets {
    if (-not (Test-Command 'rustup')) { return @() }
    $items = & rustup target list --installed 2>$null
    return @($items | ForEach-Object { "$_".Trim() })
}

function Get-PlaywrightBrowserState {
    $planOutput = @(& python -m playwright install --dry-run chromium 2>&1 | ForEach-Object { "$_" })
    $planExit = $LASTEXITCODE
    if ($planExit -ne 0) { throw "Playwright install --dry-run non riuscito (codice $planExit)." }
    $expected = @(
        foreach ($line in $planOutput) {
            if ($line -match '^\s*Install location:\s*(.+?)\s*$') {
                [IO.Path]::GetFullPath($Matches[1].Trim())
            }
        }
    ) | Select-Object -Unique
    if (-not $expected -or $expected.Count -eq 0) {
        throw 'Playwright --dry-run non ha restituito le directory delle revisioni richieste.'
    }
    $listOutput = @(& python -m playwright install --list 2>&1 | ForEach-Object { "$_" })
    $listExit = $LASTEXITCODE
    if ($listExit -ne 0) { throw "Playwright install --list non riuscito (codice $listExit)." }
    $installed = @{}
    foreach ($line in $listOutput) {
        $candidate = "$line".Trim()
        if ($candidate -match '^[A-Za-z]:\\') {
            try { $installed[[IO.Path]::GetFullPath($candidate)] = $true } catch {}
        }
    }
    $missing = @(
        foreach ($location in $expected) {
            if (-not $installed.ContainsKey($location) -or
                -not (Test-Path -LiteralPath $location -PathType Container)) {
                $location
            }
        }
    )
    return [pscustomobject]@{ Expected = @($expected); Missing = @($missing) }
}

function Invoke-WingetUpgrade([string]$PackageId, [string]$Label) {
    Write-Host ''
    Write-Host "==> Verifica/aggiornamento $Label tramite winget" -ForegroundColor Cyan
    & winget upgrade --id $PackageId --exact --accept-source-agreements --accept-package-agreements
    $exitCode = $LASTEXITCODE
    if ($exitCode -eq 0) {
        Write-Host "${Label}: comando completato senza errori." -ForegroundColor Green
    } elseif ($exitCode -eq -1978335189) {
        Write-Host "${Label}: winget non ha trovato un aggiornamento applicabile (UPDATE_NOT_APPLICABLE)." -ForegroundColor Green
    } else {
        Write-Warning "Verifica/aggiornamento $Label non riuscito (codice $exitCode)."
    }
}

function Get-VSCodeMarketplaceVersions([string[]]$Extensions) {
    $filters = @(
        foreach ($id in $Extensions) {
            @{
                criteria = @(@{ filterType = 7; value = $id })
                pageNumber = 1
                pageSize = 1
                sortBy = 0
                sortOrder = 0
            }
        }
    )
    $body = @{
        filters = $filters
        assetTypes = @()
        flags = 1
    } | ConvertTo-Json -Depth 8
    $response = Invoke-RestMethod -Uri 'https://marketplace.visualstudio.com/_apis/public/gallery/extensionquery' -Method Post -Headers @{ Accept = 'application/json;api-version=7.2-preview.1' } -ContentType 'application/json' -Body $body -TimeoutSec 30
    $versions = @{}
    foreach ($result in $response.results) {
        foreach ($extension in $result.extensions) {
            $id = "$($extension.publisher.publisherName).$($extension.extensionName)"
            if ($extension.versions -and $extension.versions.Count -gt 0) {
                $versions[$id.ToLowerInvariant()] = [string]$extension.versions[0].version
            }
        }
    }
    return $versions
}
function ConvertTo-ComparableExtensionVersion([string]$Value) {
    if ($Value -match '^(\d+)\.(\d+)\.(\d+)(?:\.(\d+))?(?:[-+].*)?$') {
        $revision = if ($Matches[4]) { [int]$Matches[4] } else { 0 }
        return [version]::new([int]$Matches[1], [int]$Matches[2], [int]$Matches[3], $revision)
    }
    return $null
}

function Invoke-EnvironmentCheck([switch]$BeforeCorrections) {
    $ErrorActionPreference = 'Continue'
    $script:PassCount = 0
    $script:WarnCount = 0
    $script:FailCount = 0
    $script:PythonNeedsUpdate = $false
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
            try {
                $browserState = Get-PlaywrightBrowserState
                if ($browserState.Missing.Count -eq 0) {
                    Write-Ok "Browser Chromium e componenti ausiliari presenti alle revisioni richieste ($($browserState.Expected.Count) elementi)"
                } else {
                    Write-RepairableIssue "Revisioni Playwright mancanti/non coerenti: $($browserState.Missing -join '; ')" ([bool]$BeforeCorrections)
                }
            } catch {
                Write-RepairableIssue "Impossibile verificare le revisioni browser Playwright: $_" ([bool]$BeforeCorrections)
            }
        } else {
            Write-RepairableIssue 'Pacchetto Python Playwright mancante: verrà installato/aggiornato dalla procedura.' ([bool]$BeforeCorrections)
        }
    } else {
        Write-RepairableIssue 'Playwright non verificabile perché Python non è disponibile; la procedura tenterà di predisporre Python e Playwright.' ([bool]$BeforeCorrections)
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
        if ($trunkOutput -match '^trunk\s+\d+\.\d+\.\d+$') { Write-Ok "Trunk disponibile: $trunkOutput (policy latest)" } else { Write-Warn "Versione Trunk non riconosciuta: '$trunkOutput'." }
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
    
    if ($script:FailCount -gt 0) { return }
}

Write-Host ''
Write-Host '==== Verifica iniziale ambiente (diagnostica, non blocca le correzioni) ====' -ForegroundColor Cyan
Invoke-EnvironmentCheck -BeforeCorrections
$preCheckExit = [int]($script:FailCount -gt 0)
Write-Host "Verifica iniziale terminata (codice: $preCheckExit)." -ForegroundColor Yellow

Write-Host 'Ciao-GUI | aggiornamento componenti Windows' -ForegroundColor Cyan
Write-Host @'
Operazioni previste:
  - aggiornare Rust stable e rustfmt/clippy;
  - garantire il target WebAssembly;
  - installare/aggiornare Trunk alla release stabile più recente;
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
$stableComponents = @(& rustup component list --toolchain stable --installed 2>$null)
foreach ($component in @('rustfmt', 'clippy')) {
    if ($stableComponents -match "^$component-") {
        Write-Host "Componente Rust $component già installato: download saltato." -ForegroundColor Green
    } else {
        Invoke-Checked 'rustup' @('component', 'add', '--toolchain', 'stable', $component)
    }
}
$stableTargets = @(& rustup target list --toolchain stable --installed 2>$null | ForEach-Object { "$_".Trim() })
if ($stableTargets -contains 'wasm32-unknown-unknown') {
    Write-Host 'Target wasm32-unknown-unknown già installato: download saltato.' -ForegroundColor Green
} else {
    Invoke-Checked 'rustup' @('target', 'add', '--toolchain', 'stable', 'wasm32-unknown-unknown')
}
$trunkVersion = $null
if (Test-Command 'trunk') {
    $trunkVersionOutput = (& trunk --version 2>$null | Select-Object -First 1)
    if ($trunkVersionOutput -match '^trunk\s+([0-9]+\.[0-9]+\.[0-9]+)') {
        $trunkVersion = $Matches[1]
    }
}

if ($trunkVersion) {
    Write-Host "Trunk $trunkVersion rilevato; Cargo verificherà la release stabile più recente." -ForegroundColor Cyan
} else {
    Write-Host 'Trunk non installato; installazione dell’ultima release stabile.' -ForegroundColor Cyan
}
Invoke-Checked 'cargo' @('+stable', 'install', '--locked', 'trunk')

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
        if (-not $pythonVersion) {
            & winget install --id Python.Python.3.11 --exact --scope user --accept-source-agreements --accept-package-agreements
            if ($LASTEXITCODE -ne 0) { throw "Installazione Python 3.11 fallita (codice $LASTEXITCODE)." }
        } else {
            Invoke-WingetUpgrade -PackageId 'Python.Python.3.11' -Label 'Python 3.11'
        }
        Write-Host 'Python 3.11 gestito da winget. Aprire un nuovo terminale PowerShell per aggiornare il PATH.' -ForegroundColor Yellow
    } else { Write-Warning 'winget non disponibile: installare Python 3.11 dal sito ufficiale https://www.python.org/downloads/windows/.' }
} else {
    Write-Host "Python $pythonVersion soddisfa il requisito minimo." -ForegroundColor Green
    if (Test-Command 'winget') {
        Invoke-WingetUpgrade -PackageId 'Python.Python.3.11' -Label 'Python 3.11'
    } else { Write-Warning 'winget non disponibile: aggiornamento automatico del pacchetto Python non eseguibile.' }
}

# Playwright e Chromium sono prerequisiti gestiti dalla task, non installazioni manuali.
if (-not (Test-Command 'python')) { throw 'Python non disponibile dopo la fase di installazione: impossibile predisporre Playwright.' }
$pythonVersionOutput = (& python --version 2>&1 | Out-String).Trim()
if ($pythonVersionOutput -notmatch '^Python (\d+)\.(\d+)\.(\d+)') { throw "Versione Python non riconosciuta: $pythonVersionOutput" }
$playwrightPythonVersion = [version]::new([int]$Matches[1], [int]$Matches[2], [int]$Matches[3])
if ($playwrightPythonVersion -lt [version]'3.11.0') { throw "Playwright richiede Python 3.11 o superiore; rilevato $pythonVersionOutput." }
if (-not $env:PLAYWRIGHT_BROWSERS_PATH) { throw "PLAYWRIGHT_BROWSERS_PATH non configurato: impossibile garantire l'installazione Chromium nel profilo utente corretto." }
Write-Host ''
Write-Host ''
Write-Host '==> Verifica/aggiornamento pip tramite confronto versioni pip' -ForegroundColor Cyan
Invoke-Checked 'python' @('-m', 'pip', 'install', '--upgrade', 'pip')
Write-Host ''
Write-Host '==> Verifica/aggiornamento Playwright Python tramite confronto versioni pip' -ForegroundColor Cyan
Invoke-Checked 'python' @('-m', 'pip', 'install', '--upgrade', 'playwright')

Write-Host ''
Write-Host '==> Verifica revisioni Chromium, Headless Shell e componenti ausiliari Playwright' -ForegroundColor Cyan
$browserState = Get-PlaywrightBrowserState
if ($browserState.Missing.Count -gt 0) {
    Write-Host "Revisioni da installare/aggiornare: $($browserState.Missing -join '; ')" -ForegroundColor Yellow
    Invoke-Checked 'python' @('-m', 'playwright', 'install', 'chromium', '--no-remove')
    $browserState = Get-PlaywrightBrowserState
    if ($browserState.Missing.Count -gt 0) {
        throw "Installazione Playwright incompleta: revisioni ancora mancanti: $($browserState.Missing -join '; ')"
    }
    Write-Host 'Tutte le revisioni Playwright richieste sono presenti.' -ForegroundColor Green
} else {
    Write-Host "Tutte le $($browserState.Expected.Count) revisioni Playwright richieste sono già presenti: download saltato." -ForegroundColor Green
}

if (Test-Command 'code') {
    $extensions = @('openai.chatgpt', 'rust-lang.rust-analyzer', 'slint.slint', 'vadimcn.vscode-lldb', 'ms-vscode.wasm-dwarf-debugging')
    $installedExtensions = @{}
    $installedOutput = @(& code --list-extensions --show-versions 2>$null)
    foreach ($line in $installedOutput) {
        if ("$line" -match '^(?<Id>[^@]+)@(?<Version>.+)$') {
            $installedExtensions[$Matches.Id.ToLowerInvariant()] = $Matches.Version
        }
    }

    $marketplaceVersions = @{}
    try {
        $marketplaceVersions = Get-VSCodeMarketplaceVersions -Extensions $extensions
    } catch {
        Write-Warning "Marketplace VS Code non consultabile: non verranno forzati aggiornamenti delle estensioni già installate. $_"
    }

    foreach ($extension in $extensions) {
        $key = $extension.ToLowerInvariant()
        $installedVersion = $installedExtensions[$key]
        $latestVersion = $marketplaceVersions[$key]
        try {
            if (-not $installedVersion) {
                if ($latestVersion) {
                    Write-Host "==> Installazione $extension@$latestVersion (estensione mancante)" -ForegroundColor Cyan
                    Invoke-Checked 'code' @('--install-extension', "$extension@$latestVersion")
                } else {
                    Write-Host "==> Installazione $extension (versione remota non verificata)" -ForegroundColor Cyan
                    Invoke-Checked 'code' @('--install-extension', $extension)
                }
                continue
            }
            if (-not $latestVersion) {
                Write-Host "$extension $installedVersion già installata; versione Marketplace non verificabile, aggiornamento saltato." -ForegroundColor Yellow
                continue
            }
            $installedComparable = ConvertTo-ComparableExtensionVersion $installedVersion
            $latestComparable = ConvertTo-ComparableExtensionVersion $latestVersion
            if ($null -eq $installedComparable -or $null -eq $latestComparable) {
                Write-Warning "Versione non confrontabile per $extension (installata: $installedVersion; Marketplace: $latestVersion); download saltato."
            } elseif ($installedComparable -ge $latestComparable) {
                Write-Host "$extension $installedVersion è già aggiornata (Marketplace: $latestVersion): download saltato." -ForegroundColor Green
            } else {
                Write-Host "==> Aggiornamento $extension da $installedVersion a $latestVersion" -ForegroundColor Cyan
                Invoke-Checked 'code' @('--install-extension', "$extension@$latestVersion")
            }
        } catch {
            Write-Warning "Aggiornamento/installazione dell'estensione $extension non riuscito: $_"
        }
    }
} else {
    Write-Warning 'Comando code non disponibile: aggiornamento estensioni VS Code saltato.'
}

if (Test-Command 'winget') {
    if (Test-Command 'git') {
        Invoke-WingetUpgrade -PackageId 'Git.Git' -Label 'Git for Windows'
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
Invoke-EnvironmentCheck
$postCheckExit = [int]($script:FailCount -gt 0)
if ($postCheckExit -ne 0) { throw "La verifica finale ha rilevato errori (codice $postCheckExit)." }
Write-Host 'Verifica e aggiornamento ambiente completati.' -ForegroundColor Green
Write-Host 'Gli aggiornamenti generali di Windows restano gestiti da Windows Update.'

Read-Host 'Premi INVIO per chiudere'
) { Write-Ok "Trunk disponibile: $trunkOutput (policy latest)" } else { Write-Warn "Versione Trunk non riconosciuta: '$trunkOutput'." }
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
    
    if ($script:FailCount -gt 0) { return }
}

Write-Host ''
Write-Host '==== Verifica iniziale ambiente (diagnostica, non blocca le correzioni) ====' -ForegroundColor Cyan
Invoke-EnvironmentCheck -BeforeCorrections
$preCheckExit = [int]($script:FailCount -gt 0)
Write-Host "Verifica iniziale terminata (codice: $preCheckExit)." -ForegroundColor Yellow

Write-Host 'Ciao-GUI | aggiornamento componenti Windows' -ForegroundColor Cyan
Write-Host @'
Operazioni previste:
  - aggiornare Rust stable e rustfmt/clippy;
  - garantire il target WebAssembly;
  - installare/aggiornare l'ultima release stabile di Trunk;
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
$stableComponents = @(& rustup component list --toolchain stable --installed 2>$null)
foreach ($component in @('rustfmt', 'clippy')) {
    if ($stableComponents -match "^$component-") {
        Write-Host "Componente Rust $component già installato: download saltato." -ForegroundColor Green
    } else {
        Invoke-Checked 'rustup' @('component', 'add', '--toolchain', 'stable', $component)
    }
}
$stableTargets = @(& rustup target list --toolchain stable --installed 2>$null | ForEach-Object { "$_".Trim() })
if ($stableTargets -contains 'wasm32-unknown-unknown') {
    Write-Host 'Target wasm32-unknown-unknown già installato: download saltato.' -ForegroundColor Green
} else {
    Invoke-Checked 'rustup' @('target', 'add', '--toolchain', 'stable', 'wasm32-unknown-unknown')
}
$trunkVersion = $null
if (Test-Command 'trunk') {
    $trunkVersionOutput = (& trunk --version 2>$null | Select-Object -First 1)
    if ($trunkVersionOutput -match '^trunk\s+([0-9]+\.[0-9]+\.[0-9]+)') {
        $trunkVersion = $Matches[1]
    }
}

if ($trunkVersion) {
    Write-Host "Trunk $trunkVersion rilevato; Cargo verificherà la release stabile più recente." -ForegroundColor Cyan
} else {
    Write-Host 'Trunk non installato; installazione dell’ultima release stabile.' -ForegroundColor Cyan
}
Invoke-Checked 'cargo' @('+stable', 'install', '--locked', 'trunk')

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
        if (-not $pythonVersion) {
            & winget install --id Python.Python.3.11 --exact --scope user --accept-source-agreements --accept-package-agreements
            if ($LASTEXITCODE -ne 0) { throw "Installazione Python 3.11 fallita (codice $LASTEXITCODE)." }
        } else {
            Invoke-WingetUpgrade -PackageId 'Python.Python.3.11' -Label 'Python 3.11'
        }
        Write-Host 'Python 3.11 gestito da winget. Aprire un nuovo terminale PowerShell per aggiornare il PATH.' -ForegroundColor Yellow
    } else { Write-Warning 'winget non disponibile: installare Python 3.11 dal sito ufficiale https://www.python.org/downloads/windows/.' }
} else {
    Write-Host "Python $pythonVersion soddisfa il requisito minimo." -ForegroundColor Green
    if (Test-Command 'winget') {
        Invoke-WingetUpgrade -PackageId 'Python.Python.3.11' -Label 'Python 3.11'
    } else { Write-Warning 'winget non disponibile: aggiornamento automatico del pacchetto Python non eseguibile.' }
}

# Playwright e Chromium sono prerequisiti gestiti dalla task, non installazioni manuali.
if (-not (Test-Command 'python')) { throw 'Python non disponibile dopo la fase di installazione: impossibile predisporre Playwright.' }
$pythonVersionOutput = (& python --version 2>&1 | Out-String).Trim()
if ($pythonVersionOutput -notmatch '^Python (\d+)\.(\d+)\.(\d+)') { throw "Versione Python non riconosciuta: $pythonVersionOutput" }
$playwrightPythonVersion = [version]::new([int]$Matches[1], [int]$Matches[2], [int]$Matches[3])
if ($playwrightPythonVersion -lt [version]'3.11.0') { throw "Playwright richiede Python 3.11 o superiore; rilevato $pythonVersionOutput." }
if (-not $env:PLAYWRIGHT_BROWSERS_PATH) { throw "PLAYWRIGHT_BROWSERS_PATH non configurato: impossibile garantire l'installazione Chromium nel profilo utente corretto." }
Write-Host ''
Write-Host ''
Write-Host '==> Verifica/aggiornamento pip tramite confronto versioni pip' -ForegroundColor Cyan
Invoke-Checked 'python' @('-m', 'pip', 'install', '--upgrade', 'pip')
Write-Host ''
Write-Host '==> Verifica/aggiornamento Playwright Python tramite confronto versioni pip' -ForegroundColor Cyan
Invoke-Checked 'python' @('-m', 'pip', 'install', '--upgrade', 'playwright')

Write-Host ''
Write-Host '==> Verifica revisioni Chromium, Headless Shell e componenti ausiliari Playwright' -ForegroundColor Cyan
$browserState = Get-PlaywrightBrowserState
if ($browserState.Missing.Count -gt 0) {
    Write-Host "Revisioni da installare/aggiornare: $($browserState.Missing -join '; ')" -ForegroundColor Yellow
    Invoke-Checked 'python' @('-m', 'playwright', 'install', 'chromium', '--no-remove')
    $browserState = Get-PlaywrightBrowserState
    if ($browserState.Missing.Count -gt 0) {
        throw "Installazione Playwright incompleta: revisioni ancora mancanti: $($browserState.Missing -join '; ')"
    }
    Write-Host 'Tutte le revisioni Playwright richieste sono presenti.' -ForegroundColor Green
} else {
    Write-Host "Tutte le $($browserState.Expected.Count) revisioni Playwright richieste sono già presenti: download saltato." -ForegroundColor Green
}

if (Test-Command 'code') {
    $extensions = @('openai.chatgpt', 'rust-lang.rust-analyzer', 'slint.slint', 'vadimcn.vscode-lldb', 'ms-vscode.wasm-dwarf-debugging')
    $installedExtensions = @{}
    $installedOutput = @(& code --list-extensions --show-versions 2>$null)
    foreach ($line in $installedOutput) {
        if ("$line" -match '^(?<Id>[^@]+)@(?<Version>.+)$') {
            $installedExtensions[$Matches.Id.ToLowerInvariant()] = $Matches.Version
        }
    }

    $marketplaceVersions = @{}
    try {
        $marketplaceVersions = Get-VSCodeMarketplaceVersions -Extensions $extensions
    } catch {
        Write-Warning "Marketplace VS Code non consultabile: non verranno forzati aggiornamenti delle estensioni già installate. $_"
    }

    foreach ($extension in $extensions) {
        $key = $extension.ToLowerInvariant()
        $installedVersion = $installedExtensions[$key]
        $latestVersion = $marketplaceVersions[$key]
        try {
            if (-not $installedVersion) {
                if ($latestVersion) {
                    Write-Host "==> Installazione $extension@$latestVersion (estensione mancante)" -ForegroundColor Cyan
                    Invoke-Checked 'code' @('--install-extension', "$extension@$latestVersion")
                } else {
                    Write-Host "==> Installazione $extension (versione remota non verificata)" -ForegroundColor Cyan
                    Invoke-Checked 'code' @('--install-extension', $extension)
                }
                continue
            }
            if (-not $latestVersion) {
                Write-Host "$extension $installedVersion già installata; versione Marketplace non verificabile, aggiornamento saltato." -ForegroundColor Yellow
                continue
            }
            $installedComparable = ConvertTo-ComparableExtensionVersion $installedVersion
            $latestComparable = ConvertTo-ComparableExtensionVersion $latestVersion
            if ($null -eq $installedComparable -or $null -eq $latestComparable) {
                Write-Warning "Versione non confrontabile per $extension (installata: $installedVersion; Marketplace: $latestVersion); download saltato."
            } elseif ($installedComparable -ge $latestComparable) {
                Write-Host "$extension $installedVersion è già aggiornata (Marketplace: $latestVersion): download saltato." -ForegroundColor Green
            } else {
                Write-Host "==> Aggiornamento $extension da $installedVersion a $latestVersion" -ForegroundColor Cyan
                Invoke-Checked 'code' @('--install-extension', "$extension@$latestVersion")
            }
        } catch {
            Write-Warning "Aggiornamento/installazione dell'estensione $extension non riuscito: $_"
        }
    }
} else {
    Write-Warning 'Comando code non disponibile: aggiornamento estensioni VS Code saltato.'
}

if (Test-Command 'winget') {
    if (Test-Command 'git') {
        Invoke-WingetUpgrade -PackageId 'Git.Git' -Label 'Git for Windows'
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
Invoke-EnvironmentCheck
$postCheckExit = [int]($script:FailCount -gt 0)
if ($postCheckExit -ne 0) { throw "La verifica finale ha rilevato errori (codice $postCheckExit)." }
Write-Host 'Verifica e aggiornamento ambiente completati.' -ForegroundColor Green
Write-Host 'Gli aggiornamenti generali di Windows restano gestiti da Windows Update.'

Read-Host 'Premi INVIO per chiudere'
) { Write-Ok "Trunk disponibile: $trunkOutput (policy latest)" } else { Write-Warn "Versione Trunk non riconosciuta: '$trunkOutput'." }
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
    
    if ($script:FailCount -gt 0) { return }
}

Write-Host ''
Write-Host '==== Verifica iniziale ambiente (diagnostica, non blocca le correzioni) ====' -ForegroundColor Cyan
Invoke-EnvironmentCheck -BeforeCorrections
$preCheckExit = [int]($script:FailCount -gt 0)
Write-Host "Verifica iniziale terminata (codice: $preCheckExit)." -ForegroundColor Yellow

Write-Host 'Ciao-GUI | aggiornamento componenti Windows' -ForegroundColor Cyan
Write-Host @'
Operazioni previste:
  - aggiornare Rust stable e rustfmt/clippy;
  - garantire il target WebAssembly;
  - installare/aggiornare Trunk alla release stabile più recente;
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
$stableComponents = @(& rustup component list --toolchain stable --installed 2>$null)
foreach ($component in @('rustfmt', 'clippy')) {
    if ($stableComponents -match "^$component-") {
        Write-Host "Componente Rust $component già installato: download saltato." -ForegroundColor Green
    } else {
        Invoke-Checked 'rustup' @('component', 'add', '--toolchain', 'stable', $component)
    }
}
$stableTargets = @(& rustup target list --toolchain stable --installed 2>$null | ForEach-Object { "$_".Trim() })
if ($stableTargets -contains 'wasm32-unknown-unknown') {
    Write-Host 'Target wasm32-unknown-unknown già installato: download saltato.' -ForegroundColor Green
} else {
    Invoke-Checked 'rustup' @('target', 'add', '--toolchain', 'stable', 'wasm32-unknown-unknown')
}
$trunkVersion = $null
if (Test-Command 'trunk') {
    $trunkVersionOutput = (& trunk --version 2>$null | Select-Object -First 1)
    if ($trunkVersionOutput -match '^trunk\s+([0-9]+\.[0-9]+\.[0-9]+)') {
        $trunkVersion = $Matches[1]
    }
}

if ($trunkVersion) {
    Write-Host "Trunk $trunkVersion rilevato; Cargo verificherà la release stabile più recente." -ForegroundColor Cyan
} else {
    Write-Host 'Trunk non installato; installazione dell’ultima release stabile.' -ForegroundColor Cyan
}
Invoke-Checked 'cargo' @('+stable', 'install', '--locked', 'trunk')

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
        if (-not $pythonVersion) {
            & winget install --id Python.Python.3.11 --exact --scope user --accept-source-agreements --accept-package-agreements
            if ($LASTEXITCODE -ne 0) { throw "Installazione Python 3.11 fallita (codice $LASTEXITCODE)." }
        } else {
            Invoke-WingetUpgrade -PackageId 'Python.Python.3.11' -Label 'Python 3.11'
        }
        Write-Host 'Python 3.11 gestito da winget. Aprire un nuovo terminale PowerShell per aggiornare il PATH.' -ForegroundColor Yellow
    } else { Write-Warning 'winget non disponibile: installare Python 3.11 dal sito ufficiale https://www.python.org/downloads/windows/.' }
} else {
    Write-Host "Python $pythonVersion soddisfa il requisito minimo." -ForegroundColor Green
    if (Test-Command 'winget') {
        Invoke-WingetUpgrade -PackageId 'Python.Python.3.11' -Label 'Python 3.11'
    } else { Write-Warning 'winget non disponibile: aggiornamento automatico del pacchetto Python non eseguibile.' }
}

# Playwright e Chromium sono prerequisiti gestiti dalla task, non installazioni manuali.
if (-not (Test-Command 'python')) { throw 'Python non disponibile dopo la fase di installazione: impossibile predisporre Playwright.' }
$pythonVersionOutput = (& python --version 2>&1 | Out-String).Trim()
if ($pythonVersionOutput -notmatch '^Python (\d+)\.(\d+)\.(\d+)') { throw "Versione Python non riconosciuta: $pythonVersionOutput" }
$playwrightPythonVersion = [version]::new([int]$Matches[1], [int]$Matches[2], [int]$Matches[3])
if ($playwrightPythonVersion -lt [version]'3.11.0') { throw "Playwright richiede Python 3.11 o superiore; rilevato $pythonVersionOutput." }
if (-not $env:PLAYWRIGHT_BROWSERS_PATH) { throw "PLAYWRIGHT_BROWSERS_PATH non configurato: impossibile garantire l'installazione Chromium nel profilo utente corretto." }
Write-Host ''
Write-Host ''
Write-Host '==> Verifica/aggiornamento pip tramite confronto versioni pip' -ForegroundColor Cyan
Invoke-Checked 'python' @('-m', 'pip', 'install', '--upgrade', 'pip')
Write-Host ''
Write-Host '==> Verifica/aggiornamento Playwright Python tramite confronto versioni pip' -ForegroundColor Cyan
Invoke-Checked 'python' @('-m', 'pip', 'install', '--upgrade', 'playwright')

Write-Host ''
Write-Host '==> Verifica revisioni Chromium, Headless Shell e componenti ausiliari Playwright' -ForegroundColor Cyan
$browserState = Get-PlaywrightBrowserState
if ($browserState.Missing.Count -gt 0) {
    Write-Host "Revisioni da installare/aggiornare: $($browserState.Missing -join '; ')" -ForegroundColor Yellow
    Invoke-Checked 'python' @('-m', 'playwright', 'install', 'chromium', '--no-remove')
    $browserState = Get-PlaywrightBrowserState
    if ($browserState.Missing.Count -gt 0) {
        throw "Installazione Playwright incompleta: revisioni ancora mancanti: $($browserState.Missing -join '; ')"
    }
    Write-Host 'Tutte le revisioni Playwright richieste sono presenti.' -ForegroundColor Green
} else {
    Write-Host "Tutte le $($browserState.Expected.Count) revisioni Playwright richieste sono già presenti: download saltato." -ForegroundColor Green
}

if (Test-Command 'code') {
    $extensions = @('openai.chatgpt', 'rust-lang.rust-analyzer', 'slint.slint', 'vadimcn.vscode-lldb', 'ms-vscode.wasm-dwarf-debugging')
    $installedExtensions = @{}
    $installedOutput = @(& code --list-extensions --show-versions 2>$null)
    foreach ($line in $installedOutput) {
        if ("$line" -match '^(?<Id>[^@]+)@(?<Version>.+)$') {
            $installedExtensions[$Matches.Id.ToLowerInvariant()] = $Matches.Version
        }
    }

    $marketplaceVersions = @{}
    try {
        $marketplaceVersions = Get-VSCodeMarketplaceVersions -Extensions $extensions
    } catch {
        Write-Warning "Marketplace VS Code non consultabile: non verranno forzati aggiornamenti delle estensioni già installate. $_"
    }

    foreach ($extension in $extensions) {
        $key = $extension.ToLowerInvariant()
        $installedVersion = $installedExtensions[$key]
        $latestVersion = $marketplaceVersions[$key]
        try {
            if (-not $installedVersion) {
                if ($latestVersion) {
                    Write-Host "==> Installazione $extension@$latestVersion (estensione mancante)" -ForegroundColor Cyan
                    Invoke-Checked 'code' @('--install-extension', "$extension@$latestVersion")
                } else {
                    Write-Host "==> Installazione $extension (versione remota non verificata)" -ForegroundColor Cyan
                    Invoke-Checked 'code' @('--install-extension', $extension)
                }
                continue
            }
            if (-not $latestVersion) {
                Write-Host "$extension $installedVersion già installata; versione Marketplace non verificabile, aggiornamento saltato." -ForegroundColor Yellow
                continue
            }
            $installedComparable = ConvertTo-ComparableExtensionVersion $installedVersion
            $latestComparable = ConvertTo-ComparableExtensionVersion $latestVersion
            if ($null -eq $installedComparable -or $null -eq $latestComparable) {
                Write-Warning "Versione non confrontabile per $extension (installata: $installedVersion; Marketplace: $latestVersion); download saltato."
            } elseif ($installedComparable -ge $latestComparable) {
                Write-Host "$extension $installedVersion è già aggiornata (Marketplace: $latestVersion): download saltato." -ForegroundColor Green
            } else {
                Write-Host "==> Aggiornamento $extension da $installedVersion a $latestVersion" -ForegroundColor Cyan
                Invoke-Checked 'code' @('--install-extension', "$extension@$latestVersion")
            }
        } catch {
            Write-Warning "Aggiornamento/installazione dell'estensione $extension non riuscito: $_"
        }
    }
} else {
    Write-Warning 'Comando code non disponibile: aggiornamento estensioni VS Code saltato.'
}

if (Test-Command 'winget') {
    if (Test-Command 'git') {
        Invoke-WingetUpgrade -PackageId 'Git.Git' -Label 'Git for Windows'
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
Invoke-EnvironmentCheck
$postCheckExit = [int]($script:FailCount -gt 0)
if ($postCheckExit -ne 0) { throw "La verifica finale ha rilevato errori (codice $postCheckExit)." }
Write-Host 'Verifica e aggiornamento ambiente completati.' -ForegroundColor Green
Write-Host 'Gli aggiornamenti generali di Windows restano gestiti da Windows Update.'

Read-Host 'Premi INVIO per chiudere'
) { Write-Ok "Trunk disponibile: $trunkOutput (policy latest)" } else { Write-Warn "Versione Trunk non riconosciuta: '$trunkOutput'." }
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
    
    if ($script:FailCount -gt 0) { return }
}

Write-Host ''
Write-Host '==== Verifica iniziale ambiente (diagnostica, non blocca le correzioni) ====' -ForegroundColor Cyan
Invoke-EnvironmentCheck -BeforeCorrections
$preCheckExit = [int]($script:FailCount -gt 0)
Write-Host "Verifica iniziale terminata (codice: $preCheckExit)." -ForegroundColor Yellow

Write-Host 'Ciao-GUI | aggiornamento componenti Windows' -ForegroundColor Cyan
Write-Host @'
Operazioni previste:
  - aggiornare Rust stable e rustfmt/clippy;
  - garantire il target WebAssembly;
  - installare/aggiornare l'ultima release stabile di Trunk;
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
$stableComponents = @(& rustup component list --toolchain stable --installed 2>$null)
foreach ($component in @('rustfmt', 'clippy')) {
    if ($stableComponents -match "^$component-") {
        Write-Host "Componente Rust $component già installato: download saltato." -ForegroundColor Green
    } else {
        Invoke-Checked 'rustup' @('component', 'add', '--toolchain', 'stable', $component)
    }
}
$stableTargets = @(& rustup target list --toolchain stable --installed 2>$null | ForEach-Object { "$_".Trim() })
if ($stableTargets -contains 'wasm32-unknown-unknown') {
    Write-Host 'Target wasm32-unknown-unknown già installato: download saltato.' -ForegroundColor Green
} else {
    Invoke-Checked 'rustup' @('target', 'add', '--toolchain', 'stable', 'wasm32-unknown-unknown')
}
$trunkVersion = $null
if (Test-Command 'trunk') {
    $trunkVersionOutput = (& trunk --version 2>$null | Select-Object -First 1)
    if ($trunkVersionOutput -match '^trunk\s+([0-9]+\.[0-9]+\.[0-9]+)') {
        $trunkVersion = $Matches[1]
    }
}

if ($trunkVersion) {
    Write-Host "Trunk $trunkVersion rilevato; Cargo verificherà la release stabile più recente." -ForegroundColor Cyan
} else {
    Write-Host 'Trunk non installato; installazione dell’ultima release stabile.' -ForegroundColor Cyan
}
Invoke-Checked 'cargo' @('+stable', 'install', '--locked', 'trunk')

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
        if (-not $pythonVersion) {
            & winget install --id Python.Python.3.11 --exact --scope user --accept-source-agreements --accept-package-agreements
            if ($LASTEXITCODE -ne 0) { throw "Installazione Python 3.11 fallita (codice $LASTEXITCODE)." }
        } else {
            Invoke-WingetUpgrade -PackageId 'Python.Python.3.11' -Label 'Python 3.11'
        }
        Write-Host 'Python 3.11 gestito da winget. Aprire un nuovo terminale PowerShell per aggiornare il PATH.' -ForegroundColor Yellow
    } else { Write-Warning 'winget non disponibile: installare Python 3.11 dal sito ufficiale https://www.python.org/downloads/windows/.' }
} else {
    Write-Host "Python $pythonVersion soddisfa il requisito minimo." -ForegroundColor Green
    if (Test-Command 'winget') {
        Invoke-WingetUpgrade -PackageId 'Python.Python.3.11' -Label 'Python 3.11'
    } else { Write-Warning 'winget non disponibile: aggiornamento automatico del pacchetto Python non eseguibile.' }
}

# Playwright e Chromium sono prerequisiti gestiti dalla task, non installazioni manuali.
if (-not (Test-Command 'python')) { throw 'Python non disponibile dopo la fase di installazione: impossibile predisporre Playwright.' }
$pythonVersionOutput = (& python --version 2>&1 | Out-String).Trim()
if ($pythonVersionOutput -notmatch '^Python (\d+)\.(\d+)\.(\d+)') { throw "Versione Python non riconosciuta: $pythonVersionOutput" }
$playwrightPythonVersion = [version]::new([int]$Matches[1], [int]$Matches[2], [int]$Matches[3])
if ($playwrightPythonVersion -lt [version]'3.11.0') { throw "Playwright richiede Python 3.11 o superiore; rilevato $pythonVersionOutput." }
if (-not $env:PLAYWRIGHT_BROWSERS_PATH) { throw "PLAYWRIGHT_BROWSERS_PATH non configurato: impossibile garantire l'installazione Chromium nel profilo utente corretto." }
Write-Host ''
Write-Host ''
Write-Host '==> Verifica/aggiornamento pip tramite confronto versioni pip' -ForegroundColor Cyan
Invoke-Checked 'python' @('-m', 'pip', 'install', '--upgrade', 'pip')
Write-Host ''
Write-Host '==> Verifica/aggiornamento Playwright Python tramite confronto versioni pip' -ForegroundColor Cyan
Invoke-Checked 'python' @('-m', 'pip', 'install', '--upgrade', 'playwright')

Write-Host ''
Write-Host '==> Verifica revisioni Chromium, Headless Shell e componenti ausiliari Playwright' -ForegroundColor Cyan
$browserState = Get-PlaywrightBrowserState
if ($browserState.Missing.Count -gt 0) {
    Write-Host "Revisioni da installare/aggiornare: $($browserState.Missing -join '; ')" -ForegroundColor Yellow
    Invoke-Checked 'python' @('-m', 'playwright', 'install', 'chromium', '--no-remove')
    $browserState = Get-PlaywrightBrowserState
    if ($browserState.Missing.Count -gt 0) {
        throw "Installazione Playwright incompleta: revisioni ancora mancanti: $($browserState.Missing -join '; ')"
    }
    Write-Host 'Tutte le revisioni Playwright richieste sono presenti.' -ForegroundColor Green
} else {
    Write-Host "Tutte le $($browserState.Expected.Count) revisioni Playwright richieste sono già presenti: download saltato." -ForegroundColor Green
}

if (Test-Command 'code') {
    $extensions = @('openai.chatgpt', 'rust-lang.rust-analyzer', 'slint.slint', 'vadimcn.vscode-lldb', 'ms-vscode.wasm-dwarf-debugging')
    $installedExtensions = @{}
    $installedOutput = @(& code --list-extensions --show-versions 2>$null)
    foreach ($line in $installedOutput) {
        if ("$line" -match '^(?<Id>[^@]+)@(?<Version>.+)$') {
            $installedExtensions[$Matches.Id.ToLowerInvariant()] = $Matches.Version
        }
    }

    $marketplaceVersions = @{}
    try {
        $marketplaceVersions = Get-VSCodeMarketplaceVersions -Extensions $extensions
    } catch {
        Write-Warning "Marketplace VS Code non consultabile: non verranno forzati aggiornamenti delle estensioni già installate. $_"
    }

    foreach ($extension in $extensions) {
        $key = $extension.ToLowerInvariant()
        $installedVersion = $installedExtensions[$key]
        $latestVersion = $marketplaceVersions[$key]
        try {
            if (-not $installedVersion) {
                if ($latestVersion) {
                    Write-Host "==> Installazione $extension@$latestVersion (estensione mancante)" -ForegroundColor Cyan
                    Invoke-Checked 'code' @('--install-extension', "$extension@$latestVersion")
                } else {
                    Write-Host "==> Installazione $extension (versione remota non verificata)" -ForegroundColor Cyan
                    Invoke-Checked 'code' @('--install-extension', $extension)
                }
                continue
            }
            if (-not $latestVersion) {
                Write-Host "$extension $installedVersion già installata; versione Marketplace non verificabile, aggiornamento saltato." -ForegroundColor Yellow
                continue
            }
            $installedComparable = ConvertTo-ComparableExtensionVersion $installedVersion
            $latestComparable = ConvertTo-ComparableExtensionVersion $latestVersion
            if ($null -eq $installedComparable -or $null -eq $latestComparable) {
                Write-Warning "Versione non confrontabile per $extension (installata: $installedVersion; Marketplace: $latestVersion); download saltato."
            } elseif ($installedComparable -ge $latestComparable) {
                Write-Host "$extension $installedVersion è già aggiornata (Marketplace: $latestVersion): download saltato." -ForegroundColor Green
            } else {
                Write-Host "==> Aggiornamento $extension da $installedVersion a $latestVersion" -ForegroundColor Cyan
                Invoke-Checked 'code' @('--install-extension', "$extension@$latestVersion")
            }
        } catch {
            Write-Warning "Aggiornamento/installazione dell'estensione $extension non riuscito: $_"
        }
    }
} else {
    Write-Warning 'Comando code non disponibile: aggiornamento estensioni VS Code saltato.'
}

if (Test-Command 'winget') {
    if (Test-Command 'git') {
        Invoke-WingetUpgrade -PackageId 'Git.Git' -Label 'Git for Windows'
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
Invoke-EnvironmentCheck
$postCheckExit = [int]($script:FailCount -gt 0)
if ($postCheckExit -ne 0) { throw "La verifica finale ha rilevato errori (codice $postCheckExit)." }
Write-Host 'Verifica e aggiornamento ambiente completati.' -ForegroundColor Green
Write-Host 'Gli aggiornamenti generali di Windows restano gestiti da Windows Update.'

Read-Host 'Premi INVIO per chiudere'
