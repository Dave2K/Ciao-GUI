#requires -Version 5.1
# Test isolato dell'helper OAuth Google Drive Native per Windows.
# Usa credenziali fittizie e una directory APPDATA temporanea; non contatta Google.

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

if ($env:OS -ne 'Windows_NT') {
    throw 'Questo test va eseguito su Windows.'
}

$HelperPath = Join-Path $PSScriptRoot '..\configure\google-drive\configure-google-drive-windows.ps1'
$HelperPath = (Resolve-Path -LiteralPath $HelperPath).Path
$OriginalAppData = $env:APPDATA
$TestAppData = Join-Path ([System.IO.Path]::GetTempPath()) ('Ciao-GUI-K03-' + [Guid]::NewGuid().ToString('N'))
$OriginalGlobalPromptIndex = Get-Variable -Name CiaoGuiK03PromptIndex -Scope Global -ErrorAction SilentlyContinue
$global:CiaoGuiK03PromptIndex = 0
$ExitCode = 0

# Simula i due prompt dell'helper senza usare credenziali reali.
function Read-Host {
    param(
        [string]$Prompt,
        [switch]$AsSecureString
    )

    $global:CiaoGuiK03PromptIndex++

    if ($global:CiaoGuiK03PromptIndex -eq 1 -and -not $AsSecureString) {
        return '123456789012-abcdefghijklmnopqrstuvwxyz.apps.googleusercontent.com'
    }

    if ($global:CiaoGuiK03PromptIndex -eq 2 -and $AsSecureString) {
        return ConvertTo-SecureString 'K03-Test-Only-Fake-Secret-123' -AsPlainText -Force
    }

    throw "Prompt inatteso durante il test: '$Prompt'."
}

try {
    [void][System.IO.Directory]::CreateDirectory($TestAppData)
    $env:APPDATA = $TestAppData

    & $HelperPath

    if ($global:CiaoGuiK03PromptIndex -ne 2) {
        throw "Numero di prompt inatteso: $global:CiaoGuiK03PromptIndex (attesi 2)."
    }

    $ConfigDir = Join-Path $TestAppData 'Dave2K\Ciao-GUI\config'
    $ClientIdFile = Join-Path $ConfigDir 'google-drive-client-id'
    $ClientSecretFile = Join-Path $ConfigDir 'google-drive-client-secret'

    foreach ($Path in @($ClientIdFile, $ClientSecretFile)) {
        if (-not [System.IO.File]::Exists($Path)) {
            throw "File non creato: $Path"
        }
    }

    $ExpectedContents = @{
        $ClientIdFile = '123456789012-abcdefghijklmnopqrstuvwxyz.apps.googleusercontent.com'
        $ClientSecretFile = 'K03-Test-Only-Fake-Secret-123'
    }

    foreach ($Path in @($ClientIdFile, $ClientSecretFile)) {
        $ActualContent = [System.IO.File]::ReadAllText($Path).Trim()
        if ($ActualContent -cne $ExpectedContents[$Path]) {
            throw "Contenuto inatteso nel file: $([System.IO.Path]::GetFileName($Path))"
        }

        $Acl = Get-Acl -LiteralPath $Path
        if (-not $Acl.AreAccessRulesProtected) {
            throw "ACL non protetta: $([System.IO.Path]::GetFileName($Path))"
        }

        $CurrentSid = [System.Security.Principal.WindowsIdentity]::GetCurrent().User.Value
        $ExpectedSids = @(
            $CurrentSid
            'S-1-5-18'
            'S-1-5-32-544'
        ) | Sort-Object -Unique

        $ActualSids = @(
            $Acl.Access | ForEach-Object {
                $_.IdentityReference.Translate([System.Security.Principal.SecurityIdentifier]).Value
            } | Sort-Object -Unique
        )

        $SidDifference = Compare-Object -ReferenceObject $ExpectedSids -DifferenceObject $ActualSids
        if ($null -ne $SidDifference) {
            throw "SID ACL inattesi in $([System.IO.Path]::GetFileName($Path)): $($ActualSids -join ', ')"
        }

        if (@($Acl.Access).Count -ne 3) {
            throw "Numero di regole ACL inatteso in $([System.IO.Path]::GetFileName($Path)): $(@($Acl.Access).Count)."
        }

        foreach ($Rule in @($Acl.Access)) {
            if ($Rule.AccessControlType -ne [System.Security.AccessControl.AccessControlType]::Allow) {
                throw "Trovata una regola non Allow in $([System.IO.Path]::GetFileName($Path))."
            }
            if ([int]$Rule.FileSystemRights -ne [int][System.Security.AccessControl.FileSystemRights]::FullControl) {
                throw "Diritti diversi da FullControl in $([System.IO.Path]::GetFileName($Path))."
            }
            if ($Rule.IsInherited) {
                throw "Trovata una regola ereditata in $([System.IO.Path]::GetFileName($Path))."
            }
        }

        Write-Host "[OK] Contenuto e ACL verificati: $([System.IO.Path]::GetFileName($Path))" -ForegroundColor Green
    }

    Write-Host 'PASS — helper OAuth Windows: entrambi i file hanno contenuto fittizio e ACL attese.' -ForegroundColor Green
}
catch {
    Write-Error $_
    $ExitCode = 1
}
finally {
    $env:APPDATA = $OriginalAppData

    if ($null -ne $OriginalGlobalPromptIndex) {
        Set-Variable -Name CiaoGuiK03PromptIndex -Scope Global -Value $OriginalGlobalPromptIndex.Value
    }
    else {
        Remove-Variable -Name CiaoGuiK03PromptIndex -Scope Global -ErrorAction SilentlyContinue
    }

    if ([System.IO.Directory]::Exists($TestAppData)) {
        Remove-Item -LiteralPath $TestAppData -Recurse -Force -ErrorAction SilentlyContinue
    }
}

exit $ExitCode
