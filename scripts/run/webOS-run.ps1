#requires -Version 5.1
param(
    [ValidateSet('Release', 'Debug')]
    [string]$Profile = 'Release'
)
$ErrorActionPreference = 'Stop'

if ($env:OS -ne 'Windows_NT') { throw 'Questo script va eseguito su Windows.' }

$RepoDir = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
if ((Split-Path -Leaf $RepoDir) -ne 'Ciao-GUI') { throw "Root repository inattesa: $RepoDir" }
$WebDir = Join-Path $RepoDir 'sources/apps/web'
$BuildRoot = Join-Path $RepoDir 'build'
$CargoTargetDir = Join-Path $BuildRoot 'windows/web/cargo'
$TrunkBuildDist = Join-Path $BuildRoot 'windows/web/artifacts/dist'
$BackendExecutable = Join-Path $CargoTargetDir 'debug/ciao-gui-web-server.exe'
$BackendLogDir = Join-Path $BuildRoot 'windows/web/logs/debug'
$BackendStdoutLog = Join-Path $BackendLogDir 'google-drive-server.stdout.log'
$BackendStderrLog = Join-Path $BackendLogDir 'google-drive-server.stderr.log'
$BackendUrl = 'http://127.0.0.1:8081'
$BackendProcess = $null
$StartedBackend = $false
$TrunkExitCode = 0

foreach ($Path in @($CargoTargetDir, $TrunkBuildDist)) {
    if (-not (Test-Path -LiteralPath $Path -PathType Container)) {
        throw 'Directory Web assenti. Esegui prima: pwsh.exe -NoProfile -File scripts/setup/setup-build.ps1'
    }
}
if (-not (Test-Path -LiteralPath (Join-Path $RepoDir 'Cargo.lock') -PathType Leaf)) { throw 'Cargo.lock non trovato.' }

$env:CARGO_TARGET_DIR = $CargoTargetDir
$env:TRUNK_BUILD_DIST = $TrunkBuildDist
$ProfileLogDir = Join-Path $BuildRoot ("windows/web/logs/" + $Profile.ToLowerInvariant())
New-Item -ItemType Directory -Force -Path $ProfileLogDir | Out-Null
$env:CIAO_GUI_LOG_DIR = $ProfileLogDir
$TrunkLog = Join-Path $ProfileLogDir 'trunk.log'
$BackendLogDir = Join-Path $BuildRoot 'windows/web/logs/debug'
New-Item -ItemType Directory -Force -Path $BackendLogDir | Out-Null

