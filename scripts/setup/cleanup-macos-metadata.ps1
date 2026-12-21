#requires -Version 5.1
param(
  [Parameter(Position = 0)]
  [string]$Path
)

# Rimuove esclusivamente i metadati AppleDouble/Finder.
$ErrorActionPreference = 'Stop'
$StartupTimer = [Diagnostics.Stopwatch]::StartNew()
Write-Host ''
Write-Host '========================================='
Write-Host ' CIAO-GUI WORKSPACE STARTUP | STEP 1/2'
Write-Host ' VS CODE folderOpen -> cleanup script'
Write-Host '========================================='
trap {
  $StartupTimer.Stop()
  Write-Host ("[CIAO-GUI STARTUP] Durata [Pulizia metadati macOS]: {0:N0} ms (fallito)" -f $StartupTimer.Elapsed.TotalMilliseconds)
  Write-Host '[CIAO-GUI STARTUP] STEP 1/2 FALLITO' -ForegroundColor Red
  throw
}

$RepoDir = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
if ([string]::IsNullOrWhiteSpace($Path)) {
  # Senza -Path, il comportamento resta quello originale: pulisce Ciao-GUI.
  $TargetDir = $RepoDir
  if ((Split-Path -Leaf $RepoDir) -ne 'Ciao-GUI') {
    throw "Root repository inattesa: $RepoDir"
  }
  if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    throw 'Git non trovato nel PATH.'
  }
  & git -C $RepoDir rev-parse --show-toplevel *> $null
  if ($LASTEXITCODE -ne 0) { throw "La cartella non appartiene a un repository Git: $RepoDir" }
} else {
  if (-not (Test-Path -LiteralPath $Path -PathType Container)) {
    throw "La directory indicata non esiste o non è una cartella: $Path"
  }
  $TargetDir = (Resolve-Path -LiteralPath $Path).Path
}

Write-Host "Directory da pulire: $TargetDir"
$removed = 0
Get-ChildItem -LiteralPath $TargetDir -Force -Recurse -File |
  Where-Object {
    (@($_.FullName.Substring($TargetDir.Length) -split '[\\/]') -notcontains '.git') -and
    ($_.Name -like '._*' -or $_.Name -eq '.DS_Store') -and
    (($_.Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0)
  } |
  ForEach-Object {
    $relative = $_.FullName.Substring($TargetDir.Length).TrimStart([IO.Path]::DirectorySeparatorChar, [IO.Path]::AltDirectorySeparatorChar)
    Remove-Item -LiteralPath $_.FullName -Force
    Write-Host "Rimosso: $relative"
    $removed++
  }

Write-Host "Pulizia metadati macOS completata: $removed file rimossi."
$StartupTimer.Stop()
Write-Host ("[CIAO-GUI STARTUP] Durata [Pulizia metadati macOS]: {0:N0} ms" -f $StartupTimer.Elapsed.TotalMilliseconds)
Write-Host "[CIAO-GUI STARTUP] STEP 1/2 COMPLETATO" -ForegroundColor Green
