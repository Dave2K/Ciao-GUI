# Stato del progetto

**Branch operativo:** `da-sistemare`.  
**Priorità corrente:** test automatici Windows, macOS e iOS. Le anomalie Android non bloccanti non devono rallentare questa sequenza.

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

## Copertura verificata

- **Kubuntu:** CONTROL ambiente 30 OK; Native Desktop Debug/Release avviati; UI E2E Desktop, Android AVD e Web Playwright superati il 21/12/2026.
- **Android AVD:** flussi UI To Do e persistenza verificati. Il rinnovo token HTTP 401 e il bridge Java restano da completare.
- **Windows:** test Rust e check Native superati; controllo ambiente 19 OK, 0 errori, 2 avvisi.
- **macOS:** controllo ambiente superato; prove Desktop Debug/Release eseguite. iOS su dispositivo reale ha avuto una build Debug riuscita.
- **Google Drive Web:** flusso OAuth/export/import confermato su Kubuntu; Windows provato. Backend non avviato dallo script macOS.
- **MessageBox Native:** verifica grafica confermata sui cinque target Native.

Questi esiti valgono soltanto per gli ambienti e gli scenari indicati; non certificano la compatibilità universale.

## Attività aperte

La sola fonte canonica è [Problemi aperti](../operations/known-issues.md). Non duplicare qui la coda, i sintomi o i prossimi passi.

## Documenti di riferimento

- [Indice documentazione](../README.md)
- [Architettura](architettura.md)
- [Ambienti di sviluppo](../development/environments.md)
- [Workspace e percorsi locali](../comuni/workspace-e-sincronizzazione.md)
- [Build e avvio](../development/build-and-run.md)
- [Test](../comuni/testing.md)
- [Problemi aperti](../operations/known-issues.md)
- [Roadmap](roadmap.md)
