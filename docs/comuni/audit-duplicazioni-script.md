# Audit delle sovrapposizioni tra script

**Data:** 2026-12-29  
**Branch:** `feat/macos-python-scripts`  
**Revisione del codice:** commit `51190b5b`  
**Ambito:** script Python, Bash e PowerShell in `scripts/run/`, `scripts/configure/google-drive/`, `scripts/setup/`, `scripts/lib/`, relativi test e instradamento delle task VS Code.

## Esito generale

Nel sottoinsieme esaminato (50 file, inclusi i test) non sono stati rilevati nomi di file duplicati. Sono presenti, invece, implementazioni con responsabilità parzialmente sovrapposte. Alcune sono conversioni Bash → Python ancora in fase di verifica; altre sono launcher distinti che condividono una parte dell'orchestrazione ma hanno responsabilità finali differenti.

**Non è stato modificato codice in questo audit.** Le somiglianze non sono state trattate automaticamente come duplicazioni da eliminare: prima di un eventuale refactoring occorre preservare i contratti CLI, i percorsi, le policy di sicurezza e il comportamento runtime specifico di ciascun host.

## Aree esaminate

| Area | File / flussi | Logica potenzialmente condivisibile | Differenze da mantenere |
|---|---|---|---|
| Credenziali OAuth Desktop | `configure-google-drive-linux.py`, `configure-google-drive-macos.py`, `configure-google-drive-windows.py` | Validazione dei campi, prompt con mantenimento dei valori, scrittura staged, flush/fsync, sostituzione atomica e pulizia dei temporanei. | Directory Linux/XDG, macOS Application Support e Windows APPDATA; normalizzazione di BOM/newline/spazi; permessi POSIX 700/600 rispetto alle ACL NTFS e ai SID Windows. |
| Credenziali OAuth Web | `configure-google-drive-web-linux.py`, `configure-google-drive-web-windows.py` | Validazione Client ID con suffisso OAuth Web, gestione Client Secret, mantenimento dei valori e scrittura staged. | Percorsi utente e protezione dei file tramite permessi POSIX o ACL Windows. Il modello OAuth Web resta distinto da OAuth Desktop. |
| Credenziali OAuth iOS | `configure-google-drive-ios-macos.py` | Alcune primitive di scrittura possono essere confrontate con quelle Desktop. | Configura soltanto il Client ID di tipo iOS; non gestisce Client Secret. Non va accorpato al flusso OAuth Desktop/Web. |
| Launcher Native Linux | `scripts/linuxOS-run.py`, `run/linuxOS-run.py`, `run/linux-nativeOS-run.py`, `run/run-linuxOS.py` | I due launcher diretti condividono risoluzione root, scelta profilo, caricamento `project.json`, build layout, variabili Cargo/log e delega all'helper `build/linux-native-cargo.py`. | `scripts/linuxOS-run.py` è un thin wrapper che delega a `run/linuxOS-run.py`; `linux-nativeOS-run.py` ha una CLI/exec differente; `run-linuxOS.py` è il launcher desktop completo e aggiunge build, verifica dell'eseguibile, desktop entry e registrazione KDE. |
| Launcher Web | `run/run-webOS.py`, `run/webOS-run.py`, `run/run-webOS-macos.sh` | Selezione profilo, verifica Trunk/WASM, health check, ciclo di vita del backend, gestione del processo Trunk e log. | Layout di build, binario backend, creazione processi e stream differiscono tra Linux/macOS e Windows. Le task VS Code usano Python su Linux, Bash con wrapper Bash moderno su macOS e PowerShell su Windows. |
| Wrapper Bash moderno | `lib/with-modern-bash.sh`, `lib/with-modern-bash.py` | Individuazione Homebrew Bash, verifica major almeno 4 e inoltro degli argomenti. | Lo script shell è ancora il bootstrap usato dalle task VS Code; la versione Python ha 8/8 test unitari e integrazione macOS con Bash Homebrew 5.3.20, ma non è stata sostituita nel flusso task. |
| Conversioni Native/iOS/macOS | `run/run-macOS.sh` + `run/run-macOS.py`; `run/run-iOS.sh` + `run/run-iOS.py`; updater macOS shell/Python | Le coppie hanno responsabilità corrispondenti e possono essere sottoposte a confronto di comportamento e contratti. | Native macOS Python è l'entrypoint operativo e Bash è legacy; iOS Bash resta il riferimento operativo e Python ha 23 test predisposti ma non eseguiti su macOS; l'updater macOS è invocato dalle task VS Code tramite Python. Non rimuovere i file shell senza verificare tutti i consumer e la parità runtime. |

## Componenti già condivisi correttamente

- `tools.common.project_config` centralizza il caricamento/validazione di `project.json`; `resolve_build_layout_path` evita che i launcher ricostruiscano autonomamente i percorsi.
- `workspace-startup.py` seleziona le operazioni in base all'host e delega la preparazione directory a `setup-build.py`; la pulizia macOS resta specifica.
- `run-androidOS.py` delega il flusso a `tools/android/app-test-runner/app-test-runner.py`: non duplica lifecycle, build, installazione, test o cleanup.
- L'updater Linux e quello macOS devono restare adattatori distinti: APT e Homebrew hanno comandi, inventari e policy differenti. Non è emersa una ragione sufficiente per unificarli.

## Criteri per un eventuale refactoring

1. **Configuratori OAuth:** primo candidato per una libreria Python condivisa limitata alle primitive pure di validazione e scrittura staged. I percorsi, la lettura del contenuto esistente e la protezione dei file devono restare adapter espliciti. I test devono mantenere le differenze attuali di BOM/newline e i requisiti POSIX/ACL.
2. **Launcher Native Linux:** valutare se mantenere un solo nucleo d'invocazione con due CLI sottili oppure eliminare un entrypoint soltanto dopo aver verificato chiamanti, task, guide e test. Il launcher desktop KDE rimane distinto.
3. **Launcher Web:** condividere, se opportuno, il lifecycle backend/Trunk; non accorpare in un'unica implementazione i dettagli del processo Windows, i percorsi di build e le differenze sul backend locale.
4. **Script shell/Python:** rimuovere una variante soltanto dopo il cambio di tutti i consumer, test di regressione e prova runtime sul target reale. Un test unitario simulato non sostituisce la verifica dell'host o del dispositivo.

### Nota sul launcher Web macOS

`run-webOS-macos.sh` assegna `HOST_OS=macos`, ma contiene anche un ramo condizionale per `HOST_OS=linux` che non può essere raggiunto da questo launcher, già vincolato a Darwin. È codice morto da valutare in una manutenzione dedicata; non è stato modificato in questo audit.

## Decisione

L'audit conferma opportunità di riuso nelle primitive dei configuratori OAuth e nell'orchestrazione dei launcher, ma non dimostra che le implementazioni debbano diventare un singolo script multipiattaforma. Le differenze di storage, permessi, processo, build e flusso iOS sono requisiti effettivi, non duplicazioni.

**Stato:** ricognizione iniziale completata; nessun refactoring eseguito. Ogni modifica al codice dovrà essere un intervento separato, con perimetro, consumer, test e verifica runtime specifici.
