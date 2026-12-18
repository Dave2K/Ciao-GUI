#requires -Version 5.1
# Configura le credenziali OAuth Google Drive Web per Ciao-GUI su Windows.
# Salva Client ID e Client Secret in file locali protetti.
# Non contatta Google, non modifica il portachiavi e non modifica il repository.

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

if ($env:OS -ne 'Windows_NT') {
    throw 'Questo script va eseguito su Windows.'
}

if ([string]::IsNullOrWhiteSpace($env:APPDATA)) {
    throw 'La variabile APPDATA non e'' disponibile: impossibile individuare la cartella di configurazione.'
}

# Corrisponde a ProjectDirs::from("com", "Dave2K", "Ciao-GUI").config_dir()
$AppConfigDir = Join-Path $env:APPDATA 'Dave2K\Ciao-GUI\config'
$ClientIdFile = Join-Path $AppConfigDir 'google-drive-web-client-id'
$ClientSecretFile = Join-Path $AppConfigDir 'google-drive-web-client-secret'
$TemporaryFiles = @()

function Read-ExistingValue {
    param([Parameter(Mandatory = $true)][string]$Path)

    if ([System.IO.File]::Exists($Path)) {
        return ([System.IO.File]::ReadAllText($Path)).Trim()
    }

    return ''
}

function Convert-SecureStringToPlainText {
    param([Parameter(Mandatory = $true)][System.Security.SecureString]$Value)

    if ($Value.Length -eq 0) {
        return ''
    }

    $Bstr = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($Value)
    try {
        return [System.Runtime.InteropServices.Marshal]::PtrToStringBSTR($Bstr)
    }
    finally {
        [System.Runtime.InteropServices.Marshal]::ZeroFreeBSTR($Bstr)
    }
}

function Set-PrivateDirectoryPermissions {
    param(
        [Parameter(Mandatory = $true)][string]$Path,
        [Parameter(Mandatory = $true)][System.Security.Principal.SecurityIdentifier]$UserSid
    )

    $Acl = Get-Acl -LiteralPath $Path
    $Acl.SetAccessRuleProtection($true, $false)

    foreach ($ExistingRule in @($Acl.Access)) {
        [void]$Acl.RemoveAccessRuleSpecific($ExistingRule)
    }

    $AllowedSids = @(
        $UserSid,
        [System.Security.Principal.SecurityIdentifier]::new('S-1-5-18'),
        [System.Security.Principal.SecurityIdentifier]::new('S-1-5-32-544')
    )

    foreach ($Sid in $AllowedSids) {
        $Rule = [System.Security.AccessControl.FileSystemAccessRule]::new(
            $Sid,
            [System.Security.AccessControl.FileSystemRights]::FullControl,
            [System.Security.AccessControl.InheritanceFlags]::ContainerInherit -bor [System.Security.AccessControl.InheritanceFlags]::ObjectInherit,
            [System.Security.AccessControl.PropagationFlags]::None,
            [System.Security.AccessControl.AccessControlType]::Allow
        )
        [void]$Acl.AddAccessRule($Rule)
    }

    Set-Acl -LiteralPath $Path -AclObject $Acl
}

function Set-PrivateFilePermissions {
    param(
        [Parameter(Mandatory = $true)][string]$Path,
        [Parameter(Mandatory = $true)][System.Security.Principal.SecurityIdentifier]$UserSid
    )

    $Acl = Get-Acl -LiteralPath $Path
    $Acl.SetAccessRuleProtection($true, $false)

    foreach ($ExistingRule in @($Acl.Access)) {
        [void]$Acl.RemoveAccessRuleSpecific($ExistingRule)
    }

    $AllowedSids = @(
        $UserSid,
        [System.Security.Principal.SecurityIdentifier]::new('S-1-5-18'),
        [System.Security.Principal.SecurityIdentifier]::new('S-1-5-32-544')
    )

    foreach ($Sid in $AllowedSids) {
        $Rule = [System.Security.AccessControl.FileSystemAccessRule]::new(
            $Sid,
            [System.Security.AccessControl.FileSystemRights]::FullControl,
            [System.Security.AccessControl.AccessControlType]::Allow
        )
        [void]$Acl.AddAccessRule($Rule)
    }

    Set-Acl -LiteralPath $Path -AclObject $Acl
}

function Install-StagedFile {
    param(
        [Parameter(Mandatory = $true)][string]$TemporaryPath,
        [Parameter(Mandatory = $true)][string]$DestinationPath
    )

    $TemporaryPath = [System.IO.Path]::GetFullPath($TemporaryPath)
    $DestinationPath = [System.IO.Path]::GetFullPath($DestinationPath)

    if ([System.IO.File]::Exists($DestinationPath)) {
        $BackupName = '.' + [System.IO.Path]::GetFileName($DestinationPath) + '.' + [Guid]::NewGuid().ToString('N') + '.bak'
        $BackupPath = [System.IO.Path]::Combine(
            [System.IO.Path]::GetDirectoryName($DestinationPath),
            $BackupName
        )

        try {
            [System.IO.File]::Replace($TemporaryPath, $DestinationPath, $BackupPath)
        }
        catch {
            throw "Impossibile sostituire '$DestinationPath'. Dettaglio: $($_.Exception.Message)"
        }

        if ([System.IO.File]::Exists($BackupPath)) {
            try {
                [System.IO.File]::Delete($BackupPath)
            }
            catch {
                Write-Warning "Sostituzione completata, ma il backup temporaneo non e'' stato eliminato: '$BackupPath'."
            }
        }
    }
    else {
        [System.IO.File]::Move($TemporaryPath, $DestinationPath)
    }
}

