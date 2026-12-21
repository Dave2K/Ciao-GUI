# Visual Studio Code

**Ambito:** configurazioni versionate in .vscode, estensioni raccomandate, task, avvio e debug.  
**Fonte di verità:** .vscode/extensions.json, .vscode/settings.json, .vscode/tasks.json e .vscode/launch.json.

## 1. Aprire il workspace corretto

Aprire in VS Code il **file workspace versionato** corrispondente al sistema operativo, non la cartella del repository con **File > Apri cartella**:

- Kubuntu/Linux: `Ciao-GUI.Kubuntu.code-workspace`
- Windows: `Ciao-GUI.Windows.code-workspace`
- macOS: `Ciao-GUI.macOS.code-workspace`

I tre file si trovano nella root del repository e dichiarano `.` come cartella di lavoro: in questo modo VS Code apre la root di Ciao-GUI applicando anche le esclusioni e le impostazioni specifiche della piattaforma.

Ogni host apre il proprio clone locale indipendente. Le root correnti sono:

| Host | Root del clone |
|---|---|
| Kubuntu | `/home/davide/My_Workspace/repos/Ciao-GUI` |
| Windows | `C:\Users\Davide\Desktop\repos\Ciao-GUI` |
| macOS | `/Volumes/My_Workspace/repos/Ciao-GUI` |

I workspace e gli script usano percorsi relativi alla root del clone. Il percorso macOS sotto `/Volumes/My_Workspace` ospita il clone macOS e non è la working tree condivisa usata nella vecchia configurazione SMB.

I tre cloni sono sincronizzati tramite il remote GitHub sul branch `da-sistemare`; un pull su un host non aggiorna automaticamente gli altri.

## 2. Estensioni raccomandate

Il file .vscode/extensions.json propone queste estensioni:

| ID estensione | Utilizzo |
|---|---|
| `openai.chatgpt` | Codex di OpenAI: agente di programmazione nell'editor per chat, modifica, revisione e anteprima delle modifiche |
| rust-lang.rust-analyzer | Analisi del codice Rust, diagnostica e supporto Cargo |
| Slint.slint | Evidenziazione e supporto ai file UI Slint |
| vadimcn.vscode-lldb | Debug nativo Rust tramite CodeLLDB |
| ms-vscode.wasm-dwarf-debugging | Supporto ai simboli DWARF per il debug WebAssembly |

VS Code mostra le raccomandazioni quando si apre il repository. Il file elenca suggerimenti: non installa automaticamente le estensioni.

Su macOS, se il controllo ambiente segnala che la CLI `code` non è disponibile, l'estensione può comunque essere installata e usata dall'interfaccia grafica. Per rendere disponibile il comando e consentire allo script di elencare le estensioni, aprire la Command Palette (`⌘⇧P`) ed eseguire **Shell Command: Install 'code' command in PATH**. Aprire poi un nuovo terminale e verificare con `code --version` e `code --list-extensions`.

