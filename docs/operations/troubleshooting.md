# Troubleshooting e raccolta diagnostica

**Scopo:** standardizzare la prima raccolta di evidenze prima di correggere un problema. Le voci specifiche e le attività non concluse restano nel [registro problemi noti](known-issues.md).

## Prima di intervenire

Raccogliere:
- sistema operativo e versione; host e target (per esempio Kubuntu → Android);
- commit e branch correnti;
- comando o task eseguito, profilo Debug/Release e destinazione;
- passaggi minimi di riproduzione e comportamento atteso/effettivo;
- primo errore utile, non soltanto le ultime righe del terminale;
- log pertinenti e, per i dispositivi mobili, modello/dispositivo e versione OS.

Non inserire nei log condivisi password, Client Secret, access token, refresh token, dati personali o contenuti privati del backup.

## Directory di build mancanti

Dopo un clone o la ricreazione della directory esterna:
- Linux/macOS: bash scripts/setup/setup-build.sh;
- Windows: powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/setup/setup-build.ps1.

Non cancellare l'intera directory build/Ciao-GUI-build per correggere un errore generico. Gli script ufficiali non richiedono una pulizia totale e cache/DerivedData possono essere utilizzate da altri processi o VM.

Dettagli: [Artefatti di build](../development/build-artifacts.md), [Ripristino completo](../development/recovery-from-zero.md).

## Log Native

Il logger Native scrive su stderr e, quando riesce ad aprire il file, crea un log distinto per avvio. La variabile CIAO_GUI_LOG_DIR può reindirizzare la directory.

| Host | Percorso predefinito indicativo |
|---|---|
| Kubuntu/Linux | build/Ciao-GUI-build/linux/native/logs/ |
| Windows | build/Ciao-GUI-build/windows/native/logs/ |
| macOS | build/Ciao-GUI-build/macos/native/logs/ |

Se il file non viene creato, conservare l'avviso del logger e lo stderr: attualmente il logger tenta di continuare su stderr quando non può aprire il file.

## Log e diagnostica per piattaforma

- **Windows Web:** i log del backend si trovano in build/Ciao-GUI-build/windows/web/logs/google-drive-server.stdout.log e google-drive-server.stderr.log. Il frontend Trunk rimane nel terminale dello script.
- **Linux Web:** conservare il terminale da cui è stato eseguito scripts/run/run-webOS.sh; il backend segnala gli errori su stderr.
- **macOS:** per Native usare il log file e il terminale; per iOS usare la console Xcode e LLDB.
- **Android:** usare ADB/logcat; il tag nativo dell'app è Ciao-GUI. Lo script Android raccoglie una selezione dei log pertinenti quando l'app non rimane attiva.
- **Web browser:** acquisire Console e Network degli strumenti sviluppatore, insieme al terminale Trunk e, quando coinvolto, ai log del backend.

Per il logger e i percorsi per target: [Test e verifiche locali](../development/testing.md) e [Build e avvio](../development/build-and-run.md).

## Google Drive e credenziali

Prima di modificare file o autorizzazioni, distinguere il tipo di client:
- OAuth Native Desktop: google-drive-client-id e google-drive-client-secret;
- OAuth Web: google-drive-web-client-id e google-drive-web-client-secret;
- iOS: Client ID specifico iOS, senza Client Secret;
- Android: AuthorizationClient di Google Play Services, senza file OAuth desktop.

Gli helper e i percorsi sono documentati in [Script](../development/scripts.md) e [Prima integrazione Google Drive](../development/google-drive-proof-of-concept.md). Non revocare autorizzazioni, eliminare credenziali o sovrascrivere file durante un'indagine senza una procedura deliberata e backup dei valori originali.

### Backend Google Drive Web non disponibile

Su Kubuntu e Windows il backend locale è previsto su 127.0.0.1:8081; il frontend Trunk è su 127.0.0.1:8080. Verificare che lo script sia stato avviato dalla root del repository e che non ci sia già un altro processo sulla porta. Il backend espone GET /api/health; lo script Windows verifica questo endpoint. Non esporre il backend su interfacce di rete pubbliche: il binding implementato è loopback.

### Prompt Portachiavi macOS durante Google Drive

È stato osservato un prompt di password di sistema in Native macOS durante Import/Export Cloud, sia Debug sia Release. La causa non è stata dimostrata. Conservare il testo esatto del prompt e i log correlati; non disabilitare le protezioni del Portachiavi né salvare il token in chiaro come workaround.

Riferimento: [Problemi noti — Google Drive Native macOS](known-issues.md).

### Helper OAuth Desktop Windows e ACL

Se compare un errore Set-Acl relativo a SeSecurityPrivilege, conservare l'intero output PowerShell e verificare la ACL effettiva con Get-Acl. Non dichiarare la configurazione completata in base alla sola creazione dei file. Il problema è aperto in [Problemi noti](known-issues.md).

## Quando aggiornare la documentazione

Se un problema è riproducibile e non è già registrato, aggiungerlo a [Problemi noti](known-issues.md) con ambito, data, sintomo, evidenze, stato e verifiche da eseguire. Quando viene corretto, aggiungere il commit/PR e la prova runtime realmente eseguita. La cronologia delle correzioni è in [Incident history](incident-history.md).
