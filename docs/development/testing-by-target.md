# Test organizzati per target

**Scopo:** individuare ed eseguire soltanto i controlli pertinenti al target scelto. Questa guida è l'indice operativo per target; [Test e verifiche locali](testing.md) resta il riferimento per categorie, criteri di qualità e dettagli dei singoli test.

## Runner per target

La suite espone un comando aggregato per ciascun target. Il comando esegue **tutti** gli step elencati per quel target, in sequenza, e genera un report riepilogativo `test-suite-target-<target>.json` oltre ai report dei singoli step.

| Target | Comando |
|---|---|
| Linux desktop | `python3 scripts/test/test-suite.py --target linux-desktop` |
| Web | `python3 scripts/test/test-suite.py --target web` |
| Android AVD | `python3 scripts/test/test-suite.py --target android` |
| Windows desktop | `python scripts/test/test-suite.py --target windows-desktop` |
| macOS desktop | `python3 scripts/test/test-suite.py --target macos-desktop` |

`--target` e `--step` sono alternativi. Per una verifica circoscritta, continuare a usare `--step <nome>`: è il modo corretto per non rieseguire l'intero gruppo. Il comando aggregato è una campagna completa del target e può includere prove già superate; eseguirlo solo quando si vuole deliberatamente ripetere l'intero gruppo.

Il runner non introduce ancora un target iOS automatico: le verifiche iOS restano gestite da Xcode e documentate nella sezione iOS.

## Regole

### Stati da registrare nel registro problemi

- **DA SISTEMARE**: problema presente o correzione ancora necessaria.
- **TESTATO**: test pertinenti superati; eventuale conferma visiva/manuale dell'utente ancora da fare.
- **TESTATO E VERIFICATO**: test superati e soluzione successivamente confermata visivamente/manualmente dall'utente sul target.
- **VERIFICATO**: al primo controllo non è emerso alcun problema e non è servita una correzione né un test correttivo.

È possibile parcheggiare un target con voci TESTATO: i test restano registrati e la verifica manuale viene ripresa quando si torna su quel target. Ogni target ha il proprio stato; il PASS su uno non si estende agli altri.

- Scegliere prima il target applicativo, poi l'host sul quale è supportato.
- Eseguire un solo step mirato con `--step`; non usare la suite predefinita `--step all` per una verifica specifica.
- I test dei crate condivisi sono trasversali: non equivalgono alla verifica runtime di ciascuna UI.
- Un PASS vale soltanto per host, target, ambiente e data effettivamente provati.
- Non ripetere prove già registrate come verificate, salvo modifiche successive pertinenti.
- Android UI E2E dà priorità a un AVD; nella fase corrente il riferimento è `Medium_Phone_API_37.0`. I dispositivi fisici non sono vietati e potranno essere aggiunti quando opportuno, ma non sostituiscono il test prioritario su AVD.
- I report sono separati per host in `build/<host>/test-reports/`; gli artefatti Cargo restano nelle directory specifiche del componente.

## Target e verifiche

### Linux desktop — Kubuntu

**Host:** Kubuntu/Linux. **Applicazione:** Native / Slint desktop.

| Step | Comando | Scopo |
|---|---|---|
| Test Rust condivisi e Native | `python3 scripts/test/test-suite.py --step native-tests` | Test dei package `ciao-core`, `ciao-i18n` e `ciao-gui-native` |
| Check Native | `python3 scripts/test/test-suite.py --step native-check` | Compilabilità Native sull'host |
| Logging Native Linux | `python3 scripts/test/test-suite.py --step native-logging` | Test helper e logging specifici Linux |
| Storage To Do Native Linux | `python3 scripts/test/test-suite.py --step native-storage` | Test del modulo storage Native |
| UI E2E Desktop | `python3 scripts/test/test-suite.py --step native-ui-e2e` | Flusso UI reale tramite Slint |

Build e avvio Debug/Release sono verifiche distinte dalla suite: usare lo script Native Linux e la relativa task VS Code, senza confonderle con un test E2E.

**Stato noto:** UI E2E Desktop, build/run Debug e Release, controllo ambiente e helper OAuth Linux sono già stati verificati su Kubuntu il 21 dicembre 2026. Non ripeterli senza una modifica che giustifichi la regressione.

### Web — Kubuntu, Windows e macOS

**Applicazione:** frontend Leptos/WASM; backend locale Google Drive dove supportato.

| Step | Comando | Scopo |
|---|---|---|
| Test backend Web | `python3 scripts/test/test-suite.py --step web-tests` | Test Rust di `ciao-gui-web-server` |
| Check WebAssembly | `python3 scripts/test/test-suite.py --step wasm` | Compilazione del frontend per wasm32 |
| UI E2E Playwright | `python3 scripts/test/test-suite.py --step web-e2e` | Browser, navigazione, To Do, IndexedDB e import/export JSON |

Lo step Playwright è attualmente supportato solo su Kubuntu/Linux e richiede l'ambiente predisposto dallo script di aggiornamento; il comando aggregato `--target web` lo include soltanto su Linux. Su Windows e macOS il target Web esegue i test backend e il check WASM. Il backend Google Drive va verificato separatamente: il test E2E browser non usa credenziali reali e non certifica OAuth/Drive.