foreach ($Command in @('cargo', 'rustup', 'trunk')) {
    if (-not (Get-Command $Command -ErrorAction SilentlyContinue)) { throw "Comando '$Command' non trovato." }
}
$TrunkVersionOutput = (& trunk --version | Out-String).Trim()
if ($LASTEXITCODE -ne 0 -or $TrunkVersionOutput -notmatch '^trunk\s+\d+\.\d+\.\d+$InstalledTargets = & rustup target list --installed
if ($LASTEXITCODE -ne 0 -or $InstalledTargets -notcontains 'wasm32-unknown-unknown') {
    throw 'Target WASM mancante. Installa con: rustup target add wasm32-unknown-unknown'
}

function Test-GoogleDriveBackend {
    try {
        $Response = Invoke-WebRequest -UseBasicParsing -Uri "$BackendUrl/api/health" -TimeoutSec 2
        return ($Response.StatusCode -eq 200)
    }
    catch {
        return $false
    }
}

function Show-GoogleDriveBackendLogs {
    foreach ($LogPath in @($BackendStdoutLog, $BackendStderrLog)) {
        if (Test-Path -LiteralPath $LogPath -PathType Leaf) {
            Write-Host ""
            Write-Host "Log: $LogPath" -ForegroundColor Yellow
            Get-Content -LiteralPath $LogPath
        }
    }
}

try {
    if (Test-GoogleDriveBackend) {
        Write-Host "Backend Google Drive gia' attivo su $BackendUrl"
    }
    else {
        Set-Location $RepoDir
        Write-Host 'Compilazione backend Google Drive locale per Windows...'
        & cargo build --locked --package ciao-gui-web-server
        if ($LASTEXITCODE -ne 0) {
            throw "Compilazione backend Google Drive fallita (codice $LASTEXITCODE)."
        }
        if (-not (Test-Path -LiteralPath $BackendExecutable -PathType Leaf)) {
            throw "Backend compilato ma eseguibile non trovato: $BackendExecutable"
        }

        foreach ($LogPath in @($BackendStdoutLog, $BackendStderrLog)) {
            if (Test-Path -LiteralPath $LogPath -PathType Leaf) {
                Remove-Item -LiteralPath $LogPath -Force
            }
        }

        Write-Host "Avvio backend Google Drive su $BackendUrl..."
        $BackendProcess = Start-Process -FilePath $BackendExecutable -WorkingDirectory $RepoDir -WindowStyle Hidden -PassThru -RedirectStandardOutput $BackendStdoutLog -RedirectStandardError $BackendStderrLog
        $StartedBackend = $true

        $BackendReady = $false
        $StartupDeadline = [DateTime]::UtcNow.AddSeconds(12)
        do {
            if (Test-GoogleDriveBackend) {
                $BackendReady = $true
                break
            }
            $BackendProcess.Refresh()
            if ($BackendProcess.HasExited) {
                break
            }
            Start-Sleep -Milliseconds 200
        } while ([DateTime]::UtcNow -lt $StartupDeadline)

        if (-not $BackendReady) {
            Show-GoogleDriveBackendLogs
            throw "Backend Google Drive non disponibile su $BackendUrl. Controlla i log indicati sopra."
        }

        Write-Host "Backend Google Drive avviato su $BackendUrl"
        Write-Host "Log backend: $BackendStdoutLog"
        Write-Host "Log errori: $BackendStderrLog"
    }

    Set-Location $WebDir
    if ($Profile -eq 'Debug') {
        Write-Host 'Avvio Web Debug su http://127.0.0.1:8080'
        $TrunkArguments = @('--config', 'Trunk.debug.toml', 'serve')
    }
    else {
        Write-Host 'Avvio Web Release su http://127.0.0.1:8080'
        $TrunkArguments = @('--config', 'Trunk.toml', 'serve', '--release')
    }

    # Windows PowerShell 5.1 converte stderr dei processi nativi in ErrorRecord.
    # Con ErrorActionPreference=Stop, un normale messaggio di Trunk puo' interrompere
    # la pipeline 2>&1 | Tee-Object. Mantieni Continue solo durante questa pipeline:
    # gli errori reali vengono poi rilevati dal codice di uscita del processo nativo.
    $PreviousErrorActionPreference = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        & trunk @TrunkArguments 2>&1 | Tee-Object -FilePath $TrunkLog
        $TrunkExitCode = $LASTEXITCODE
    }
    finally {
        $ErrorActionPreference = $PreviousErrorActionPreference
    }
}
finally {
    if ($StartedBackend -and $null -ne $BackendProcess) {
        $BackendProcess.Refresh()
        if (-not $BackendProcess.HasExited) {
            Write-Host 'Arresto del backend Google Drive avviato da questo script...'
            Stop-Process -Id $BackendProcess.Id -Force -ErrorAction SilentlyContinue
        }
    }
}

if ($TrunkExitCode -ne 0) { exit $TrunkExitCode }
) {
    throw "Output di trunk --version non riconosciuto: $TrunkVersionOutput"
}
$InstalledTargets = & rustup target list --installed
if ($LASTEXITCODE -ne 0 -or $InstalledTargets -notcontains 'wasm32-unknown-unknown') {
    throw 'Target WASM mancante. Installa con: rustup target add wasm32-unknown-unknown'
}

function Test-GoogleDriveBackend {
    try {
        $Response = Invoke-WebRequest -UseBasicParsing -Uri "$BackendUrl/api/health" -TimeoutSec 2
        return ($Response.StatusCode -eq 200)
    }
    catch {
        return $false
    }
}

