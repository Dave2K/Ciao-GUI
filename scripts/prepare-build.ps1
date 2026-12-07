#requires -Version 7.6
# Crea le cartelle di appoggio. Non serve eseguirlo prima delle build:
# Cargo usa già .cargo/config.toml e lo script di avvio imposta il target-dir Windows.
$ErrorActionPreference = 'Stop'

$RepoDir = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$ProjectName = Split-Path -Leaf $RepoDir
$RepoParent = Split-Path -Parent $RepoDir
$BuildRoot = Join-Path $RepoParent "$ProjectName-build"

foreach ($RelativePath in @(
    'cargo',
    'linux/desktop',
    'macos/desktop',
    'windows/desktop',
    'web',
    'android',
    'ios/cargo',
    'ios/xcode'
)) {
    New-Item -ItemType Directory -Path (Join-Path $BuildRoot $RelativePath) -Force | Out-Null
}

if (-not [string]::IsNullOrWhiteSpace($env:CARGO_TARGET_DIR)) {
    New-Item -ItemType Directory -Path $env:CARGO_TARGET_DIR -Force | Out-Null
}

Write-Host "Cartelle di build pronte in: $BuildRoot"
Write-Host "Cargo diretto (destinazione predefinita): $(Join-Path $BuildRoot 'cargo')"
Write-Host "Desktop Windows: $(Join-Path $BuildRoot 'windows/desktop')"
Write-Host "Web: $(Join-Path $BuildRoot 'web')"
Write-Host "Android: $(Join-Path $BuildRoot 'android')"
Write-Host "iOS Cargo: $(Join-Path $BuildRoot 'ios/cargo')"
Write-Host "iOS Xcode: $(Join-Path $BuildRoot 'ios/xcode')"
