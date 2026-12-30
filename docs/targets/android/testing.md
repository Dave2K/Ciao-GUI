# Testing — Android

**Host CI e sviluppo:** Ubuntu GitHub-hosted / Linux Linux. **Target:** Android, API stabile corrente.

## Copertura GitHub Actions

Un job preliminare interroga il catalogo Android SDK stabile e seleziona automaticamente l'API più recente per cui è disponibile una system image Google APIs x86_64. La matrice crea due AVD effimeri, Phone e Tablet, senza includere il numero API nel nome del dispositivo.

| AVD CI | Profilo hardware | Suite |
|---|---|---|
| `Ciao_CI_Phone` | Pixel 7 Pro | Target `android` completo e `android-tools` |
| `Ciao_CI_Tablet` | Nexus 7 | Target `android-tools` |

Il target `android` sul telefono comprende il test JVM Authorization Bridge, build/installazione e Native UI E2E, smoke test e UI probe. Il target `android-tools` su entrambi i form factor copre selezione AVD, lifecycle, processi app, builder e test runtime Settings. Dopo le suite, il job Phone esegue anche il profilo App Test Runner `run_debug` tramite `scripts/run/run-androidOS.py`, lo stesso launcher della task Android (Linux); il report deve attestare build/install/launch/cleanup PASS, test funzionale SKIP, policy AVD `keep_open`, processo app attivo e Activity in primo piano.

Il job Phone installa inoltre le librerie native Linux richieste dai test Rust eseguiti sull'host (incluso Fontconfig e le dipendenze X11/Wayland). Per la UI E2E, il launcher passa la porta MCP come extra dell'Intent Android; `android_main` la legge dalla `NativeActivity` e imposta `SLINT_MCP_PORT` prima di `slint::android::init`, così il server Slint viene attivato prima della creazione della finestra. La CI prepara JDK corrente (minimo 17), SDK Platform, Build-Tools, NDK e Gradle alle release stabili più recenti. Il Gradle scaricato dall'updater viene verificato con il checksum SHA-256 ufficiale. Le dipendenze Android Gradle risolvono l'ultima release stabile. Il livello API è determinato al momento dell'esecuzione, non fissato nel workflow o in `project.json`.

Il PASS certifica gli scenari, le immagini e i runner GitHub-hosted effettivamente individuati in quella esecuzione. Non certifica dispositivi fisici, OEM differenti, account Google reali o configurazioni locali personalizzate.

## Esecuzione su Linux

Per riprodurre le suite con un AVD locale:

```bash
python3 scripts/test/test-suite.py --target android --avd-name NOME_AVD
python3 scripts/test/test-suite.py --target android-tools --avd-name NOME_AVD
```

La selezione esplicita evita il menu interattivo. Senza `--avd-name`, la suite riusa l'unico AVD già pronto; se ne trova più di uno mostra nel terminale la scelta tra quelli attivi. Se nessuno è avviato, seleziona automaticamente l'unico AVD installato oppure chiede quale avviare quando i profili installati sono più di uno. La suite avvia l'AVD selezionato e lo spegne al termine soltanto se era spento all'ingresso. Non crea profili AVD né installa immagini o componenti SDK.

## Configurazione e report

Profili, package, Activity e policy di lifecycle sono in `project.json`; non sono più configurati timeout applicativi. Gli identificativi del dispositivo sono parametri per-esecuzione; il seriale ADB viene acquisito a runtime e passato al builder tramite CLI.

App Test Runner e Android Builder risolvono log, report, Cargo, Gradle, APK e JNI dal layout `execution.build_layout`. I report App Test Runner sono in `build/android/test-reports` con il layout corrente; i report aggregati della suite sono nella directory host `test-reports`.

## Limiti

- La CI usa emulatori x86_64 con la più recente API stabile per cui è disponibile un'immagine Google APIs; non certifica ARM fisico o device OEM.
- OAuth/Google Drive con credenziali reali resta una verifica separata.
- Non creare profili AVD né installare immagini o componenti SDK come parte automatica dei test. Se non risulta installato alcun AVD, segnalare BLOCKED e fermarsi.
- Non ripetere su Linux test emulator già superati dalla CI sullo stesso commit con copertura equivalente, salvo verifica di una configurazione AVD locale specifica.

**Ultimo aggiornamento:** 2026-12-30 — selezione AVD automatica per singolo dispositivo, menu soltanto in presenza di più alternative e ripristino dello stato iniziale. API Android e toolchain selezionate automaticamente dalle release stabili correnti; timeout rimossi da `project.json` e dagli script Android, con attese fino a conferma di esito o stato.


La CI Phone/Tablet verifica inoltre che il builder selezioni la NDK stabile più recente installata anche in presenza di un `ANDROID_NDK_ROOT` obsoleto, che il binario Rust dichiari `DT_NEEDED` per `libc++_shared.so` e che l'APK includa il runtime della medesima NDK.

La matrice degli scenari funzionali Native (avvio/smoke, navigazione, Indovinello, To Do/CRUD, persistenza e uscita) costituisce il riferimento applicativo per la corrispondente copertura iOS. Sono condivisi gli scenari e i risultati attesi, non gli strumenti di infrastruttura Android: l'adattamento iOS con automazione nativa, Simulator e iPhone reale è documentato in [Testing iOS](../ios/testing.md).
