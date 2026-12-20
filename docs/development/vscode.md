# Visual Studio Code

**Ambito:** configurazioni versionate in .vscode, estensioni raccomandate, task, avvio e debug.  
**Fonte di verità:** .vscode/extensions.json, .vscode/settings.json, .vscode/tasks.json e .vscode/launch.json.

## 1. Aprire il workspace corretto

Aprire in VS Code il **file workspace versionato** corrispondente al sistema operativo, non la cartella del repository con **File > Apri cartella**:

- Kubuntu/Linux: `Ciao-GUI.Kubuntu.code-workspace`
- Windows: `Ciao-GUI.Windows.code-workspace`
- macOS: `Ciao-GUI.macOS.code-workspace`

I tre file si trovano nella root del repository e dichiarano `.` come cartella di lavoro: in questo modo VS Code apre la root di Ciao-GUI applicando anche le esclusioni e le impostazioni specifiche della piattaforma.

Percorsi correnti della root:
- Kubuntu: `/home/davide/My_Workspace/repos/Ciao-GUI`
- Windows VM: `W:\\Ciao-GUI`
- macOS VM: `/Volumes/My_Workspace/Ciao-GUI`

Il repository condiviso è una sola working tree. Prima di cambiare branch, aggiornare Git o modificare sorgenti da un altro sistema, coordinare l'operazione e verificare che non siano in corso build sulle altre VM.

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

## 3. Avvio VS Code e cache rust-analyzer per host

La directory di output di rust-analyzer è interna al repository, sotto `build/target/rust-analyzer`, ed è condivisa tra gli host. La configurazione condivisa in `.vscode/settings.json` imposta:

```json
{
  "rust-analyzer.cargo.targetDir": true
}
```

Con `targetDir: true`, rust-analyzer usa una sottodirectory `rust-analyzer` della directory Cargo indicata da `CARGO_TARGET_DIR`. Il launcher del progetto imposta questa variabile sulla directory Cargo condivisa:

| Sistema | CARGO_TARGET_DIR ereditata da VS Code | Output rust-analyzer |
|---|---|---|
| Kubuntu/Linux | `build/target` | `build/target/rust-analyzer` |
| Windows | `build/target` | `build/target/rust-analyzer` |
| macOS | `build/target` | `build/target/rust-analyzer` |

La directory `build/target` è condivisa tra gli host: non eseguire contemporaneamente build o processi Cargo/Trunk/Xcode/Gradle da sistemi diversi. Le task di build impostano esplicitamente lo stesso `CARGO_TARGET_DIR`; il launcher prepara l'ambiente ereditato da rust-analyzer.

### Avvio su Kubuntu e macOS

Chiudere prima tutte le finestre e i processi di Visual Studio Code. Dalla root del repository avviare:

```bash
clear
cd ~/My_Workspace/repos/Ciao-GUI
bash scripts/vscodeOS-run.sh
```

Su macOS:

```bash
clear
cd /Volumes/My_Workspace/Ciao-GUI
bash scripts/vscodeOS-run.sh
```

### Avvio su Windows

Chiudere prima tutte le finestre e i processi di Visual Studio Code. Da PowerShell:

```powershell
Clear-Host
Set-Location 'W:\\Ciao-GUI'
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/vscodeOS-run.ps1
```

I launcher verificano che VS Code sia chiuso, controllano la directory di build predisposta dallo script setup e avviano il file workspace versionato corretto per l'host, con l'ambiente necessario a rust-analyzer. Se rilevano un'istanza già attiva, si fermano senza chiuderla: VS Code riutilizza infatti l'ambiente della prima istanza e una nuova finestra non acquisirebbe in modo affidabile le variabili del launcher.

Non avviare il progetto dal collegamento grafico o dal comando `code` ordinario quando si vuole usare questa configurazione di rust-analyzer. Usare il launcher dopo aver chiuso tutte le istanze VS Code. La CLI `code` deve essere disponibile nel PATH; su macOS abilitarla dalla Command Palette come descritto sopra.

## 4. Task disponibili

Le task sono definite in .vscode/tasks.json e usano la root del workspace come directory corrente. Le destinazioni Cargo sono configurate separatamente per Linux, Windows e macOS.

### Preparazione e manutenzione

| Task | Funzione |
|---|---|
| `Ciao-GUI: prepara directory build` | Esegue lo script setup-build appropriato all'host; crea soltanto le directory previste |
| `23 CONTROL - Controllo ambiente` | Esegue i controlli non modificativi disponibili per il sistema |
| `30 UPDATE - Aggiorna ambiente` | Richiama lo script di aggiornamento dell'host; richiede la conferma esplicita prevista dallo script |

La task **Ciao-GUI: prepara directory build** è configurata per essere eseguita all'apertura del workspace (`runOn: folderOpen`). Al primo avvio VS Code può chiedere di autorizzare le attività automatiche: consentirle per permettere la creazione idempotente di `build`. La stessa task resta disponibile manualmente dopo un clone o quando la directory build viene ricreata. Non occorre ripeterla dopo ogni pull. Le task di controllo e aggiornamento sono distinte: il controllo non installa o aggiorna componenti, l'aggiornamento modifica gli strumenti dichiarati nella guida Toolchain.

### Desktop Native

| Task | Funzione |
|---|---|
| `Ciao-GUI: build desktop Debug` | Compila il binario Native Debug; è nascosta nei normali elenchi e viene usata dal preLaunchTask del debugger |
| `01 RUN - Desktop Debug` | Compila e avvia Native in Debug senza collegare CodeLLDB |
| `02 RUN - Desktop Release` | Compila e avvia Native in Release senza collegare CodeLLDB |

Le task impostano CARGO_TARGET_DIR e CIAO_GUI_LOG_DIR nelle directory Native dell'host. I log di esecuzione/debug desktop finiscono in `{host}/native/logs`. La task build desktop Debug non avvia l'applicazione.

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

Il package Cargo si chiama ciao-gui-native, mentre il target eseguibile desktop è ciao-gui. Il percorso del binario cambia per sistema operativo: Linux usa linux/native/cargo/debug/ciao-gui, Windows usa windows/native/cargo/debug/ciao-gui.exe e macOS usa macos/native/cargo/debug/ciao-gui.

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

Non è definita una pipeline GitHub Actions: task e debug sono strumenti locali. La presenza di una task o di una launch configuration documenta la configurazione, ma non dimostra che sia stata eseguita con successo su tutti i sistemi.

## 8. Manutenzione

Quando si modifica `.vscode/tasks.json`, `.vscode/launch.json` o `.vscode/settings.json`:
1. aggiornare questa guida e mantenere esatti i nomi delle task;
2. verificare che i percorsi CARGO_TARGET_DIR corrispondano alla struttura di build;
3. verificare le sezioni windows, osx e linux;
4. mantenere esplicite e limitate le dipendenze `dependsOn` delle task aggregate;
5. distinguere sempre tra task di build, avvio, test, controllo ambiente e aggiornamento ambiente.