try {
    $ExistingId = Read-ExistingValue -Path $ClientIdFile
    $ExistingSecret = Read-ExistingValue -Path $ClientSecretFile

    Write-Host ''
    Write-Host 'Configurazione Google Drive Web per Ciao-GUI (Windows)'
    Write-Host "Cartella: $AppConfigDir"
    Write-Host ''
    Write-Host 'Incolla le credenziali del client OAuth di tipo Applicazione web creato in Google Cloud.'
    Write-Host 'Invio senza digitare un valore mantiene il dato gia'' salvato.'
    Write-Host 'Le credenziali non vengono verificate con Google: puoi inserire valori errati per i test.'
    Write-Host ''

    if ([string]::IsNullOrEmpty($ExistingId)) {
        $EnteredId = Read-Host 'Client ID OAuth Web'
    }
    else {
        $EnteredId = Read-Host 'Client ID gia'' presente. Nuovo Client ID (Invio per mantenere quello attuale)'
    }
    $ClientId = if ([string]::IsNullOrEmpty($EnteredId)) { $ExistingId } else { $EnteredId.Trim() }

    if ([string]::IsNullOrWhiteSpace($ClientId)) {
        throw 'Il Client ID e'' obbligatorio. Nessun file e'' stato modificato.'
    }
    if ($ClientId -match '\s') {
        throw 'Il Client ID contiene spazi o caratteri di a-capo. Nessun file e'' stato modificato.'
    }
    if ($ClientId -notmatch '(?i)\.apps\.googleusercontent\.com$') {
        throw 'Il valore non ha il suffisso previsto per un Client ID Google. Nessun file e'' stato modificato.'
    }

    if ([string]::IsNullOrEmpty($ExistingSecret)) {
        $SecretPrompt = 'Client Secret OAuth Web'
    }
    else {
        $SecretPrompt = 'Client Secret gia'' presente. Nuovo Client Secret (Invio per mantenere quello attuale)'
    }

    $EnteredSecretSecure = Read-Host -Prompt $SecretPrompt -AsSecureString
    try {
        $EnteredSecret = Convert-SecureStringToPlainText -Value $EnteredSecretSecure
    }
    finally {
        if ($null -ne $EnteredSecretSecure) {
            $EnteredSecretSecure.Dispose()
        }
    }
    $ClientSecret = if ([string]::IsNullOrEmpty($EnteredSecret)) { $ExistingSecret } else { $EnteredSecret }

    if ([string]::IsNullOrWhiteSpace($ClientSecret)) {
        throw 'Il Client Secret e'' obbligatorio. Nessun file e'' stato modificato.'
    }
    if ($ClientSecret -match '\s') {
        throw 'Il Client Secret contiene spazi o caratteri di a-capo. Nessun file e'' stato modificato.'
    }

    [void][System.IO.Directory]::CreateDirectory($AppConfigDir)
    $CurrentUserSid = [System.Security.Principal.WindowsIdentity]::GetCurrent().User
    Set-PrivateDirectoryPermissions -Path $AppConfigDir -UserSid $CurrentUserSid

    $Utf8WithoutBom = [System.Text.UTF8Encoding]::new($false)
    $UniqueSuffix = [Guid]::NewGuid().ToString('N')
    $TemporaryId = Join-Path $AppConfigDir ('.google-drive-web-client-id.' + $UniqueSuffix + '.tmp')
    $TemporarySecret = Join-Path $AppConfigDir ('.google-drive-web-client-secret.' + $UniqueSuffix + '.tmp')
    $TemporaryFiles += $TemporaryId
    $TemporaryFiles += $TemporarySecret

    # Prepara entrambi i file prima di sostituire le credenziali esistenti.
    [System.IO.File]::WriteAllText($TemporaryId, $ClientId + [Environment]::NewLine, $Utf8WithoutBom)
    [System.IO.File]::WriteAllText($TemporarySecret, $ClientSecret + [Environment]::NewLine, $Utf8WithoutBom)

    Install-StagedFile -TemporaryPath $TemporaryId -DestinationPath $ClientIdFile
    $TemporaryFiles = @($TemporaryFiles | Where-Object { $_ -ne $TemporaryId })
    Install-StagedFile -TemporaryPath $TemporarySecret -DestinationPath $ClientSecretFile
    $TemporaryFiles = @($TemporaryFiles | Where-Object { $_ -ne $TemporarySecret })

    Set-PrivateFilePermissions -Path $ClientIdFile -UserSid $CurrentUserSid
    Set-PrivateFilePermissions -Path $ClientSecretFile -UserSid $CurrentUserSid

    # Riduce la permanenza delle copie in chiaro nelle variabili della sessione.
    $EnteredSecret = $null
    $ClientSecret = $null
    $ExistingSecret = $null

    Write-Host ''
    Write-Host 'Credenziali OAuth Web salvate correttamente.' -ForegroundColor Green
    Write-Host 'File creati/aggiornati:'
    Write-Host "  $ClientIdFile"
    Write-Host "  $ClientSecretFile"
    Write-Host 'ACL: accesso completo consentito soltanto all''utente corrente, a SYSTEM e agli amministratori locali.'
    Write-Host 'Il Client Secret non e'' stato mostrato ne'' aggiunto al repository.'
    Write-Host 'Nota: questo helper salva le credenziali; il backend Google Drive Web automatico su Windows non e'' ancora disponibile.'
    Write-Host ''
}
finally {
    foreach ($TemporaryPath in $TemporaryFiles) {
        if (-not [string]::IsNullOrEmpty($TemporaryPath) -and [System.IO.File]::Exists($TemporaryPath)) {
            Remove-Item -LiteralPath $TemporaryPath -Force -ErrorAction SilentlyContinue
        }
    }
}
