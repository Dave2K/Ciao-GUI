#requires -Version 5.1
# Crea la struttura esterna degli artefatti Ciao-GUI senza cancellare o spostare file.
$ErrorActionPreference = 'Stop'

function Ensure-Directory([string]$Path) {
    if (Test-Path -LiteralPath $Path) {
        $item = Get-Item -LiteralPath $Path -Force
        if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
            throw "Collegamento simbolico o reparse point non previsto: $Path"
        }
        if (-not $item.PSIsContainer) { throw "Il percorso esiste ma non è una directory: $Path" }
        return
    }
    New-Item -ItemType Directory -Path $Path | Out-Null
}

$RepoDir = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
if ((Split-Path -Leaf $RepoDir) -ne 'Ciao-GUI') { throw "La root del repository deve chiamarsi Ciao-GUI: $RepoDir" }
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw 'Git non trovato nel PATH.' }

# Verifica che la directory dello script sia la root Git senza confrontare
# il percorso PowerShell con quello restituito da Git: su drive di rete mappati
# Git può restituire il percorso UNC invece della lettera dell'unità.
$GitPrefixOutput = & git -C $RepoDir rev-parse --show-prefix 2>$null
if ($LASTEXITCODE -ne 0) { throw "La cartella non appartiene a un repository Git: $RepoDir" }
if (-not [string]::IsNullOrWhiteSpace(($GitPrefixOutput -join '').Trim())) {
    throw "La cartella degli script non coincide con la root Git: $RepoDir"
}

if (-not (Test-Path -LiteralPath (Join-Path $RepoDir 'Cargo.toml') -PathType Leaf) -or
    -not (Test-Path -LiteralPath (Join-Path $RepoDir 'Cargo.lock') -PathType Leaf)) {
    throw 'Cargo.toml o Cargo.lock non trovato nella root del repository.'
}

$BuildContainer = Join-Path $RepoDir 'build'
Ensure-Directory $BuildContainer
$BuildRoot = Join-Path $BuildContainer 'Ciao-GUI-build'
Ensure-Directory $BuildRoot

$RelativeDirectories = @(
    'linux/native/cargo',
    'linux/native/cargo/debug',
    'linux/native/cargo/release',
    'linux/native/cargo/rust-analyzer',
    'linux/native/logs',
    'linux/web/cargo',
    'linux/web/cargo/debug',
    'linux/web/cargo/release',
    'linux/web/dist',
    'linux/web/logs',
    'windows/native/cargo',
    'windows/native/cargo/debug',
    'windows/native/cargo/release',
    'windows/native/cargo/rust-analyzer',
    'windows/native/logs',
    'windows/web/cargo',
    'windows/web/cargo/debug',
    'windows/web/cargo/release',
    'windows/web/dist',
    'windows/web/logs',
    'macos/native/cargo',
    'macos/native/cargo/debug',
    'macos/native/cargo/release',
    'macos/native/cargo/rust-analyzer',
    'macos/native/app',
    'macos/native/logs',
    'macos/web/cargo',
    'macos/web/cargo/debug',
    'macos/web/cargo/release',
    'macos/web/dist',
    'macos/web/logs',
    'android/cargo',
    'android/cargo/debug',
    'android/cargo/release',
    'android/logs',
    'android/signing',
    'android/gradle/user-home',
    'android/gradle/project-cache',
    'android/gradle/build',
    'android/jniLibs',
    'android/tools/gradle',
    'android/downloads',
    'ios/cargo',
    'ios/cargo/debug',
    'ios/cargo/release',
    'ios/logs',
    'ios/staging',
    'ios/archive',
    'ios/ipa',
    'ios/xcode/project',
    'ios/xcode/DerivedData'
)

foreach ($RelativePath in $RelativeDirectories) {
    $CurrentPath = $BuildRoot
    foreach ($Part in ($RelativePath -split '/')) {
        $CurrentPath = Join-Path $CurrentPath $Part
        Ensure-Directory $CurrentPath
    }
}

# Verifica preventiva: ogni root Cargo deve contenere entrambi i profili.
$CargoProfileDirectories = @(
    'linux/native/cargo',
    'linux/web/cargo',
    'windows/native/cargo',
    'windows/web/cargo',
    'macos/native/cargo',
    'macos/web/cargo',
    'android/cargo',
    'ios/cargo'
)
foreach ($CargoRelativePath in $CargoProfileDirectories) {
    foreach ($Profile in @('debug', 'release')) {
        $ProfilePath = Join-Path (Join-Path $BuildRoot $CargoRelativePath) $Profile
        if (-not (Test-Path -LiteralPath $ProfilePath -PathType Container)) {
            throw "Directory Cargo mancante: $ProfilePath"
        }
    }
}

# rust-analyzer dispone di una cache dedicata dentro la directory Cargo Native di ciascun host.
$RustAnalyzerDirectories = @(
    'linux/native/cargo/rust-analyzer',
    'windows/native/cargo/rust-analyzer',
    'macos/native/cargo/rust-analyzer'
)
foreach ($RelativePath in $RustAnalyzerDirectories) {
    $AnalyzerPath = Join-Path $BuildRoot $RelativePath
    if (-not (Test-Path -LiteralPath $AnalyzerPath -PathType Container)) {
        throw "Directory rust-analyzer mancante: $AnalyzerPath"
    }
}

Write-Host ''
Write-Host 'Struttura Ciao-GUI-build pronta.'
Write-Host "Repository: $RepoDir"
Write-Host "Directory artefatti: $BuildRoot"
Write-Host "Cargo Native: $(Join-Path $BuildRoot 'windows/native/cargo')"
Write-Host "Cargo Web: $(Join-Path $BuildRoot 'windows/web/cargo')"
Write-Host "Log Windows: $(Join-Path $BuildRoot 'windows/native/logs')"
Write-Host "iOS archive: $(Join-Path $BuildRoot 'ios/archive')"
Write-Host "iOS IPA: $(Join-Path $BuildRoot 'ios/ipa')"
Write-Host ''
Write-Host 'Nessun file esistente è stato eliminato, spostato o sovrascritto.'
Write-Host 'Eventuali vecchie directory non presenti in questo schema restano intatte ma non sono più usate dai nuovi script.'
