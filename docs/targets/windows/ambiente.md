# Ambiente — Windows

**Ruolo:** VM Windows per Native desktop e sviluppo/test Web. Android viene compilato su Kubuntu; iOS su macOS.

La root del clone locale è mantenuta esclusivamente in [Workspace e sincronizzazione Git](../../comuni/workspace-e-sincronizzazione.md).

## Guide operative

- [Toolchain](toolchain.md)
- [Build Native Windows](build.md)
- [Testing Native Windows](testing.md)
- [Web](../web/README.md)

## Verifica e aggiornamento ambiente

La task unica `30 UPDATE - Verifica e aggiorna ambiente` integra direttamente nello script PowerShell i controlli diagnostici iniziali e finali. I controlli iniziali segnalano lo stato prima delle correzioni. Prima di ogni download, lo script verifica la versione installata e quella richiesta/disponibile, usando confronti espliciti o il controllo integrato nel package manager ufficiale. Per Playwright confronta le directory di revisione indicate da python -m playwright install --dry-run chromium con l'inventario di python -m playwright install --list: il controllo comprende Chromium, Headless Shell e gli strumenti ausiliari previsti dalla versione installata. Le revisioni mancanti o non corrispondenti generano un avviso iniziale e vengono installate soltanto se necessario. Al termine la verifica finale determina l'esito della procedura e segnala come errori gli eventuali prerequisiti ancora mancanti. Non esistono script o task autonomi check-environment. La procedura installa i componenti mancanti, aggiorna quelli obsoleti e lascia invariati quelli già conformi. Per `winget`, il codice `-1978335189` (`APPINSTALLER_CLI_ERROR_UPDATE_NOT_APPLICABLE`) è classificato come assenza di aggiornamento applicabile (`UPDATE_NOT_APPLICABLE`), non come errore. Le anomalie non correggibili automaticamente vengono segnalate; gli aggiornamenti generali di Windows restano separati.

## Pulizia metadati macOS

La task VS Code `41 SUPPORTO - Pulisci metadati macOS` continua a usare `scripts/setup/cleanup-macos-metadata.ps1`. È disponibile la conversione Python multipiattaforma `scripts/setup/cleanup-macos-metadata.py`, con `-path DIRECTORY` opzionale e suite dedicata da 8 test non ancora eseguiti. La conversione è **DA TESTARE su Windows** e non è collegata alla task; PowerShell resta il riferimento operativo.

## Regole

- Usare il workspace `Ciao-GUI.Windows.code-workspace`.
- Aprire PowerShell configurato per MSVC e Windows SDK.
- Tenere `build/` locale alla VM.
- Non trasferire gli esiti dei test Kubuntu alla VM Windows.
