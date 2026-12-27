# Ambiente — Windows

**Ruolo:** VM Windows per Native desktop e sviluppo/test Web. Android viene compilato su Kubuntu; iOS su macOS.

La root del clone locale è mantenuta esclusivamente in [Workspace e sincronizzazione Git](../../comuni/workspace-e-sincronizzazione.md).

## Guide operative

- [Toolchain](toolchain.md)
- [Build Native Windows](build.md)
- [Testing Native Windows](testing.md)
- [Web](../web/README.md)

## Verifica e aggiornamento ambiente

La task unica `30 UPDATE - Verifica e aggiorna ambiente` usa `scripts/setup/update-environment.ps1` per i controlli diagnostici iniziali/finali e gli interventi. I parametri persistenti di toolchain, package manager, estensioni, Visual Studio e Playwright provengono da `project.json` → `execution.environment.platform.windows` e `execution.environment.shared`. Il bridge `scripts/setup/read-environment-config.py` usa il lettore comune `tools/common/project_config.py`; `-c FILE` (alias PowerShell `-ConfigPath`) seleziona una configurazione alternativa. Prima che Python sia disponibile, PowerShell legge dal JSON soltanto package manager, package ID, versione minima e scope necessari al bootstrap; la configurazione completa viene poi validata dal lettore comune. La directory browser Playwright può essere sovrascritta per singola esecuzione tramite il parametro locale `-PlaywrightBrowsersPath`.

I controlli iniziali segnalano lo stato prima delle correzioni. Prima di ogni download, lo script verifica la versione installata e quella richiesta/disponibile, usando confronti espliciti o il controllo integrato nel package manager ufficiale. Per Playwright confronta le directory di revisione indicate da python -m playwright install --dry-run chromium con l'inventario di python -m playwright install --list: il controllo comprende Chromium, Headless Shell e gli strumenti ausiliari previsti dalla versione installata. Le revisioni mancanti o non corrispondenti generano un avviso iniziale e vengono installate soltanto se necessario. Al termine la verifica finale determina l'esito della procedura e segnala come errori gli eventuali prerequisiti ancora mancanti. Non esistono script o task autonomi check-environment. La procedura installa i componenti mancanti, aggiorna quelli obsoleti e lascia invariati quelli già conformi. La CI `windows-setup-config` verifica bridge, contratto e sintassi PowerShell, ma non esegue installazioni o aggiornamenti reali: la task 30 resta una verifica runtime distinta. Le anomalie non correggibili automaticamente vengono segnalate; gli aggiornamenti generali di Windows restano separati.

## Pulizia metadati macOS

La task VS Code `41 SUPPORTO - Pulisci metadati macOS` continua a usare `scripts/setup/cleanup-macos-metadata.ps1`. È disponibile la conversione Python multipiattaforma `scripts/setup/cleanup-macos-metadata.py`, con `-path DIRECTORY` opzionale e suite dedicata da 8 test non ancora eseguiti. La conversione è **DA TESTARE su Windows** e non è collegata alla task; PowerShell resta il riferimento operativo.

## Regole

- Usare il workspace `Ciao-GUI.Windows.code-workspace`.
- Aprire PowerShell configurato per MSVC e Windows SDK.
- Tenere `build/` locale alla VM.
- Non trasferire gli esiti dei test Kubuntu alla VM Windows.