function Show-GoogleDriveBackendLogs {
    foreach ($LogPath in @($BackendStdoutLog, $BackendStderrLog)) {
        if (Test-Path -LiteralPath $LogPath -PathType Leaf) {
            Write-Host ""
            Write-Host "Log: $LogPath" -ForegroundColor Yellow
            Get-Content -LiteralPath $LogPath
        }
    }
}

try {
    if (Test-GoogleDriveBackend) {
        Write-Host "Backend Google Drive gia' attivo su $BackendUrl"
    }
    else {
        Set-Location $RepoDir
        Write-Host 'Compilazione backend Google Drive locale per Windows...'
        & cargo build --locked --package ciao-gui-web-server
        if ($LASTEXITCODE -ne 0) {
            throw "Compilazione backend Google Drive fallita (codice $LASTEXITCODE)."
        }
        if (-not (Test-Path -LiteralPath $BackendExecutable -PathType Leaf)) {
            throw "Backend compilato ma eseguibile non trovato: $BackendExecutable"
        }

        foreach ($LogPath in @($BackendStdoutLog, $BackendStderrLog)) {
            if (Test-Path -LiteralPath $LogPath -PathType Leaf) {
                Remove-Item -LiteralPath $LogPath -Force
            }
        }

        Write-Host "Avvio backend Google Drive su $BackendUrl..."
        $BackendProcess = Start-Process -FilePath $BackendExecutable -WorkingDirectory $RepoDir -WindowStyle Hidden -PassThru -RedirectStandardOutput $BackendStdoutLog -RedirectStandardError $BackendStderrLog
        $StartedBackend = $true

        $BackendReady = $false
        $StartupDeadline = [DateTime]::UtcNow.AddSeconds(12)
        do {
            if (Test-GoogleDriveBackend) {
                $BackendReady = $true
                break
            }
            $BackendProcess.Refresh()
            if ($BackendProcess.HasExited) {
                break
            }
            Start-Sleep -Milliseconds 200
        } while ([DateTime]::UtcNow -lt $StartupDeadline)

        if (-not $BackendReady) {
            Show-GoogleDriveBackendLogs
            throw "Backend Google Drive non disponibile su $BackendUrl. Controlla i log indicati sopra."
        }

        Write-Host "Backend Google Drive avviato su $BackendUrl"
        Write-Host "Log backend: $BackendStdoutLog"
        Write-Host "Log errori: $BackendStderrLog"
    }

    Set-Location $WebDir
    if ($Profile -eq 'Debug') {
        Write-Host 'Avvio Web Debug su http://127.0.0.1:8080'
        $TrunkArguments = @('--config', 'Trunk.debug.toml', 'serve')
    }
    else {
        Write-Host 'Avvio Web Release su http://127.0.0.1:8080'
        $TrunkArguments = @('--config', 'Trunk.toml', 'serve', '--release')
    }

    # Windows PowerShell 5.1 converte stderr dei processi nativi in ErrorRecord.
    # Con ErrorActionPreference=Stop, un normale messaggio di Trunk puo' interrompere
    # la pipeline 2>&1 | Tee-Object. Mantieni Continue solo durante questa pipeline:
    # gli errori reali vengono poi rilevati dal codice di uscita del processo nativo.
    $PreviousErrorActionPreference = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        & trunk @TrunkArguments 2>&1 | Tee-Object -FilePath $TrunkLog
        $TrunkExitCode = $LASTEXITCODE
    }
    finally {
        $ErrorActionPreference = $PreviousErrorActionPreference
    }
}
finally {
    if ($StartedBackend -and $null -ne $BackendProcess) {
        $BackendProcess.Refresh()
        if (-not $BackendProcess.HasExited) {
            Write-Host 'Arresto del backend Google Drive avviato da questo script...'
            Stop-Process -Id $BackendProcess.Id -Force -ErrorAction SilentlyContinue
        }
    }
}

if ($TrunkExitCode -ne 0) { exit $TrunkExitCode }
