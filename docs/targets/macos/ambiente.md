# Ambiente — macOS

**Ruolo:** VM macOS per Native desktop, host di build iOS e sviluppo/test Web.

La root del clone locale è mantenuta esclusivamente in [Workspace e sincronizzazione Git](../../comuni/workspace-e-sincronizzazione.md).

## Guide operative

- [Toolchain](toolchain.md)
- [Build Native macOS](build.md)
- [Testing Native macOS](testing.md)
- [iOS](../ios/README.md)
- [Web](../web/README.md)

## Nuova installazione — bootstrap dell'host

Questa sezione si applica a una VM/macchina macOS appena installata o priva dell'ambiente di sviluppo. **La task 30 UPDATE non è un installer iniziale:** richiede che siano già disponibili Homebrew, Rustup/Cargo, il repository e Xcode completo.

1. **Apple Command Line Tools.** Nel Terminale eseguire `xcode-select --install` e completare l'installazione proposta da macOS. Le Command Line Tools forniscono Git e gli strumenti di compilazione di base. Se Xcode completo è già installato, include le proprie Command Line Tools e non è necessario installare separatamente il pacchetto.
2. **Xcode completo.** Installare Xcode da un canale ufficiale Apple (App Store oppure [Apple Developer Downloads](https://developer.apple.com/download/all/)). Ciao-GUI richiede Xcode completo: le sole Command Line Tools non forniscono tutti gli strumenti Xcode e Simulator necessari. Aprire Xcode almeno una volta e completare l'installazione dei componenti richiesti. Selezionare la toolchain e accettare la licenza:

   ```bash
   sudo xcode-select --switch /Applications/Xcode.app/Contents/Developer
   sudo xcodebuild -license accept
   xcode-select -p
   xcodebuild -version
   xcrun simctl list devices available
   ```

   Se Xcode è installato in un percorso diverso, adattare il percorso passato a `xcode-select --switch`.
3. **Homebrew.** Installare il package manager dalla [procedura ufficiale](https://brew.sh/). Su Apple Silicon il prefisso predefinito è `/opt/homebrew`. Al termine applicare al profilo della shell le istruzioni `brew shellenv` mostrate dall'installer, aprire un nuovo Terminale e verificare con `brew --version`. Le Command Line Tools devono essere disponibili per compilare eventuali formule da sorgente.
4. **Rustup e Cargo.** Installare Rust con la [procedura ufficiale rustup](https://rust-lang.org/install/):

   ```bash
   curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
   source "$HOME/.cargo/env"
   rustup --version
   cargo --version
   ```

   Se il terminale viene riaperto dopo l'installazione, non è necessario eseguire nuovamente `source`.
5. **Visual Studio Code.** Scaricare la versione macOS adatta ad Apple Silicon dalla [pagina ufficiale](https://code.visualstudio.com/docs/setup/mac), aprire il DMG e spostare l'app in `/Applications`. In VS Code eseguire dalla Command Palette (Cmd+Shift+P) il comando **Shell Command: Install 'code' command in PATH**, quindi riaprire il Terminale e verificare `code --version`. Il comando `code` è necessario affinché la task 30 possa gestire le estensioni.
6. **Repository e workspace.** Clonare/sincronizzare Ciao-GUI seguendo la procedura e il percorso canonici in [Workspace e sincronizzazione Git](../../comuni/workspace-e-sincronizzazione.md), quindi aprire `Ciao-GUI.macOS.code-workspace` in VS Code.
7. **Aggiornamento dei componenti di progetto.** Solo dopo aver completato i prerequisiti precedenti eseguire la task VS Code **30 UPDATE - Verifica e aggiorna ambiente**.

Le versioni di Xcode e di macOS vanno scelte in base alla compatibilità ufficiale Apple con la versione del sistema guest e con i dispositivi/runtime da usare. La task 30 verifica Xcode ma non lo installa.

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