Per usare Codex, installare l'estensione ufficiale [Codex – OpenAI's coding agent](https://marketplace.visualstudio.com/items?itemName=OpenAI.chatgpt) (`openai.chatgpt`) e accedere con il proprio account ChatGPT. Codex è incluso anche nei piani Free e Go, con limiti d'uso variabili; **Codex Cloud** non è incluso nei piani Free e Go. L'estensione IDE è il client locale e non richiede Codex Cloud. Riferimenti: [guida ufficiale Codex per IDE](https://developers.openai.com/codex/ide) e [disponibilità per piano ChatGPT](https://help.openai.com/it-it/articles/11369540-using-codex-with-your-chatgpt-plan).

Per il debug Web la configurazione usa anche il debugger Chrome di VS Code, con tipo pwa-chrome. È necessario avere un browser Chrome/Chromium compatibile installato.

## 3. Apertura del workspace e rust-analyzer

Aprire direttamente in Visual Studio Code il file workspace versionato relativo all'host:

- Kubuntu/Linux: `Ciao-GUI.Kubuntu.code-workspace`
- Windows: `Ciao-GUI.Windows.code-workspace`
- macOS: `Ciao-GUI.macOS.code-workspace`

Gli script `vscodeOS-run.sh` e `vscodeOS-run.ps1` non fanno più parte del progetto: non sono necessari per aprire VS Code e non devono essere richiamati. VS Code eredita l'ambiente dal processo che lo avvia; non esiste più un launcher del repository che imposti `CARGO_TARGET_DIR` per l'intero processo.

I tre file workspace (Kubuntu, Windows e macOS) impostano `rust-analyzer.cargo.targetDir` sulla sottodirectory `rust-analyzer` del target Native del rispettivo host. Le task e gli script impostano `CARGO_TARGET_DIR` per ciascuna piattaforma. `.cargo/config.toml` fornisce soltanto un fallback per i comandi manuali. L'impostazione `rust-analyzer.statusBar.showStatusBar: always` mantiene visibile l'indicatore dell'estensione anche quando il file attivo non è Rust. L'impostazione condivisa `cargo.automaticCheck: false` disabilita il controllo Cargo automatico dell'estensione Cargo; i controlli e le build restano disponibili tramite le task esplicite del progetto. Queste impostazioni rendono esplicita la destinazione e la visibilità dell'indicatore, ma non dimostrano da sole che il server sia avviato o funzionante.

## 4. Task disponibili

Le task sono definite in .vscode/tasks.json e usano la root del workspace come directory corrente. Le destinazioni Cargo sono configurate separatamente per Linux, Windows e macOS.

### Preparazione e manutenzione

| Task | Funzione |
|---|---|
| `Ciao-GUI: prepara directory build` | Esegue lo script setup-build appropriato all'host; crea soltanto le directory previste |
| `23 CONTROL - Controllo ambiente` | Esegue i controlli non modificativi disponibili per il sistema |
| `30 UPDATE - Aggiorna ambiente` | Richiama lo script di aggiornamento dell'host; esegue le operazioni previste dallo script e può richiedere elevazione dei privilegi |

All'apertura di un file `.code-workspace` viene avviata automaticamente soltanto la task **Ciao-GUI: prepara directory build** (`runOn: folderOpen`). Per consentire l'esecuzione, `.vscode/settings.json` imposta `task.allowAutomaticTasks: on`: nelle versioni recenti di VS Code (da 1.109) l'esecuzione dei task automatici è disabilitata per impostazione predefinita. Il workspace deve inoltre essere considerato attendibile da VS Code; i task automatici non vengono eseguiti in un workspace non attendibile. La task crea le directory previste e non compila né avvia l'applicazione. Inoltre, `cargo.automaticCheck: false` impedisce all'estensione Cargo di lanciare il proprio `cargo check` automatico all'apertura. La task **Ciao-GUI: build desktop Debug** resta riservata al pre-launch della configurazione Debug desktop, quando l'utente avvia esplicitamente il debug. Non occorre ripetere la preparazione dopo ogni pull. Le task di controllo e aggiornamento sono distinte: il controllo non installa o aggiorna componenti, l'aggiornamento modifica gli strumenti dichiarati nella guida Toolchain.

L'autorizzazione richiesta da VS Code per consentire i task automatici va concessa separatamente nelle installazioni/ambienti VS Code usati sui diversi host: la configurazione versionata non sostituisce il consenso locale. Procedura: **Attività: Gestisci attività automatiche** → **Consenti attività automatiche nella cartella**; quindi ricaricare o riaprire il workspace. Stato operativo registrato al 21 dicembre 2026: Kubuntu/Linux già autorizzato e provato; Windows autorizzato dall'utente e messaggi di avvio osservati nel terminale integrato; macOS ancora da autorizzare/verificare. Su Windows l'utente ha osservato prima l'avvio di Cargo e poi i messaggi `CIAO-GUI WORKSPACE STARTUP | STEP 1/2` e `STEP 2/2`. Questa evidenza riguarda l'avvio della sequenza workspace, non certifica build o test multipiattaforma.

### Desktop Native

| Task | Funzione |
|---|---|
| `Ciao-GUI: build desktop Debug` | Compila il binario Native Debug; è nascosta nei normali elenchi e viene usata dal preLaunchTask del debugger |
| `01 RUN - Desktop Debug` | Compila e avvia Native in Debug senza collegare CodeLLDB |
| `02 RUN - Desktop Release` | Compila e avvia Native in Release senza collegare CodeLLDB |

Le task impostano CARGO_TARGET_DIR e CIAO_GUI_LOG_DIR nelle directory Native dell'host. I log di esecuzione desktop finiscono in `build/{host}/native/logs/{debug,release}`. La task build desktop Debug non avvia l'applicazione.

### Web

| Task | Funzione |
|---|---|
| `03 RUN - Web Debug` | Avvia Trunk in Debug con simboli DWARF e server locale |
| `04 RUN - Web Release` | Avvia Trunk in Release e il server locale |

Sono task background. Il server ascolta su 127.0.0.1:8080 e resta attivo finché la task non viene interrotta. Le cache Cargo e la directory dist sono specifiche dell'host.

### Mobile

| Task | Host | Funzione |
|---|---|---|
| `05 RUN - Android (Kubuntu)` | Kubuntu/Linux | Compila, installa e avvia l'app su emulatore o dispositivo |
| `06 RUN - iOS Debug (macOS)` | macOS | Compila Debug e apre Xcode per il debug con LLDB |
| `07 RUN - iOS Release (macOS)` | macOS | Compila Release e installa sul simulatore o dispositivo selezionato |

Le task Android e iOS dichiarano esplicitamente errore sugli host non previsti. L'attività iOS Debug apre Xcode: il debugger LLDB è gestito da Xcode, non dalla configurazione launch.json di VS Code. La task iOS Release non avvia automaticamente l'app su un dispositivo fisico.

### Test e controlli locali

| Task | Funzione |
|---|---|
| `20 CONTROL - Test ciao-core` | Esegue i test unitari e i doc-test del crate condiviso ciao-core |
| `21 CONTROL - Check Native` | Esegue `cargo check` del package ciao-gui-native sull'host corrente |
| `24 CONTROL - Test Cloud Native` | Esegue i test del package Native, inclusi i test caratterizzanti del provider Cloud |
| `25 CONTROL - Test Cloud Web` | Esegue i test del backend Web, inclusi i contratti HTTP e i controlli di sicurezza |
| `22 CONTROL - Verifica test e check Rust` | Esegue in sequenza le quattro task precedenti |

La task aggregativa 22 verifica test e compilazione dei package interessati. **Il suo nome non implica che sia stata eseguita una modularizzazione**: i test Cloud sono controlli sul comportamento esistente e non trasformano la proposta architetturale Cloud in un obiettivo obbligatorio del branch. Il controllo non sostituisce le build e le verifiche pratiche dei target multipiattaforma.

## 5. Configurazioni di debug

Il file .vscode/launch.json definisce due configurazioni.

### Ciao-GUI: Debug desktop (CodeLLDB)

- Tipo: lldb.
- Pre-launch: Ciao-GUI: build desktop Debug.
- Programma: binario Native Debug nella directory build dell'host.
- Directory corrente: root del repository.
- Terminale: integrato in VS Code.
- Sorgenti: Rust.

Il package Cargo si chiama ciao-gui-native, mentre il target eseguibile desktop è ciao-gui. Il percorso del binario cambia per sistema operativo: Linux usa `build/linux/native/cargo/debug/ciao-gui`, Windows usa `build/windows/native/cargo/debug/ciao-gui.exe` e macOS usa `build/macos/native/cargo/debug/ciao-gui`.

La configurazione avvia il binario in Debug e non ferma l'esecuzione all'ingresso del processo. Per usare i breakpoint, aprire la vista Run and Debug e selezionare la configurazione desktop.

### Ciao-GUI: Debug Web (Chrome + DWARF)

- Tipo: pwa-chrome.
- Pre-launch: `03 RUN - Web Debug`.
- URL: http://127.0.0.1:8080.
- Web root: sources/apps/web.
- DWARF: abilitato.

La task pre-launch avvia Trunk Debug. Quando il server è pronto, VS Code avvia Chrome e collega il debugger. La configurazione è destinata al debug del WebAssembly tramite i simboli DWARF; l'estensione wasm-dwarf-debugging è raccomandata dal repository.

## 6. Come lanciare task e debug

- Per eseguire una task: aprire la Command Palette, scegliere Tasks: Run Task e selezionare l'etichetta esatta.
- Per avviare un debug: aprire Run and Debug, scegliere la configurazione e premere F5.
- Per interrompere un server Web: interrompere la relativa task background dal terminale Tasks.
- Per il debug iOS: eseguire la task iOS Debug e continuare l'esecuzione e i breakpoint nella finestra Xcode.

Le task non sostituiscono gli script del repository: richiamano gli stessi script o eseguono comandi Cargo con gli stessi percorsi di output.

## 7. Configurazioni presenti e assenti

Il repository contiene `.vscode/settings.json` con impostazioni condivise non legate a un percorso macchina-specifico. Le preferenze personali dell'utente e le configurazioni personali del debugger vanno mantenute localmente, senza introdurre percorsi macchina-specifici nel repository.

Task e configurazioni di debug sono strumenti locali. La loro presenza documenta la configurazione, ma non dimostra che siano state eseguite con successo su tutti i sistemi.

## 8. Manutenzione

Quando si modifica `.vscode/tasks.json`, `.vscode/launch.json` o `.vscode/settings.json`:
1. aggiornare questa guida e mantenere esatti i nomi delle task;
2. verificare che i percorsi CARGO_TARGET_DIR corrispondano alla struttura di build;
3. verificare le sezioni windows, osx e linux;
4. mantenere esplicite e limitate le dipendenze `dependsOn` delle task aggregate;
5. distinguere sempre tra task di build, avvio, test, controllo ambiente e aggiornamento ambiente.