**Stato noto:** UI E2E Web Playwright verificato su Kubuntu il 21 dicembre 2026 (15 controlli PASS). Non ripetere senza modifiche pertinenti.

### Android — Kubuntu/Linux con AVD

**Host:** Kubuntu/Linux. **Ambiente UI:** emulatore Android AVD.

| Step | Comando | Scopo |
|---|---|---|
| Google Drive 401 | `python3 scripts/test/test-suite.py --step android-cloud-auth` | Test deterministici di invalidazione, rinnovo e retry singolo del token Android (senza chiamate Google reali) |
| UI E2E Android | `python3 scripts/test/test-suite.py --step android-ui-e2e` | Flusso UI Native Slint su AVD |
| Smoke ADB | `python3 scripts/test/test-suite.py --step android-smoke` | Avvio e sopravvivenza del processo già installato |
| Probe UI ADB | `python3 scripts/test/test-suite.py --step android-ui-probe` | Diagnostica degli identificatori e controlli esposti |

Lo smoke test non sostituisce l'E2E e non compila né installa l'APK. La probe è diagnostica, non una certificazione funzionale.

**Stato noto:** UI E2E Android verificato il 21 dicembre 2026 su `Medium_Phone_API_37.0`; non ripetere senza modifiche pertinenti. I dispositivi fisici non sono il target prioritario della fase corrente.

### Windows desktop

**Host:** VM Windows. **Applicazione:** Native / Slint desktop.

Usare gli step trasversali `manifest`, `format`, `native-tests` e `native-check` soltanto quando previsti dalla verifica Windows. I comandi vanno eseguiti dalla root del repository; il runner rileva l'host e separa le directory di output. La verifica della UI e del launcher Windows deve essere eseguita nella VM Windows: un PASS su Kubuntu non vale come PASS Windows.

**Esito controllo ambiente Windows — 21 dicembre 2026, ore 13:05 (VM Windows)**

L'utente ha eseguito da VS Code la task `23 CONTROL - Controllo ambiente`, con elevazione amministrativa. Riepilogo: **22 OK, 0 avvisi, 0 errori**. Root Git corretta; DISM `/ScanHealth` e SFC `/verifyonly` completati; Rust 1.100.1, Cargo 1.100.1, toolchain stable MSVC, rustfmt, clippy, target wasm32 e Cargo workspace/lock coerenti; Trunk 0.22.2; MSVC C++ e Windows SDK presenti; `cl.exe` e `link.exe` nel PATH; cinque estensioni VS Code attese presenti. Il controllo è terminato mostrando `Premi INVIO per chiudere`.

**Nota diagnostica DISM:** il risultato di `/ScanHealth` riporta «L'archivio dei componenti è ripristinabile». Il comando è terminato con codice 0 e lo script ha contato l'operazione come completata, ma il contenuto segnala una condizione ripristinabile: non va interpretato come attestazione di archivio integro. SFC ha invece riportato «nessuna violazione di integrità trovata». Nessuna riparazione DISM è stata eseguita.

**Inventario winget:** `Git.Git` rilevato alla versione 2.56.1.2; `Microsoft.VisualStudio.2022.BuildTools` non trovato da winget. La presenza di Visual Studio Build Tools, MSVC e Windows SDK è stata comunque confermata separatamente tramite `vswhere` e i controlli dei percorsi/componenti. Questo messaggio di winget non è stato conteggiato come avviso o errore.

**Stato:** controllo ambiente Windows eseguito e registrato; non è un test funzionale della UI né una verifica E2E dell'applicazione. La condizione DISM resta da valutare separatamente.

### macOS desktop

**Host:** VM macOS. **Applicazione:** Native / Slint desktop.

Usare gli step trasversali `manifest`, `format`, `native-tests` e `native-check` soltanto quando previsti dalla verifica macOS. La verifica UI/launcher deve avvenire su macOS; il check Native su Linux non certifica il runtime macOS.

### iOS — macOS con Xcode

**Host:** macOS. **Ambiente:** Xcode e simulatore/dispositivo iOS secondo la prova richiesta.

La compilazione, l'installazione e il debug iOS seguono le procedure Xcode documentate in [Build e avvio](build-and-run.md). Gli step della suite Python attuale non costituiscono una verifica E2E iOS. Registrare separatamente build, installazione, avvio, interazione UI e versione iOS.

### Test condivisi

I test di `ciao-core` e `ciao-i18n` proteggono regole e messaggi condivisi. Sono eseguiti insieme ai test Native nello step `native-tests`; il loro PASS non dimostra che tutte le UI e tutte le piattaforme siano funzionanti.

## Come registrare un esito

Per ogni verifica annotare:

- target applicativo e host;
- stato del registro (**TESTATO**, **TESTATO E VERIFICATO** o **VERIFICATO**) secondo le definizioni sopra; non usare TESTATO E VERIFICATO senza la conferma dell'utente;
- comando o task esatta;
- versione OS, profilo Debug/Release e AVD/browser quando pertinenti;
- data e risultato PASS/FAIL/BLOCKED;
- percorso del report e commit testato.

Aggiornare il registro canonico [Problemi noti e debito tecnico](../operations/known-issues.md) per le attività aperte e le verifiche concluse. Aggiornare la [roadmap](../roadmap.md) solo come sintesi, senza duplicare i dettagli del registro.
