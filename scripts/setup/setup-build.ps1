#requires -Version 5.1
# Predispone le directory locali di build senza compilare, avviare o cancellare file.
$ErrorActionPreference = 'Stop'
$StartupTimer = [Diagnostics.Stopwatch]::StartNew()
Write-Host ''
Write-Host '========================================='
Write-Host ' CIAO-GUI WORKSPACE STARTUP | STEP 2/2'
Write-Host ' VS CODE folderOpen -> setup-build script'
Write-Host '========================================='
trap {
  $StartupTimer.Stop()
  Write-Host ("[CIAO-GUI STARTUP] Durata [Preparazione directory build]: {0:N0} ms (fallito)" -f $StartupTimer.Elapsed.TotalMilliseconds)
  Write-Host '[CIAO-GUI STARTUP] STEP 2/2 FALLITO' -ForegroundColor Red
  throw
}
function Ensure-Directory([string]$Path) {
  if (Test-Path -LiteralPath $Path) {
    $item = Get-Item -LiteralPath $Path -Force
    if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw "Collegamento simbolico o reparse point non previsto: $Path" }
    if (-not $item.PSIsContainer) { throw "Il percorso non è una directory: $Path" }
    return
  }
  New-Item -ItemType Directory -Path $Path | Out-Null
}
$RepoDir = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
if ((Split-Path -Leaf $RepoDir) -ne 'Ciao-GUI') { throw "Root repository inattesa: $RepoDir" }
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw 'Git non trovato nel PATH.' }
$prefix = & git -C $RepoDir rev-parse --show-prefix 2>$null
if ($LASTEXITCODE -ne 0 -or -not [string]::IsNullOrWhiteSpace(($prefix -join '').Trim())) { throw "La cartella non coincide con la root Git: $RepoDir" }
if (-not (Test-Path (Join-Path $RepoDir 'Cargo.toml') -PathType Leaf) -or -not (Test-Path (Join-Path $RepoDir 'Cargo.lock') -PathType Leaf)) { throw 'Cargo.toml o Cargo.lock non trovato.' }
$BuildRoot = Join-Path $RepoDir 'build'
Ensure-Directory $BuildRoot
# Predispone tutte le directory per piattaforma, componente e profilo.
$RelativeDirectories = @('linux/native/cargo/debug','linux/native/cargo/release','linux/native/cargo/rust-analyzer','linux/native/logs/debug','linux/native/logs/release','linux/native/artifacts','linux/native/cache','linux/native/temp','linux/web/cargo/debug','linux/web/cargo/release','linux/web/logs/debug','linux/web/logs/release','linux/web/artifacts/dist','linux/web/cache','linux/web/temp','macos/native/cargo/debug','macos/native/cargo/release','macos/native/cargo/rust-analyzer','macos/native/logs/debug','macos/native/logs/release','macos/native/artifacts/app','macos/native/cache','macos/native/temp','macos/web/cargo/debug','macos/web/cargo/release','macos/web/logs/debug','macos/web/logs/release','macos/web/artifacts/dist','macos/web/cache','macos/web/temp','windows/native/cargo/debug','windows/native/cargo/release','windows/native/cargo/rust-analyzer','windows/native/logs/debug','windows/native/logs/release','windows/native/artifacts','windows/native/cache','windows/native/temp','windows/web/cargo/debug','windows/web/cargo/release','windows/web/logs/debug','windows/web/logs/release','windows/web/artifacts/dist','windows/web/cache','windows/web/temp','android/cargo/debug','android/cargo/release','android/logs/debug','android/logs/release','android/artifacts/apk','android/artifacts/aab','android/artifacts/jniLibs','android/gradle/build','android/cache/tools/gradle','android/cache/downloads','android/cache/gradle/user-home','android/cache/gradle/project-cache','android/cache/signing','android/temp','ios/cargo/debug','ios/cargo/release','ios/logs/debug','ios/logs/release','ios/artifacts/app','ios/artifacts/archive','ios/artifacts/ipa','ios/xcode/project','ios/xcode/DerivedData','ios/cache','ios/temp')
foreach ($relative in $RelativeDirectories) {
  $current = $BuildRoot
  foreach ($part in ($relative -split '/')) { $current = Join-Path $current $part; Ensure-Directory $current }
}
Write-Host ''
Write-Host 'Struttura build pronta.'
Write-Host "Repository: $RepoDir"
Write-Host 'Piattaforme: linux, macos, windows, android, ios'
Write-Host 'Native e Web sono separati per host; Android e iOS hanno output Cargo, log, cache e artefatti indipendenti.'
Write-Host 'Solo directory predisposte: nessuna build eseguita e nessun file rimosso o spostato.'
$StartupTimer.Stop()
Write-Host ("[CIAO-GUI STARTUP] Durata [Preparazione directory build]: {0:N0} ms" -f $StartupTimer.Elapsed.TotalMilliseconds)
Write-Host '[CIAO-GUI STARTUP] STEP 2/2 COMPLETATO' -ForegroundColor Green
Write-Host ' CIAO-GUI WORKSPACE STARTUP COMPLETATO' -ForegroundColor Green
