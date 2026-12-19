#requires -Version 5.1
# Predispone le directory locali di build senza compilare, avviare o cancellare file.
$ErrorActionPreference = 'Stop'
function Ensure-Directory([string]$Path) {
  if (Test-Path -LiteralPath $Path) {
    $item = Get-Item -LiteralPath $Path -Force
    if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw "Collegamento simbolico o reparse point non previsto: $Path" }
    if (-not $item.PSIsContainer) { throw "Il percorso non è una directory: $Path" }
    return
  }
  New-Item -ItemType Directory -Path $Path | Out-Null
}
$RepoDir = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
if ((Split-Path -Leaf $RepoDir) -ne 'Ciao-GUI') { throw "Root repository inattesa: $RepoDir" }
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw 'Git non trovato nel PATH.' }
$prefix = & git -C $RepoDir rev-parse --show-prefix 2>$null
if ($LASTEXITCODE -ne 0 -or -not [string]::IsNullOrWhiteSpace(($prefix -join '').Trim())) { throw "La cartella non coincide con la root Git: $RepoDir" }
if (-not (Test-Path (Join-Path $RepoDir 'Cargo.toml') -PathType Leaf) -or -not (Test-Path (Join-Path $RepoDir 'Cargo.lock') -PathType Leaf)) { throw 'Cargo.toml o Cargo.lock non trovato.' }
$BuildRoot = Join-Path $RepoDir 'build'
Ensure-Directory $BuildRoot
# Prima prepara logs, cache e artifacts; il target Cargo viene creato per ultimo.
$RelativeDirectories = @('logs/linux/native','logs/windows/native','logs/macos/native','logs/linux/web','logs/windows/web','logs/macos/web','logs/android','logs/ios','cache/android/tools/gradle','cache/android/downloads','cache/android/gradle/user-home','cache/android/gradle/project-cache','cache/android/signing','cache/ios/xcode/DerivedData','cache/ios/staging','artifacts/linux/web/dist','artifacts/windows/web/dist','artifacts/macos/web/dist','artifacts/macos/native/app','artifacts/android/gradle/build','artifacts/android/jniLibs','artifacts/ios/xcode/project','artifacts/ios/archive','artifacts/ios/ipa','target','target/debug','target/release','target/rust-analyzer')
foreach ($relative in $RelativeDirectories) {
  $current = $BuildRoot
  foreach ($part in ($relative -split '/')) { $current = Join-Path $current $part; Ensure-Directory $current }
}
Write-Host ''
Write-Host 'Struttura build pronta.'
Write-Host "Repository: $RepoDir"
Write-Host "Target Cargo: $(Join-Path $BuildRoot 'target')"
Write-Host "Log: $(Join-Path $BuildRoot 'logs')"
Write-Host "Cache: $(Join-Path $BuildRoot 'cache')"
Write-Host "Artefatti: $(Join-Path $BuildRoot 'artifacts')"
Write-Host 'Solo directory predisposte: nessuna build, nessun run, nessun file rimosso o spostato.'
