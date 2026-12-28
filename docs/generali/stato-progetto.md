# Stato del progetto

**Branch di integrazione:** `main`.  
**Priorità corrente:** chiudere la verifica dell'infrastruttura Linux/Kubuntu e Android da host Linux sulla base del contratto centralizzato in `project.json` v2. Il contratto, schema, validatore, lettore comune, `setup-build`, updater Linux, launcher Native/Web, suite di test e tool Android (lifecycle, builder, runner) sono integrati. La CI PR #55 ha validato la centralizzazione Linux; PR #59 ha corretto la riparazione della SDK Platform incompleta; PR #60 ha escluso system image Preview/Canary. Resta la verifica post-merge su GitHub Actions del commit corrente e la ripetizione dell'updater sul clone Kubuntu. Windows, macOS e iOS restano parcheggiati; non riaprire il loro perimetro in questa fase.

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

Il contratto dati v2 è formalizzato in `docs/generali/configurazione-progetto.md`, con schema `schemas/project.schema.json`, validatore `scripts/project-config/validate-project.py` e configurazione reale `project.json`. La CI della PR #30 ha verificato la configurazione e completato le suite unitarie Python. La migrazione degli strumenti Linux è integrata; la verifica runtime Kubuntu resta distinta e in corso.

## Integrazione continua

La CI GitHub Actions è attiva sulle Pull Request dirette a `main` e sui push su `main`. La PR #60 (`fix(android): exclude preview and canary system images`) è stata integrata nel commit `151d5afa31492c4226e574d8fa46636a095d3041` dopo il PASS di tutti i 6 job della run PR [52251406690](https://github.com/Dave2K/Ciao-GUI/actions/runs/52251406690). La verifica post-merge sullo stesso commit è la run [52254171660](https://github.com/Dave2K/Ciao-GUI/actions/runs/52254171660), avviata dal push su `main`: al momento dell'aggiornamento documentale risulta ancora in esecuzione. La copertura e i limiti dei job sono descritti in [GitHub Actions e integrazione](../comuni/github-actions.md).

## Copertura verificata

- **Kubuntu:** CONTROL ambiente 30 OK; il 2026-12-23 su Kubuntu 26.10 le build Native Debug (6,93 s) e Release (59,14 s) e i rispettivi avvii/chiusure dell'applicazione sono riusciti (finestra Slint creata e ciclo eventi terminato regolarmente); resta non verificata l'interazione manuale completa. È stato osservato un warning non bloccante sulle categorie del file `.desktop`, registrato nella guida Build. Native Desktop Debug/Release avviati; `native-storage` e `native-logging` superati. **UI E2E Native Desktop superato su Kubuntu 26.10 il 2026-12-24**: 1/1 step PASS, 0 FAIL/BLOCKED/SKIP, 32,168 s; report `build/linux/test-reports/test-suite-native-ui-e2e.json`. La copertura comprende Indovinello, navigazione e moduli, gestione gruppi/attività e persistenza dopo riavvio. L'aggiornamento locale del 28/12 ha completato update e check-only, ma ha installato anche una system image Canary; la correzione è integrata in PR #60. Il rerun locale post-fix è ancora pendente.
- **Android AVD:** il 27/12/2026 su Kubuntu il target aggregato `--target android` ha restituito **PASS=7, FAIL=0, BLOCKED=0, SKIP=0** dopo PR #34. La stessa esecuzione ha però evidenziato che l'AVD avviato dalla suite è rimasto aperto: il profilo `ui_e2e` era configurato `keep_open`. La correzione introduce `restore_initial`: il target aggregato mantiene l'AVD per UI E2E, smoke e probe, poi ripristina lo stato iniziale al termine dell'intera suite. La CI GitHub Actions della PR #38 è PASS 11/11 gruppi e verifica le primitive di arresto del processo app, il cleanup del runner e il coordinamento del target. Restano da confermare su Kubuntu il ripristino dello stato iniziale AVD e la chiusura dell'app dopo il target aggregato; dettagli in [problemi Android](../targets/android/problemi.md).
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

**Ultimo aggiornamento:** 2026-12-28 — stato infrastruttura Linux aggiornato dopo PR #60; CI post-merge e verifica locale Kubuntu ancora da completare.
