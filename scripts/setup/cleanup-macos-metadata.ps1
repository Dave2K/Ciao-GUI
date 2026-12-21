#requires -Version 5.1
# Rimuove esclusivamente i metadati AppleDouble/Finder dal repository.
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
if ((Split-Path -Leaf $RepoDir) -ne 'Ciao-GUI') {
  throw "Root repository inattesa: $RepoDir"
}
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
  throw 'Git non trovato nel PATH.'
}
& git -C $RepoDir rev-parse --show-toplevel *> $null
if ($LASTEXITCODE -ne 0) { throw "La cartella non appartiene a un repository Git: $RepoDir" }

$removed = 0
Get-ChildItem -LiteralPath $RepoDir -Force -Recurse -File |
  Where-Object {
    (@($_.FullName.Substring($RepoDir.Length) -split '[\\/]') -notcontains '.git') -and
    ($_.Name -like '._*' -or $_.Name -eq '.DS_Store') -and
    (($_.Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0)
  } |
  ForEach-Object {
    $relative = $_.FullName.Substring($RepoDir.Length).TrimStart([IO.Path]::DirectorySeparatorChar)
    Remove-Item -LiteralPath $_.FullName -Force
    Write-Host "Rimosso: $relative"
    $removed++
  }

Write-Host "Pulizia metadati macOS completata: $removed file rimossi."
$StartupTimer.Stop()
Write-Host ("[CIAO-GUI STARTUP] Durata [Pulizia metadati macOS]: {0:N0} ms" -f $StartupTimer.Elapsed.TotalMilliseconds)
Write-Host "[CIAO-GUI STARTUP] STEP 1/2 COMPLETATO" -ForegroundColor Green
