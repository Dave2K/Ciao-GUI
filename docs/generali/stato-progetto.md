# Stato del progetto

**Branch di integrazione:** `main`.  
**Priorità corrente:** completare la centralizzazione in `project.json` v2. Contratto, schema, validatore, lettore comune, `setup-build`, updater Linux e tool Android (lifecycle, builder, runner) sono stati aggiornati; CI Linux PASS 11/11 gruppi; resta la verifica runtime sul clone Kubuntu e la migrazione degli altri consumer. La prima validazione avverrà su Kubuntu; il completamento delle conversioni Bash/PowerShell su Windows e macOS è temporaneamente subordinato a questa attività. La copertura UI multipiattaforma resta un obiettivo successivo, non annullato.

## Prodotto

Ciao-GUI è un'applicazione Rust multipiattaforma con:
- **Native:** UI Slint per Linux, Windows, macOS, Android e iOS.
- **Web:** UI Leptos/WebAssembly.
- **Dominio condiviso:** Ciao, Indovinello e To Do.
- **Persistenza:** locale per installazione Native; IndexedDB per origine/profilo Web.
- **Google Drive:** trasferimento manuale di un archivio JSON, non sincronizzazione automatica.

## Architettura

| Componente | Responsabilità |
|---|---|
| `ciao-core` | Dominio, gioco, modelli e JSON To Do |
| `ciao-i18n` | Messaggi condivisi |
| `ciao-gui-native` | UI Slint e adattatori di piattaforma |
| `ciao-gui-web` | UI Leptos/WASM e IndexedDB |
| `ciao-gui-web-server` | Backend locale OAuth/Google Drive Web |

Il workspace principale comprende questi cinque package. `robius-android-env` è una patch locale separata, non un membro del workspace.

## Configurazione del progetto

Il contratto dati v2 è formalizzato in `docs/generali/configurazione-progetto.md`, con schema `schemas/project.schema.json`, validatore `scripts/project-config/validate-project.py` e configurazione reale `project.json`. La CI della PR #30 ha verificato la configurazione e completato le suite unitarie Python; la verifica runtime Kubuntu della migrazione resta distinta e in corso.

## Integrazione continua

La CI GitHub Actions è attiva sulle Pull Request dirette a `main` e sui push su `main`. Per la PR #30, la run CI [52085977319](https://github.com/Dave2K/Ciao-GUI/actions/runs/52085977319) sul commit `baf957a666bc1dfc24afd3463e4db4d483f451b1` è terminata con esito **PASS**: 11/11 gruppi, 0 FAIL, 0 BLOCKED, 0 SKIP; validazione `project.json` e suite unitarie Python completate. La CI non esegue build Rust, build Native/Web o test runtime/UI multipiattaforma; il suo perimetro è descritto in [GitHub Actions e integrazione](../comuni/github-actions.md).

## Copertura verificata

- **Kubuntu:** CONTROL ambiente 30 OK; il 2026-12-23 su Kubuntu 26.10 le build Native Debug (6,93 s) e Release (59,14 s) e i rispettivi avvii/chiusure dell'applicazione sono riusciti (finestra Slint creata e ciclo eventi terminato regolarmente); resta non verificata l'interazione manuale completa. È stato osservato un warning non bloccante sulle categorie del file `.desktop`, registrato nella guida Build. Native Desktop Debug/Release avviati; `native-storage` e `native-logging` superati. **UI E2E Native Desktop superato su Kubuntu 26.10 il 2026-12-24**: 1/1 step PASS, 0 FAIL/BLOCKED/SKIP, 32,168 s; report `build/linux/test-reports/test-suite-native-ui-e2e.json`. La copertura comprende Indovinello, navigazione e moduli, gestione gruppi/attività e persistenza dopo riavvio.
- **Android AVD:** il 26/12/2026 su Kubuntu il target aggregato `--target android` è risultato **PASS=5, FAIL=0, BLOCKED=0, SKIP=0** sul commit `f01343f`, con AVD `Medium_Phone_API_37.0` già acceso. Questa è l'ultima evidenza runtime aggregata disponibile e precede la correzione della propagazione seriale del 27/12. La revisione del codice ha individuato che il seriale veniva scritto in `os.environ` anziché nell'ambiente condiviso dal coordinatore. La correzione è stata integrata con PR #34 e la CI GitHub Actions ha superato i test unitari; la nuova esecuzione aggregata su Kubuntu resta da confermare. Stato e prossimo passo sono in [problemi Android](../targets/android/problemi.md). La modalità `lifecycle_only` del 26/12, partita con AVD spento, aveva verificato autostart e cleanup con spegnimento effettivo (report `app-test-runner-20261226-032345.json`). La probe acquisisce evidenze diagnostiche, ma non certifica l'interazione dei controlli Slint. I test deterministici del rinnovo HTTP 401 e il bridge JVM sono PASS; restano i casi Activity/PendingIntent, annullamento ed errori Task del flusso AuthorizationClient.
- **Windows:** task 22 con 84/84 test Rust superati e `cargo check` Native completato. E2E Native Desktop Slint (7 scenari) e Web Playwright (15 controlli) superati singolarmente. Anche la suite aggregata `windows-desktop` è stata eseguita il 22/12/2026 con esito PASS=6, FAIL=0, BLOCKED=0, SKIP=1; l'unico SKIP riguarda il controllo della sintassi shell, non disponibile nell'ambiente Windows.
- **macOS:** controllo ambiente superato; prove Desktop Debug/Release eseguite, senza esito dettagliato conservato. Restano da portare e verificare gli E2E Native Desktop e Web Playwright della baseline Kubuntu. **iOS:** build Debug su dispositivo reale riuscita; restano da definire ed eseguire test UI funzionali automatizzati/adattati, distinguendo Simulator e iPhone reale.
- **Google Drive Web:** flusso OAuth/export/import confermato su Kubuntu; Windows provato. Backend non avviato dallo script macOS.
- **MessageBox Native:** verifica grafica confermata sui cinque target Native.

Questi esiti valgono soltanto per gli ambienti e gli scenari indicati; non certificano la compatibilità universale.

## Attività aperte

La sola fonte canonica è [Indice problemi per target](../targets/README.md). Non duplicare qui la coda, i sintomi o i prossimi passi.

## Documenti di riferimento

- [Indice documentazione](../README.md)
- [Architettura](architettura.md)
- [Ambienti di sviluppo](../targets/README.md)
- [Workspace e percorsi locali](../comuni/workspace-e-sincronizzazione.md)
- [Build e avvio](../targets/README.md)
- [Test](../comuni/testing.md)
- [Problemi aperti](../targets/README.md)
- [Roadmap](roadmap.md)
- [Trace generale del progetto](trace-generale.md)


**Ultimo aggiornamento:** 2026-12-27 — stato Android aggiornato per distinguere la baseline runtime del 26/12 dalla verifica ancora necessaria della propagazione AVD.
