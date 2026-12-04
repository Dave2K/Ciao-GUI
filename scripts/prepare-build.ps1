#requires -Version 7.6
# Prepara le directory di build condivise e la configurazione Cargo locale.
$ErrorActionPreference = 'Stop'

$RepoDir = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$ProjectName = Split-Path -Leaf $RepoDir
$RepoParent = Split-Path -Parent $RepoDir
$BuildRoot = Join-Path $RepoParent "$ProjectName-build"
$BuildDir = if ([string]::IsNullOrWhiteSpace($env:CARGO_TARGET_DIR)) {
    Join-Path (Join-Path $BuildRoot 'windows') 'desktop'
} else {
    $env:CARGO_TARGET_DIR
}
$BuildDir = [IO.Path]::GetFullPath($BuildDir)

# Crea le cartelle di appoggio per i tre sistemi desktop e la destinazione scelta.
foreach ($Platform in @('linux', 'windows', 'macos')) {
    New-Item -ItemType Directory -Path (Join-Path $BuildRoot $Platform) -Force | Out-Null
}
New-Item -ItemType Directory -Path $BuildDir -Force | Out-Null

$ConfigDir = Join-Path $RepoDir '.cargo'
$ConfigPath = Join-Path $ConfigDir 'config.toml'
New-Item -ItemType Directory -Path $ConfigDir -Force | Out-Null

$Lines = [Collections.Generic.List[string]]::new()
if (Test-Path -LiteralPath $ConfigPath) {
    foreach ($Line in [IO.File]::ReadAllLines($ConfigPath)) {
        $Lines.Add($Line)
    }
}

# Individua o crea la sezione [build] mantenendo intatto il resto del file TOML.
$BuildHeader = -1
for ($i = 0; $i -lt $Lines.Count; $i++) {
    if ($Lines[$i] -match '^\s*\[build\]\s*(?:#.*)?$') {
        $BuildHeader = $i
        break
    }
}
$TargetLine = 'target-dir = ' + (ConvertTo-Json -InputObject $BuildDir -Compress)

if ($BuildHeader -lt 0) {
    if ($Lines.Count -gt 0 -and $Lines[$Lines.Count - 1].Trim()) {
        $Lines.Add('')
    }
    $Lines.Add('[build]')
    $Lines.Add($TargetLine)
} else {
    $SectionEnd = $Lines.Count
    for ($i = $BuildHeader + 1; $i -lt $Lines.Count; $i++) {
        if ($Lines[$i] -match '^\s*\[[^]]+\]\s*(?:#.*)?$') {
            $SectionEnd = $i
            break
        }
    }

    $ExistingTarget = -1
    for ($i = $BuildHeader + 1; $i -lt $SectionEnd; $i++) {
        if ($Lines[$i] -match '^\s*target-dir\s*=') {
            $ExistingTarget = $i
            break
        }
    }

    if ($ExistingTarget -ge 0) {
        $Lines[$ExistingTarget] = $TargetLine
    } else {
        $Lines.Insert($BuildHeader + 1, $TargetLine)
    }
}

$Utf8NoBom = [Text.UTF8Encoding]::new($false)
[IO.File]::WriteAllText($ConfigPath, (($Lines -join "`n").TrimEnd() + "`n"), $Utf8NoBom)

Write-Host 'Configurazione Ciao-GUI completata.'
Write-Host "Repository: $RepoDir"
Write-Host "Build root: $BuildRoot"
Write-Host 'Piattaforma: windows'
Write-Host "Cargo target-dir: $BuildDir"
