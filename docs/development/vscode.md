# Visual Studio Code

**Ambito:** configurazioni versionate in .vscode, estensioni raccomandate, task, avvio e debug.  
**Fonte di verità:** .vscode/extensions.json, .vscode/settings.json, .vscode/tasks.json e .vscode/launch.json.

## 1. Aprire il workspace corretto

Aprire in VS Code la directory radice del repository Ciao-GUI, non una sottocartella e non Ciao-GUI-build.

Percorsi correnti:
- Kubuntu: /home/davide/My_Workspace/repos/Ciao-GUI
- Windows VM: W:\repos\Ciao-GUI
- macOS VM: /Volumes/My_Workspace/repos/Ciao-GUI

Le configurazioni di VS Code risolvono i percorsi a partire dalla cartella radice del workspace; aprire la root è quindi necessario affinché i percorsi a script, manifest e directory build sorella si risolvano correttamente.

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

## 3. Directory esterna di rust-analyzer per host

VS Code non offre una configurazione stabile e documentata per assegnare valori diversi di una stessa impostazione in base al sistema operativo all'interno di `.vscode/settings.json`. Per evitare che il percorso host-specifico venga ignorato o che rust-analyzer ricada in `Ciao-GUI/target`, la directory di rust-analyzer va impostata una volta nelle **User Settings** di VS Code su ciascun sistema.

L'impostazione è `rust-analyzer.cargo.targetDir`. Accetta un percorso relativo alla root del workspace. Impostare il valore corrispondente all'host:

| Sistema | Valore da inserire nelle User Settings |
|---|---|
| Kubuntu/Linux | `../Ciao-GUI-build/linux/native/cargo/rust-analyzer` |
| Windows | `../Ciao-GUI-build/windows/native/cargo/rust-analyzer` |
| macOS | `../Ciao-GUI-build/macos/native/cargo/rust-analyzer` |

### Configurazione una tantum

1. Aprire VS Code.
2. Aprire la Command Palette e selezionare **Preferences: Open User Settings (JSON)**.
3. Aggiungere `rust-analyzer.cargo.targetDir` con il percorso relativo dell'host indicato nella tabella. Se esiste già, sostituire il valore.
4. Salvare e riavviare VS Code.

Esempio per Kubuntu/Linux:

```json
{
  "rust-analyzer.cargo.targetDir": "../Ciao-GUI-build/linux/native/cargo/rust-analyzer"
}
```

Dopo questa configurazione VS Code può essere aperto normalmente, anche dal collegamento grafico o con il comando `code`. La preferenza è locale all'utente e non viene condivisa nel repository; va quindi impostata separatamente su Kubuntu, Windows e macOS. Non aggiungere questa chiave alle Workspace Settings: una Workspace Setting avrebbe precedenza sulla User Setting e impedirebbe di usare il percorso specifico dell'host.

La directory risultante è esterna al repository e separata per sistema operativo. Le task di build continuano a impostare esplicitamente il proprio `CARGO_TARGET_DIR`; questa impostazione riguarda soltanto gli output di rust-analyzer.

### Launcher opzionali

I launcher `scripts/vscodeOS-run.sh` e `scripts/vscodeOS-run.ps1` restano disponibili per avviare VS Code con `CARGO_TARGET_DIR` valorizzata nell'ambiente del processo. Non sono necessari per la directory di rust-analyzer dopo aver configurato la User Setting descritta sopra.

## 4. Task disponibili

Le task sono definite in .vscode/tasks.json e usano la root del workspace come directory corrente. Le destinazioni Cargo sono configurate separatamente per Linux, Windows e macOS.

### Preparazione e manutenzione

| Task | Funzione |
|---|---|
| Ciao-GUI: prepara directory build | Esegue lo script setup-build appropriato all'host; crea soltanto le directory previste |
| Ciao-GUI: controllo ambiente | Esegue i controlli non modificativi disponibili per il sistema |
| Ciao-GUI: aggiorna ambiente | Richiama lo script di aggiornamento dell'host; richiede la conferma esplicita prevista dallo script |

La preparazione serve dopo il clone iniziale o quando la directory build viene ricreata, non dopo ogni pull. Le task di controllo e aggiornamento sono distinte: il controllo non installa o aggiorna componenti, l'aggiornamento modifica gli strumenti dichiarati nella guida Toolchain.

### Desktop Native

| Task | Funzione |
|---|---|
| Ciao-GUI: build desktop Debug | Compila il binario Native Debug; è nascosta nei normali elenchi e viene usata dal preLaunchTask del debugger |
| Ciao-GUI: run desktop Debug | Compila e avvia Native in Debug senza collegare CodeLLDB |
| Ciao-GUI: run desktop Release | Compila e avvia Native in Release senza collegare CodeLLDB |

Le task impostano CARGO_TARGET_DIR e CIAO_GUI_LOG_DIR nelle directory Native dell'host. I log di esecuzione/debug desktop finiscono in `{host}/native/logs`. La task build desktop Debug non avvia l'applicazione.

### Web

| Task | Funzione |
|---|---|
| Ciao-GUI: serve Web Debug | Avvia Trunk in Debug con simboli DWARF e server locale |
| Ciao-GUI: serve Web Release | Avvia Trunk in Release e il server locale |

Sono task background. Il server ascolta su 127.0.0.1:8080 e resta attivo finché la task non viene interrotta. Le cache Cargo e la directory dist sono specifiche dell'host.

### Mobile

| Task | Host | Funzione |
|---|---|---|
| Ciao-GUI: Android (Kubuntu) | Kubuntu/Linux | Compila, installa e avvia l'app su emulatore o dispositivo |
| Ciao-GUI: iOS Debug (script + Xcode) | macOS | Compila Debug e apre Xcode per il debug con LLDB |
| Ciao-GUI: iOS Release (script) | macOS | Compila Release e installa sul simulatore o dispositivo selezionato |

Le task Android e iOS dichiarano esplicitamente errore sugli host non previsti. L'attività iOS Debug apre Xcode: il debugger LLDB è gestito da Xcode, non dalla configurazione launch.json di VS Code. La task iOS Release non avvia automaticamente l'app su un dispositivo fisico.

### Test e controlli locali

| Task | Funzione |
|---|---|
| Ciao-GUI: test ciao-core | Esegue i test unitari e i doc-test del crate condiviso ciao-core |
| Ciao-GUI: check Native | Esegue cargo check del package ciao-gui-native sull'host corrente |
| Ciao-GUI: verifica modularizzazione | Esegue in sequenza test ciao-core e check Native |

La verifica modularizzazione è un controllo mirato alla separazione del dominio condiviso e dell'app Native. **Non esegue il build Web, Android, iOS né una matrice completa di test multipiattaforma.** Le task Web restano indipendenti.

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
- Pre-launch: Ciao-GUI: serve Web Debug.
- URL: http://127.0.0.1:8080.
- Web root: apps/web.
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
2. verificare che i percorsi CARGO_TARGET_DIR corrispondano alla struttura di Ciao-GUI-build;
3. verificare le sezioni windows, osx e linux;
4. non aggiungere una dipendenza automatica tra task indipendenti, in particolare tra Web e il controllo di modularizzazione;
5. distinguere sempre tra task di build, avvio, test, controllo ambiente e aggiornamento ambiente.
