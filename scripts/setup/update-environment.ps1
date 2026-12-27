#requires -Version 5.1
param([switch]$Elevated, [string]$PlaywrightBrowsersPath, [Alias('c')][string]$ConfigPath)

$ErrorActionPreference = 'Stop'

# Playwright deve usare la directory browser dell'utente che avvia la task,
# anche quando il resto della procedura viene eseguito con privilegi elevati.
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
            if ($PSBoundParameters.ContainsKey('ConfigPath')) { $arguments += ' -ConfigPath "' + $ConfigPath + '"' }
            Start-Process -FilePath $wt.Source -Verb RunAs -WorkingDirectory (Get-Location).Path -ArgumentList $arguments
            exit 0
        }

        # Ripiego: se Windows Terminal non è disponibile, usa PowerShell elevato.
        $hostExe = (Get-Process -Id $PID).Path
        $arguments = '-NoProfile -ExecutionPolicy Bypass -File "' + $PSCommandPath + '" -Elevated -PlaywrightBrowsersPath "' + $PlaywrightBrowsersPath + '"'
        if ($PSBoundParameters.ContainsKey('ConfigPath')) { $arguments += ' -ConfigPath "' + $ConfigPath + '"' }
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


function Invoke-ConfiguredCommand([string]$Command, [string]$Label) {
    $parts = @($Command -split '\s+')
    if ($parts.Count -lt 2 -or $parts[0] -ne 'python') {
        throw "Comando configurato non supportato per ${Label}: $Command"
    }
    $arguments = @($parts | Select-Object -Skip 1)
    Invoke-Checked $parts[0] $arguments
}

