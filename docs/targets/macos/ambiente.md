# Ambiente — macOS

**Ruolo:** VM macOS per Native desktop, host di build iOS e sviluppo/test Web.

La root del clone locale è mantenuta esclusivamente in [Workspace e sincronizzazione Git](../../comuni/workspace-e-sincronizzazione.md).

## Guide operative

- [Toolchain](toolchain.md)
- [Build Native macOS](build.md)
- [Testing Native macOS](testing.md)
- [iOS](../ios/README.md)
- [Web](../web/README.md)

## Installazione iniziale dell'ambiente

Il progetto **non dispone di un installer o di una procedura automatizzata di bootstrap per macOS**. La predisposizione iniziale di una VM/macchina nuova non è stata progettata né implementata: non esistono task o script Ciao-GUI che installino da zero l'intero ambiente di sviluppo.

L'unico flusso di gestione dell'ambiente macOS implementato è la task VS Code **30 UPDATE - Verifica e aggiorna ambiente**. Questa task opera su un host già predisposto e richiede che siano già disponibili Xcode completo, Homebrew, Rustup/Cargo, Visual Studio Code, il comando `code` e il clone del repository. Non sostituisce un installer iniziale e non prepara da sola un host vuoto.

L'eventuale realizzazione di un installer iniziale macOS è fuori dal perimetro attuale e verrà considerata soltanto su richiesta esplicita; non costituisce un'attività pianificata o un TODO operativo.

## Aggiornamenti ordinari di macOS e delle applicazioni

Gli aggiornamenti del sistema operativo e delle applicazioni installate sono distinti dall'aggiornamento delle dipendenze di sviluppo Ciao-GUI.

| Ambito | Gestione |
|---|---|
| macOS, aggiornamenti di sicurezza e componenti di sistema | **Impostazioni di Sistema → Generali → Aggiornamento Software**. Da qui si controllano gli aggiornamenti disponibili e le opzioni automatiche. Questo percorso è distinto dall'accesso all'App Store. |
| App installate dall'App Store | **App Store → Aggiornamenti**. La gestione dipende dall'Apple Account usato per acquisire le app. Se l'accesso allo Store nella VM non funziona, questi aggiornamenti restano da gestire quando l'accesso sarà ripristinato; la task 30 non li sostituisce. |
| App installate da DMG/PKG o dal sito del produttore | Usare l'aggiornatore integrato nell'app oppure il download ufficiale del produttore. Per esempio, Visual Studio Code dispone del proprio meccanismo di aggiornamento automatico. |
| App e strumenti installati tramite Homebrew | Gestione tramite Homebrew. La task 30 aggiorna soltanto le formule dichiarate da Ciao-GUI, non tutte le formule o le applicazioni presenti sul Mac. |
| Dipendenze di sviluppo Ciao-GUI | Task **30 UPDATE**, secondo la configurazione macOS in `project.json`. |

Il fatto che l'accesso all'App Store restituisca un errore non dimostra che anche **Aggiornamento Software** sia bloccato: verificare i due servizi separatamente. Non considerare gli aggiornamenti delle app App Store completati finché lo Store non conferma l'operazione.

## Verifica e aggiornamento ambiente Ciao-GUI

La task unica `30 UPDATE - Verifica e aggiorna ambiente` usa `scripts/setup/update-environment-macos.py`. Esegue una diagnostica iniziale, aggiorna i componenti selezionati in `project.json` e ripete la verifica finale. La diagnostica iniziale descrive lo stato precedente alle correzioni; l'esito finale determina il risultato della procedura. Il parametro `--verbose` mostra l'output completo dei comandi. Non esistono script o task autonomi `check-environment`; `update-environment-macos.sh` resta legacy e non è invocato dalla task.

La task gestisce, in base alla configurazione attiva:

- formule Homebrew di progetto: Bash, Python, XcodeGen, ios-deploy, OpenSSL e Python 3.14 per l'ambiente Web E2E;
- Rust stable, componenti rustfmt/clippy, target WebAssembly e target Rust iOS per dispositivo e simulatore coerenti con l'architettura dell'host;
- Trunk;
- virtualenv isolato per Playwright e browser Chromium;
- estensioni VS Code dichiarate dal progetto, quando la CLI `code` è disponibile.

**Prerequisiti che la task non installa:** Homebrew stesso, Rustup/Cargo, Xcode completo e VS Code. Xcode viene verificato tramite `xcode-select -p`, non installato né aggiornato. La task non aggiorna macOS, le app App Store, tutte le applicazioni installate o tutte le formule Homebrew.

## Regole

- Usare il workspace `Ciao-GUI.macOS.code-workspace`.
- Usare Xcode completo; la sola Command Line Tools non basta.
- Distinguere test macOS desktop, iOS Simulator e iPhone reale.
- Tenere `build/` locale alla VM.
