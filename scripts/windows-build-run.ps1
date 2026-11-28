# Compila e avvia Ciao-GUI per Windows.
# Eseguire da PowerShell: .\scripts\windows-build-run.ps1

$ErrorActionPreference = "Stop"
if (-not (Get-Command cargo -ErrorAction SilentlyContinue)) {
    throw "Cargo non trovato. Installare Rust per Windows prima di continuare."
}

Write-Host "========== MODALITÀ DI COMPILAZIONE =========="
Write-Host "Usa freccia su/giù per scegliere e Invio per confermare."
$BuildChoices = @("Debug", "Release")
$SelectedBuildChoice = 0
$MenuTop = [Console]::CursorTop
while ($true) {
    [Console]::SetCursorPosition(0, $MenuTop)
    for ($i = 0; $i -lt $BuildChoices.Count; $i++) {
        if ($i -eq $SelectedBuildChoice) {
            $line = "> " + $BuildChoices[$i]
        } else {
            $line = "  " + $BuildChoices[$i]
        }
        [Console]::WriteLine(("{0,-24}" -f $line))
    }

    $key = [Console]::ReadKey($true)
    switch ($key.Key) {
        "UpArrow"   { $SelectedBuildChoice = 0 }
        "DownArrow" { $SelectedBuildChoice = 1 }
        "Enter"     { break }
    }
    if ($key.Key -eq "Enter") { break }
}
$BuildMode = if ($SelectedBuildChoice -eq 0) { "debug" } else { "release" }
Write-Host "Modalità selezionata: $BuildMode"
$RepoDir = Split-Path -Parent $PSScriptRoot
$WorkDir = Join-Path $env:USERPROFILE "source\windows\Ciao-GUI"
if ([string]::IsNullOrWhiteSpace($env:CARGO_TARGET_DIR)) {
    $env:CARGO_TARGET_DIR = $WorkDir
}
New-Item -ItemType Directory -Path $env:CARGO_TARGET_DIR -Force | Out-Null

Write-Host "========== CIAO-GUI WINDOWS DESKTOP =========="
Write-Host "Repository: $RepoDir"
Write-Host "Modalità:   $BuildMode"
Write-Host "Artefatti:  $env:CARGO_TARGET_DIR"
Push-Location $RepoDir
try {
    if ($BuildMode -eq "release") {
        cargo run --release -p ciao-gui-native
    } else {
        cargo run -p ciao-gui-native
    }
    if ($LASTEXITCODE -ne 0) {
        throw "Compilazione o avvio di Ciao-GUI non riusciti (exit code $LASTEXITCODE)."
    }
}
finally {
    Pop-Location
}