function Get-PlaywrightBrowserState {
    if (-not $script:PlaywrightConfig.verify_installed_revisions) {
        return [pscustomobject]@{ Expected = @(); Missing = @() }
    }
    if ($script:PlaywrightConfig.verify_commands.Count -lt 2) {
        throw 'La configurazione Playwright richiede due comandi di verifica.'
    }
    $planParts = @($script:PlaywrightConfig.verify_commands[0] -split '\s+')
    if ($planParts[0] -ne 'python') { throw 'Comando Playwright dry-run non supportato.' }
    $planArgs = @($planParts | Select-Object -Skip 1)
    $planOutput = @(& $planParts[0] @planArgs 2>&1 | ForEach-Object { "$_" })
    $planExit = $LASTEXITCODE
    if ($planExit -ne 0) { throw "Playwright dry-run non riuscito (codice $planExit)." }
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
    $listParts = @($script:PlaywrightConfig.verify_commands[1] -split '\s+')
    if ($listParts[0] -ne 'python') { throw 'Comando Playwright install-list non supportato.' }
    $listArgs = @($listParts | Select-Object -Skip 1)
    $listOutput = @(& $listParts[0] @listArgs 2>&1 | ForEach-Object { "$_" })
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


# Bootstrap Python: PowerShell legge soltanto i dati minimi necessari a installare
# il runtime mancante. La configurazione completa passa poi dal lettore comune.
$RepoDir = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
if (-not $ConfigPath) { $ConfigPath = Join-Path $RepoDir 'project.json' }
elseif (-not [IO.Path]::IsPathRooted($ConfigPath)) { $ConfigPath = Join-Path $RepoDir $ConfigPath }
if (-not (Test-Path -LiteralPath $ConfigPath -PathType Leaf)) { throw "Configurazione progetto non trovata: $ConfigPath" }
try {
    $BootstrapDocument = Get-Content -LiteralPath $ConfigPath -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($BootstrapDocument.schema_version -ne 2) { throw 'schema_version deve essere 2.' }
    $BootstrapPython = $BootstrapDocument.execution.environment.platform.windows.targets.common.modules.python
    if (-not $BootstrapPython -or $BootstrapPython.package_manager -ne 'winget' -or
        -not $BootstrapPython.package_id -or -not $BootstrapPython.minimum_version -or
        -not $BootstrapPython.install_scope) {
        throw 'Configurazione bootstrap Python Windows incompleta.'
    }
} catch {
    throw "Configurazione bootstrap Windows non valida: $_"
}
$BootstrapMinimumPython = [version]$BootstrapPython.minimum_version
$DetectedPython = $null
if (Test-Command 'python') {
    $pythonOutput = (& python --version 2>&1 | Out-String).Trim()
    if ($pythonOutput -match '^Python (\d+)\.(\d+)\.(\d+)') {
        $DetectedPython = [version]::new([int]$Matches[1], [int]$Matches[2], [int]$Matches[3])
    }
}
if (-not $DetectedPython) {
    if (-not (Test-Command 'winget')) {
        throw "Python $($BootstrapPython.minimum_version) richiesto ma winget non è disponibile per installare $($BootstrapPython.package_id)."
    }
    Invoke-Checked 'winget' @('install', '--id', $BootstrapPython.package_id, '--exact', '--scope', $BootstrapPython.install_scope, '--accept-source-agreements', '--accept-package-agreements')
} elseif ($BootstrapPython.update -and (Test-Command 'winget')) {
    Invoke-WingetUpgrade -PackageId $BootstrapPython.package_id -Label "Python $($BootstrapPython.minimum_version)"
} elseif ($DetectedPython -lt $BootstrapMinimumPython) {
    throw "Python $($BootstrapPython.minimum_version) richiesto ma winget non è disponibile per aggiornarlo."
}
if (-not (Test-Command 'python')) {
    throw 'Python è stato installato/aggiornato, ma non è ancora disponibile nel PATH. Riaprire il terminale e rilanciare la procedura.'
}
$bootstrapVersionOutput = (& python --version 2>&1 | Out-String).Trim()
if ($bootstrapVersionOutput -notmatch '^Python (\d+)\.(\d+)\.(\d+)') { throw "Versione Python non riconosciuta dopo il bootstrap: $bootstrapVersionOutput" }
$bootstrapDetectedVersion = [version]::new([int]$Matches[1], [int]$Matches[2], [int]$Matches[3])
if ($bootstrapDetectedVersion -lt $BootstrapMinimumPython) {
    throw "Python $bootstrapVersionOutput è inferiore al minimo configurato $($BootstrapPython.minimum_version). Verificare winget/PATH e rilanciare."
}
$ConfigReader = Join-Path $PSScriptRoot 'read-environment-config.py'
$readerArguments = @($ConfigReader)
if ($PSBoundParameters.ContainsKey('ConfigPath')) { $readerArguments += @('-c', $ConfigPath) }
$configJson = & python @readerArguments
if ($LASTEXITCODE -ne 0) { throw 'Il lettore comune ha rifiutato la configurazione ambiente Windows.' }
try { $script:WindowsConfig = $configJson | ConvertFrom-Json }
catch { throw "Output JSON del lettore comune non valido: $_" }
$script:WindowsPlatform = $script:WindowsConfig.platform
$script:WindowsShared = $script:WindowsConfig.shared
$script:RustConfig = $script:WindowsPlatform.targets.common.modules.rust
$script:PythonConfig = $script:WindowsPlatform.targets.common.modules.python
$script:RequirementsConfig = $script:WindowsPlatform.targets.common.modules.requirements
$script:GitConfig = $script:WindowsPlatform.targets.common.modules.git
$script:VSCodeConfig = $script:WindowsPlatform.targets.common.modules.vscode
$script:VisualStudioConfig = $script:WindowsPlatform.targets.desktop.modules.visual_studio
$script:TrunkConfig = $script:WindowsPlatform.targets.web.modules.trunk
$script:PlaywrightConfig = $script:WindowsPlatform.targets.web.modules.playwright
if ([version]$PSVersionTable.PSVersion -lt [version]$script:RequirementsConfig.powershell_minimum_version) {
    throw "PowerShell $($script:RequirementsConfig.powershell_minimum_version) o superiore richiesto."
}
if ($script:RequirementsConfig.repository_root_required) {
    $rootPrefix = & git -C $RepoDir rev-parse --show-prefix 2>$null
    if ($LASTEXITCODE -ne 0 -or $rootPrefix) { throw "La procedura deve essere avviata dalla root Git: $RepoDir" }
}
foreach ($requiredFile in $script:RequirementsConfig.required_files) {
    if (-not (Test-Path -LiteralPath (Join-Path $RepoDir $requiredFile) -PathType Leaf)) {
        throw "File richiesto dalla configurazione non trovato: $requiredFile"
    }
}
if (-not $script:WindowsPlatform.enabled -or -not $script:PlaywrightConfig.enabled) {
    throw "La configurazione Windows/Web risulta disabilitata: l’updater Windows richiede entrambi i target."
}
if (-not $env:PLAYWRIGHT_BROWSERS_PATH) {
    $browserPath = [string]$script:PlaywrightConfig.browser_path
    $browserPath = $browserPath.Replace('%LOCALAPPDATA%', $env:LOCALAPPDATA)
    $env:PLAYWRIGHT_BROWSERS_PATH = [Environment]::ExpandEnvironmentVariables($browserPath)
}
if ($PlaywrightBrowsersPath) { $env:PLAYWRIGHT_BROWSERS_PATH = $PlaywrightBrowsersPath }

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
    foreach ($requiredFile in $script:RequirementsConfig.required_files) {
        if (Test-Path -LiteralPath (Join-Path $RepoDir $requiredFile) -PathType Leaf) {
            Write-Ok "File richiesto presente: $requiredFile"
        } else {
            Write-Fail "File richiesto mancante: $requiredFile"
        }
    }
    
    Write-Host "Ciao-GUI | controllo ambiente | $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss K')"
    Write-Host "Repository: $RepoDir"
    
    
    Write-Section 'Python per gli script di test'
    if (Test-Command 'python') {
        $pythonOutput = (& python --version 2>&1 | Out-String).Trim()
        if ($pythonOutput -match '^Python (\d+)\.(\d+)\.(\d+)') {
            $pythonVersion = [version]::new([int]$Matches[1], [int]$Matches[2], [int]$Matches[3])
            if ($pythonVersion -ge [version]$script:PythonConfig.minimum_version) {
                Write-Ok "$pythonOutput (richiesto Python $($script:PythonConfig.minimum_version) o superiore)"
            } else {
                $script:PythonNeedsUpdate = $true
                Write-Warn "${pythonOutput}: richiesto Python $($script:PythonConfig.minimum_version) o superiore."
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
        $playwrightVersion = (& python -c "import sys; from importlib.metadata import version; print(version(sys.argv[1]))" $script:PlaywrightConfig.package 2>$null | Select-Object -Last 1)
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
            if (Test-VersionAtLeast $rustVersion $script:RustConfig.minimum_version) { Write-Ok "rustc $rustVersion (MSRV $($script:RustConfig.minimum_version))" } else { Write-Fail "rustc $rustVersion e inferiore alla MSRV $($script:RustConfig.minimum_version)." }
        } else { Write-Warn "Versione rustc non riconosciuta: $rustOutput" }
        Write-Host ((& cargo --version 2>&1 | Out-String).Trim())
        $active = (& rustup show active-toolchain 2>$null | Out-String).Trim()
        if ($active -match [regex]::Escape($script:RustConfig.toolchain)) { Write-Ok "Toolchain attiva: $active" } else { Write-Warn "Toolchain attiva non conforme ($($script:RustConfig.toolchain)): $active" }
        Write-Host 'Aggiornamenti Rust disponibili (rustup check):'
        & rustup check
        $components = & rustup component list --installed 2>$null
        foreach ($component in $script:RustConfig.update.components) {
            if ($components -match "^$component-") { Write-Ok "$component installato" } else { Write-Warn "$component mancante." }
        }
        $targets = Get-RustTargets
        foreach ($rustTarget in $script:RustConfig.update.targets) {
            if ($targets -contains $rustTarget) { Write-Ok "Target $rustTarget installato" } else { Write-Warn "Target $rustTarget mancante." }
        }
        $cargoValidation = @($script:RequirementsConfig.cargo_validation_command -split '\s+')
        if ($cargoValidation[0] -ne 'cargo') { throw "Comando di validazione Cargo non supportato: $($script:RequirementsConfig.cargo_validation_command)" }
        $cargoArguments = @($cargoValidation | Select-Object -Skip 1)
        Push-Location $RepoDir
        & $cargoValidation[0] @cargoArguments *> $null
        $metadataExit = $LASTEXITCODE
        Pop-Location
        if ($metadataExit -eq 0) { Write-Ok 'Workspace Cargo coerente con la configurazione' } else { Write-Fail 'Comando di validazione Cargo configurato non riuscito.' }
    }
    
    if (Test-Command 'trunk') {
        $trunkOutput = (& trunk --version 2>&1 | Out-String).Trim()
        if ($trunkOutput -match '^trunk\s+([0-9.]+)
    Write-Section 'Visual Studio, MSVC e Windows SDK'
    $programFilesX86 = [Environment]::GetEnvironmentVariable('ProgramFiles(x86)')
    $vswhere = Join-Path $programFilesX86 'Microsoft Visual Studio\Installer\vswhere.exe'
    $vsInstall = $null
    if (Test-Path -LiteralPath $vswhere) {
        $vswhereArguments = @('-latest', '-products', '*', '-requires') + @($script:VisualStudioConfig.required_components) + @('-property', 'installationPath')
        $vsInstall = (& $vswhere @vswhereArguments 2>$null | Select-Object -First 1)
    }
    if ($vsInstall) {
        $vcTools = Join-Path $vsInstall 'VC\Tools\MSVC'
        $sdkPath = [Environment]::ExpandEnvironmentVariables([string]$script:VisualStudioConfig.windows_sdk.verification_path)
        $sdkInclude = $sdkPath.Replace('/', '\')
        if (Test-Path -LiteralPath $vcTools -PathType Container) { Write-Ok "MSVC C++ presente: $vcTools" } else { Write-Fail 'Visual Studio individuato ma MSVC C++ non presente.' }
        if (Test-Path -LiteralPath $sdkInclude -PathType Container) { Write-Ok "Windows SDK presente: $sdkInclude" } elseif ($script:VisualStudioConfig.windows_sdk.required) { Write-Warn "Windows SDK richiesto ma non rilevato: $sdkInclude" } else { Write-Host "Windows SDK non richiesto: $sdkInclude" -ForegroundColor DarkGray }
    } else { Write-Fail 'Visual Studio Build Tools con componente VC.Tools.x86.x64 non trovato.' }
    if ((Test-Command 'cl.exe') -and (Test-Command 'link.exe')) {
        Write-Ok 'cl.exe e link.exe disponibili nel PATH'
    } else {
        Write-Warn 'cl.exe/link.exe assenti dal PATH corrente: aprire VS Code da Developer PowerShell for VS.'
    }
    
    Write-Section 'Git, VS Code e aggiornamenti software'
    if (Test-Command 'winget') {
        Write-Host 'Inventario Git e Visual Studio tramite winget (sola lettura):'
        & winget list --id $script:GitConfig.package_id --exact
        & winget list --id $script:VisualStudioConfig.product_id --exact
    } else { Write-Warn 'winget non disponibile: inventario Git/Visual Studio saltato.' }
    if (Test-Command 'code') {
        $extensions = & code --list-extensions 2>$null
        foreach ($extension in @($script:WindowsShared.vscode_extensions)) {
            if ($extensions -contains $extension) { Write-Ok "Estensione VS Code $extension" } else { Write-Warn "Estensione mancante: $extension" }
        }
    } else { Write-Warn 'CLI code non disponibile: controllo estensioni VS Code saltato.' }
    
    Write-Host ''
    Write-Host '==== Riepilogo ===='
    Write-Host "OK: $($script:PassCount) | Avvisi: $($script:WarnCount) | Errori: $($script:FailCount)"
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
  - installare/aggiornare le estensioni VS Code configurate, se la CLI code è disponibile;
  - aggiornare Git tramite winget, se disponibile;
  - aggiornare Visual Studio Build Tools con il Visual Studio Installer.

Non verranno eseguiti Windows Update, SFC /scannow, DISM /RestoreHealth, pulizie o rimozioni.
'@
Write-Host ''
Write-Host '==> Aggiornamento rustup' -ForegroundColor Cyan
foreach ($rustCommand in $script:RustConfig.update.commands) {
    $parts = @($rustCommand -split '\s+')
    if ($parts.Count -lt 2 -or $parts[0] -ne 'rustup') { throw "Comando Rust configurato non supportato: $rustCommand" }
    & $parts[0] @($parts[1..($parts.Count - 1)])
    if ($LASTEXITCODE -ne 0) {
        if ($rustCommand -eq 'rustup self update') { Write-Warning 'rustup è gestito da un package manager esterno o non può auto-aggiornarsi.' }
        else { throw "Comando Rust configurato fallito: $rustCommand (codice $LASTEXITCODE)." }
    }
}
$stableComponents = @(& rustup component list --toolchain $($script:RustConfig.toolchain) --installed 2>$null)
foreach ($component in @($script:RustConfig.update.components)) {
    if ($stableComponents -match "^$component-") {
        Write-Host "Componente Rust $component già installato: download saltato." -ForegroundColor Green
    } else {
        Invoke-Checked 'rustup' @('component', 'add', '--toolchain', $script:RustConfig.toolchain, $component)
    }
}
$stableTargets = @(& rustup target list --toolchain $($script:RustConfig.toolchain) --installed 2>$null | ForEach-Object { "$_".Trim() })
foreach ($rustTarget in $script:RustConfig.update.targets) {
    if ($stableTargets -contains $rustTarget) {
        Write-Host "Target $rustTarget già installato: download saltato." -ForegroundColor Green
    } else {
        Invoke-Checked 'rustup' @('target', 'add', '--toolchain', $script:RustConfig.toolchain, $rustTarget)
    }
}
$trunkVersion = $null
if (Test-Command 'trunk') {
    $trunkVersionOutput = (& trunk --version 2>$null | Select-Object -First 1)
    if ($trunkVersionOutput -match '^trunk\s+([0-9]+\.[0-9]+\.[0-9]+)') {
        $trunkVersion = $Matches[1]
    }
}

if ($trunkVersion) {
    Write-Host "Trunk $trunkVersion rilevato; policy configurata: $($script:TrunkConfig.version)." -ForegroundColor Cyan
} else {
    Write-Host "Trunk non installato; installazione secondo la policy $($script:TrunkConfig.version)." -ForegroundColor Cyan
}
$trunkCommand = @($script:TrunkConfig.install.command -split '\s+'); if ($trunkCommand.Count -lt 2 -or $trunkCommand[0] -ne 'cargo') { throw 'Comando Trunk configurato non supportato.' }; Invoke-Checked $trunkCommand[0] @($trunkCommand[1..($trunkCommand.Count - 1)])

# Playwright e Chromium sono prerequisiti gestiti dalla task, non installazioni manuali.
if (-not (Test-Command 'python')) { throw 'Python non disponibile dopo la fase di installazione: impossibile predisporre Playwright.' }
$pythonVersionOutput = (& python --version 2>&1 | Out-String).Trim()
if ($pythonVersionOutput -notmatch '^Python (\d+)\.(\d+)\.(\d+)') { throw "Versione Python non riconosciuta: $pythonVersionOutput" }
$playwrightPythonVersion = [version]::new([int]$Matches[1], [int]$Matches[2], [int]$Matches[3])
if ($playwrightPythonVersion -lt [version]$script:PlaywrightConfig.python_minimum_version) { throw "Playwright richiede Python $($script:PlaywrightConfig.python_minimum_version) o superiore; rilevato $pythonVersionOutput." }
if (-not $env:PLAYWRIGHT_BROWSERS_PATH) { throw "PLAYWRIGHT_BROWSERS_PATH non configurato: impossibile garantire l'installazione Chromium nel profilo utente corretto." }
Write-Host ''
Write-Host ''
Write-Host '==> Verifica/aggiornamento pip tramite confronto versioni pip' -ForegroundColor Cyan
foreach ($updateCommand in $script:PlaywrightConfig.update_commands) {
    Invoke-ConfiguredCommand -Command $updateCommand -Label 'Playwright/Python packages'
}

Write-Host ''
Write-Host "==> Verifica componenti browser Playwright: $($script:PlaywrightConfig.browser_components -join ', ')" -ForegroundColor Cyan
$browserState = Get-PlaywrightBrowserState
if ($browserState.Missing.Count -gt 0) {
    Write-Host "Revisioni da installare/aggiornare: $($browserState.Missing -join '; ')" -ForegroundColor Yellow
    $playwrightInstall = @($script:PlaywrightConfig.install_command -split '\s+'); if ($playwrightInstall[0] -ne 'python') { throw 'Comando Playwright configurato non supportato.' }; Invoke-ConfiguredCommand -Command $script:PlaywrightConfig.install_command -Label 'Playwright browser install'
    $browserState = Get-PlaywrightBrowserState
    if ($browserState.Missing.Count -gt 0) {
        throw "Installazione Playwright incompleta: revisioni ancora mancanti: $($browserState.Missing -join '; ')"
    }
    Write-Host 'Tutte le revisioni Playwright richieste sono presenti.' -ForegroundColor Green
} else {
    Write-Host "Tutte le $($browserState.Expected.Count) revisioni Playwright richieste sono già presenti: download saltato." -ForegroundColor Green
}

if (Test-Command 'code') {
    $extensions = @($script:WindowsShared.vscode_extensions)
    $installedExtensions = @{}
    $installedOutput = @(& code --list-extensions --show-versions 2>$null)
    foreach ($line in $installedOutput) {
        if ("$line" -match '^(?<Id>[^@]+)@(?<Version>.+)$') {
            $installedExtensions[$Matches.Id.ToLowerInvariant()] = $Matches.Version
        }
    }

    $marketplaceVersions = @{}
    try {
        if ($script:VSCodeConfig.compare_marketplace_versions) {
            $marketplaceVersions = Get-VSCodeMarketplaceVersions -Extensions $extensions
        }
    } catch {
        Write-Warning "Marketplace VS Code non consultabile: non verranno forzati aggiornamenti delle estensioni già installate. $_"
    }

    foreach ($extension in $extensions) {
        $key = $extension.ToLowerInvariant()
        $installedVersion = $installedExtensions[$key]
        $latestVersion = $marketplaceVersions[$key]
        try {
            if (-not $installedVersion) {
                if (-not $script:VSCodeConfig.install_missing) { continue }
                if ($latestVersion) {
                    Write-Host "==> Installazione $extension@$latestVersion (estensione mancante)" -ForegroundColor Cyan
                    Invoke-Checked 'code' @('--install-extension', "$extension@$latestVersion")
                } else {
                    Write-Host "==> Installazione $extension (versione remota non verificata)" -ForegroundColor Cyan
                    Invoke-Checked 'code' @('--install-extension', $extension)
                }
                continue
            }
            if (-not $script:VSCodeConfig.update_outdated -or -not $latestVersion) {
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
    if (Test-Command 'git' -and $script:GitConfig.update) {
        Invoke-WingetUpgrade -PackageId $script:GitConfig.package_id -Label 'Git for Windows'
    } elseif ($script:GitConfig.install_if_missing) {
        Invoke-Checked 'winget' @('install', '--id', $script:GitConfig.package_id, '--exact', '--accept-source-agreements', '--accept-package-agreements')
    }
} else {
    Write-Warning 'winget non disponibile: installare/aggiornare Git for Windows dal sito ufficiale.'
}

$programFilesX86 = [Environment]::GetEnvironmentVariable('ProgramFiles(x86)')
$vswhere = Join-Path $programFilesX86 'Microsoft Visual Studio\Installer\vswhere.exe'
$installer = Join-Path $programFilesX86 'Microsoft Visual Studio\Installer\setup.exe'
if ($script:VisualStudioConfig.update_existing_instances -and (Test-Path -LiteralPath $vswhere) -and (Test-Path -LiteralPath $installer)) {
    $vswhereArguments = @('-all', '-products', '*', '-requires') + @($script:VisualStudioConfig.required_components) + @('-property', 'installationPath')
    $instances = @(& $vswhere @vswhereArguments 2>$null | Where-Object { $_ -and (Test-Path -LiteralPath $_) })
    if ($instances.Count -gt 0) {
        foreach ($instance in $instances) {
                Write-Host ''
                Write-Host "==> Aggiornamento Visual Studio: $instance" -ForegroundColor Cyan
                $arguments = @($script:VisualStudioConfig.update_arguments[0], '--installPath', ('"' + $instance + '"')) + @($script:VisualStudioConfig.update_arguments | Select-Object -Skip 1)
                $process = Start-Process -FilePath $installer -ArgumentList $arguments -Wait -PassThru
                if ($process.ExitCode -notin @(0, 3010)) { throw "Visual Studio Installer codice $($process.ExitCode) per $instance." }
                if ($process.ExitCode -eq 3010) { Write-Warning "Visual Studio aggiornato: Windows richiede un riavvio per completare l'aggiornamento." }
        }
    } else {
        Write-Warning "Nessuna istanza Visual Studio con MSVC rilevata: installare il workload richiesto tramite $($script:VisualStudioConfig.installer)."
    }
} else {
    Write-Warning "Visual Studio Installer/vswhere non trovato: aggiornare MSVC/Windows SDK tramite $($script:VisualStudioConfig.installer)."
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
 -and (Test-VersionAtLeast $Matches[1] $script:TrunkConfig.minimum_version)) {
            Write-Ok "Trunk disponibile: $trunkOutput (minimo $($script:TrunkConfig.minimum_version), policy $($script:TrunkConfig.version))"
        } else {
            Write-Warn "Versione Trunk non riconosciuta o inferiore a $($script:TrunkConfig.minimum_version): '$trunkOutput'."
        }
    } else { Write-Warn 'Trunk non installato (richiesto per Web).' }
    Write-Section 'Visual Studio, MSVC e Windows SDK'
    $programFilesX86 = [Environment]::GetEnvironmentVariable('ProgramFiles(x86)')
    $vswhere = Join-Path $programFilesX86 'Microsoft Visual Studio\Installer\vswhere.exe'
    $vsInstall = $null
    if (Test-Path -LiteralPath $vswhere) {
        $vswhereArguments = @('-latest', '-products', '*', '-requires') + @($script:VisualStudioConfig.required_components) + @('-property', 'installationPath')
        $vsInstall = (& $vswhere @vswhereArguments 2>$null | Select-Object -First 1)
    }
    if ($vsInstall) {
        $vcTools = Join-Path $vsInstall 'VC\Tools\MSVC'
        $sdkPath = [Environment]::ExpandEnvironmentVariables([string]$script:VisualStudioConfig.windows_sdk.verification_path)
        $sdkInclude = $sdkPath.Replace('/', '\')
        if (Test-Path -LiteralPath $vcTools -PathType Container) { Write-Ok "MSVC C++ presente: $vcTools" } else { Write-Fail 'Visual Studio individuato ma MSVC C++ non presente.' }
        if (Test-Path -LiteralPath $sdkInclude -PathType Container) { Write-Ok "Windows SDK presente: $sdkInclude" } elseif ($script:VisualStudioConfig.windows_sdk.required) { Write-Warn "Windows SDK richiesto ma non rilevato: $sdkInclude" } else { Write-Host "Windows SDK non richiesto: $sdkInclude" -ForegroundColor DarkGray }
    } else { Write-Fail 'Visual Studio Build Tools con componente VC.Tools.x86.x64 non trovato.' }
    if ((Test-Command 'cl.exe') -and (Test-Command 'link.exe')) {
        Write-Ok 'cl.exe e link.exe disponibili nel PATH'
    } else {
        Write-Warn 'cl.exe/link.exe assenti dal PATH corrente: aprire VS Code da Developer PowerShell for VS.'
    }
    
    Write-Section 'Git, VS Code e aggiornamenti software'
    if (Test-Command 'winget') {
        Write-Host 'Inventario Git e Visual Studio tramite winget (sola lettura):'
        & winget list --id $script:GitConfig.package_id --exact
        & winget list --id $script:VisualStudioConfig.product_id --exact
    } else { Write-Warn 'winget non disponibile: inventario Git/Visual Studio saltato.' }
    if (Test-Command 'code') {
        $extensions = & code --list-extensions 2>$null
        foreach ($extension in @($script:WindowsShared.vscode_extensions)) {
            if ($extensions -contains $extension) { Write-Ok "Estensione VS Code $extension" } else { Write-Warn "Estensione mancante: $extension" }
        }
    } else { Write-Warn 'CLI code non disponibile: controllo estensioni VS Code saltato.' }
    
    Write-Host ''
    Write-Host '==== Riepilogo ===='
    Write-Host "OK: $($script:PassCount) | Avvisi: $($script:WarnCount) | Errori: $($script:FailCount)"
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
  - installare/aggiornare le estensioni VS Code configurate, se la CLI code è disponibile;
  - aggiornare Git tramite winget, se disponibile;
  - aggiornare Visual Studio Build Tools con il Visual Studio Installer.

Non verranno eseguiti Windows Update, SFC /scannow, DISM /RestoreHealth, pulizie o rimozioni.
'@
Write-Host ''
Write-Host '==> Aggiornamento rustup' -ForegroundColor Cyan
foreach ($rustCommand in $script:RustConfig.update.commands) {
    $parts = @($rustCommand -split '\s+')
    if ($parts.Count -lt 2 -or $parts[0] -ne 'rustup') { throw "Comando Rust configurato non supportato: $rustCommand" }
    & $parts[0] @($parts[1..($parts.Count - 1)])
    if ($LASTEXITCODE -ne 0) {
        if ($rustCommand -eq 'rustup self update') { Write-Warning 'rustup è gestito da un package manager esterno o non può auto-aggiornarsi.' }
        else { throw "Comando Rust configurato fallito: $rustCommand (codice $LASTEXITCODE)." }
    }
}
$stableComponents = @(& rustup component list --toolchain $($script:RustConfig.toolchain) --installed 2>$null)
foreach ($component in @($script:RustConfig.update.components)) {
    if ($stableComponents -match "^$component-") {
        Write-Host "Componente Rust $component già installato: download saltato." -ForegroundColor Green
    } else {
        Invoke-Checked 'rustup' @('component', 'add', '--toolchain', $script:RustConfig.toolchain, $component)
    }
}
$stableTargets = @(& rustup target list --toolchain $($script:RustConfig.toolchain) --installed 2>$null | ForEach-Object { "$_".Trim() })
foreach ($rustTarget in $script:RustConfig.update.targets) {
    if ($stableTargets -contains $rustTarget) {
        Write-Host "Target $rustTarget già installato: download saltato." -ForegroundColor Green
    } else {
        Invoke-Checked 'rustup' @('target', 'add', '--toolchain', $script:RustConfig.toolchain, $rustTarget)
    }
}
$trunkVersion = $null
if (Test-Command 'trunk') {
    $trunkVersionOutput = (& trunk --version 2>$null | Select-Object -First 1)
    if ($trunkVersionOutput -match '^trunk\s+([0-9]+\.[0-9]+\.[0-9]+)') {
        $trunkVersion = $Matches[1]
    }
}

if ($trunkVersion) {
    Write-Host "Trunk $trunkVersion rilevato; policy configurata: $($script:TrunkConfig.version)." -ForegroundColor Cyan
} else {
    Write-Host "Trunk non installato; installazione secondo la policy $($script:TrunkConfig.version)." -ForegroundColor Cyan
}
$trunkCommand = @($script:TrunkConfig.install.command -split '\s+'); if ($trunkCommand.Count -lt 2 -or $trunkCommand[0] -ne 'cargo') { throw 'Comando Trunk configurato non supportato.' }; Invoke-Checked $trunkCommand[0] @($trunkCommand[1..($trunkCommand.Count - 1)])

# Playwright e Chromium sono prerequisiti gestiti dalla task, non installazioni manuali.
if (-not (Test-Command 'python')) { throw 'Python non disponibile dopo la fase di installazione: impossibile predisporre Playwright.' }
$pythonVersionOutput = (& python --version 2>&1 | Out-String).Trim()
if ($pythonVersionOutput -notmatch '^Python (\d+)\.(\d+)\.(\d+)') { throw "Versione Python non riconosciuta: $pythonVersionOutput" }
$playwrightPythonVersion = [version]::new([int]$Matches[1], [int]$Matches[2], [int]$Matches[3])
if ($playwrightPythonVersion -lt [version]$script:PlaywrightConfig.python_minimum_version) { throw "Playwright richiede Python $($script:PlaywrightConfig.python_minimum_version) o superiore; rilevato $pythonVersionOutput." }
if (-not $env:PLAYWRIGHT_BROWSERS_PATH) { throw "PLAYWRIGHT_BROWSERS_PATH non configurato: impossibile garantire l'installazione Chromium nel profilo utente corretto." }
Write-Host ''
Write-Host ''
Write-Host '==> Verifica/aggiornamento pip tramite confronto versioni pip' -ForegroundColor Cyan
foreach ($updateCommand in $script:PlaywrightConfig.update_commands) {
    Invoke-ConfiguredCommand -Command $updateCommand -Label 'Playwright/Python packages'
}

Write-Host ''
Write-Host "==> Verifica componenti browser Playwright: $($script:PlaywrightConfig.browser_components -join ', ')" -ForegroundColor Cyan
$browserState = Get-PlaywrightBrowserState
if ($browserState.Missing.Count -gt 0) {
    Write-Host "Revisioni da installare/aggiornare: $($browserState.Missing -join '; ')" -ForegroundColor Yellow
    $playwrightInstall = @($script:PlaywrightConfig.install_command -split '\s+'); if ($playwrightInstall[0] -ne 'python') { throw 'Comando Playwright configurato non supportato.' }; Invoke-ConfiguredCommand -Command $script:PlaywrightConfig.install_command -Label 'Playwright browser install'
    $browserState = Get-PlaywrightBrowserState
    if ($browserState.Missing.Count -gt 0) {
        throw "Installazione Playwright incompleta: revisioni ancora mancanti: $($browserState.Missing -join '; ')"
    }
    Write-Host 'Tutte le revisioni Playwright richieste sono presenti.' -ForegroundColor Green
} else {
    Write-Host "Tutte le $($browserState.Expected.Count) revisioni Playwright richieste sono già presenti: download saltato." -ForegroundColor Green
}

if (Test-Command 'code') {
    $extensions = @($script:WindowsShared.vscode_extensions)
    $installedExtensions = @{}
    $installedOutput = @(& code --list-extensions --show-versions 2>$null)
    foreach ($line in $installedOutput) {
        if ("$line" -match '^(?<Id>[^@]+)@(?<Version>.+)$') {
            $installedExtensions[$Matches.Id.ToLowerInvariant()] = $Matches.Version
        }
    }

    $marketplaceVersions = @{}
    try {
        if ($script:VSCodeConfig.compare_marketplace_versions) {
            $marketplaceVersions = Get-VSCodeMarketplaceVersions -Extensions $extensions
        }
    } catch {
        Write-Warning "Marketplace VS Code non consultabile: non verranno forzati aggiornamenti delle estensioni già installate. $_"
    }

    foreach ($extension in $extensions) {
        $key = $extension.ToLowerInvariant()
        $installedVersion = $installedExtensions[$key]
        $latestVersion = $marketplaceVersions[$key]
        try {
            if (-not $installedVersion) {
                if (-not $script:VSCodeConfig.install_missing) { continue }
                if ($latestVersion) {
                    Write-Host "==> Installazione $extension@$latestVersion (estensione mancante)" -ForegroundColor Cyan
                    Invoke-Checked 'code' @('--install-extension', "$extension@$latestVersion")
                } else {
                    Write-Host "==> Installazione $extension (versione remota non verificata)" -ForegroundColor Cyan
                    Invoke-Checked 'code' @('--install-extension', $extension)
                }
                continue
            }
            if (-not $script:VSCodeConfig.update_outdated -or -not $latestVersion) {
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
    if (Test-Command 'git' -and $script:GitConfig.update) {
        Invoke-WingetUpgrade -PackageId $script:GitConfig.package_id -Label 'Git for Windows'
    } elseif ($script:GitConfig.install_if_missing) {
        Invoke-Checked 'winget' @('install', '--id', $script:GitConfig.package_id, '--exact', '--accept-source-agreements', '--accept-package-agreements')
    }
} else {
    Write-Warning 'winget non disponibile: installare/aggiornare Git for Windows dal sito ufficiale.'
}

$programFilesX86 = [Environment]::GetEnvironmentVariable('ProgramFiles(x86)')
$vswhere = Join-Path $programFilesX86 'Microsoft Visual Studio\Installer\vswhere.exe'
$installer = Join-Path $programFilesX86 'Microsoft Visual Studio\Installer\setup.exe'
if ($script:VisualStudioConfig.update_existing_instances -and (Test-Path -LiteralPath $vswhere) -and (Test-Path -LiteralPath $installer)) {
    $vswhereArguments = @('-all', '-products', '*', '-requires') + @($script:VisualStudioConfig.required_components) + @('-property', 'installationPath')
    $instances = @(& $vswhere @vswhereArguments 2>$null | Where-Object { $_ -and (Test-Path -LiteralPath $_) })
    if ($instances.Count -gt 0) {
        foreach ($instance in $instances) {
                Write-Host ''
                Write-Host "==> Aggiornamento Visual Studio: $instance" -ForegroundColor Cyan
                $arguments = @($script:VisualStudioConfig.update_arguments[0], '--installPath', ('"' + $instance + '"')) + @($script:VisualStudioConfig.update_arguments | Select-Object -Skip 1)
                $process = Start-Process -FilePath $installer -ArgumentList $arguments -Wait -PassThru
                if ($process.ExitCode -notin @(0, 3010)) { throw "Visual Studio Installer codice $($process.ExitCode) per $instance." }
                if ($process.ExitCode -eq 3010) { Write-Warning "Visual Studio aggiornato: Windows richiede un riavvio per completare l'aggiornamento." }
        }
    } else {
        Write-Warning "Nessuna istanza Visual Studio con MSVC rilevata: installare il workload richiesto tramite $($script:VisualStudioConfig.installer)."
    }
} else {
    Write-Warning "Visual Studio Installer/vswhere non trovato: aggiornare MSVC/Windows SDK tramite $($script:VisualStudioConfig.installer)."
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
