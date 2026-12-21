# Gestione degli aggiornamenti dell'ambiente

Questa pagina è la fonte comune per il comportamento della task `30 UPDATE - Verifica e aggiorna ambiente`. Gli script specifici per host applicano la stessa regola a tutti i componenti che installano, configurano o aggiornano.

## Regola obbligatoria

Per ogni componente gestito:
1. rilevare la versione installata (o constatare che manca);
2. interrogare la fonte ufficiale o il package manager per conoscere la versione disponibile;
3. confrontare le versioni e distinguere gli aggiornamenti reali dai componenti già aggiornati;
4. installare i componenti mancanti e aggiornare esclusivamente quelli per cui è disponibile una versione più recente;
5. non reinstallare, aggiornare o modificare componenti già aggiornati;
6. verificare la versione risultante e segnalare chiaramente componenti non verificabili o aggiornamenti falliti.

Non basta invocare un comando `upgrade` e lasciare al package manager la decisione: la procedura deve prima rilevare e mostrare gli aggiornamenti disponibili. Gli indici dei package manager possono essere sincronizzati per effettuare il confronto, ma ciò non autorizza aggiornamenti indiscriminati.

## Vincoli di versione

- **Versione mobile/fissa:** confrontare con la versione richiesta dalla documentazione o dalla configurazione del progetto. Installare la versione richiesta se manca o è diversa; non sostituirla con una versione più recente non compatibile.
- **Versione stabile corrente:** confrontare installata e ultima stabile disponibile e aggiornare soltanto se la seconda è più recente.
- **Componenti opzionali:** aggiornare soltanto se già gestiti/previsti dal target; installare se mancanti solo quando sono prerequisiti dichiarati.
- **Strumenti esterni con aggiornamento autonomo:** prima verificare la disponibilità effettiva dell'aggiornamento tramite il rispettivo canale. Se il canale non consente una verifica affidabile, non lanciare un aggiornamento alla cieca: segnalare il limite.

## Inventario dei componenti gestiti

| Host/target | Componenti da verificare |
|---|---|
| Tutti gli host desktop | Git; Rust stable tramite rustup; rustup; componenti Rust richiesti (rustfmt e clippy); target Rust richiesti; Cargo workspace e lockfile; Trunk 0.22.2; estensioni VS Code elencate nella configurazione del progetto |
| Kubuntu/Linux | Pacchetti APT esplicitamente richiesti dallo script; Python 3 e pip per E2E; Playwright nel virtualenv del progetto; Chromium Playwright; Android SDK Command-line Tools/CLI, Platform-Tools, Emulator, SDK Platform 37.0 Beta, Build-Tools 37.0.0, NDK 30.0.16248370; OpenJDK 17 |
| macOS | Homebrew; Bash Homebrew (>= 4); XcodeGen; ios-deploy; Python 3 e OpenSSL se richiesti dagli strumenti iOS; target Rust iOS per dispositivo e simulatore; Xcode e aggiornamenti macOS solo tramite verifica Apple, senza aggiornamento automatico indiscriminato |
| Windows | Python >= 3.11; pip; Playwright; Chromium Playwright; Git for Windows; Visual Studio Build Tools/Visual Studio, MSVC e Windows SDK; estensioni VS Code |
| Android | Gradle 9.3.1 con checksum SHA-256; Android Gradle Plugin 9.1.1 e dipendenze dichiarate dai file Gradle; JDK 17; NDK 30.0.16248370 e target Rust ABI selezionati |
| Web | Trunk 0.22.2; target Rust `wasm32-unknown-unknown`; dipendenze Cargo governate da `Cargo.lock` |

## Ambito e responsabilità

- I pacchetti APT sono limitati all'elenco esplicito dello script; non eseguire un aggiornamento generale della distribuzione.
- Homebrew può aggiornare soltanto le formule gestite dalla procedura.
- Rust stable può avanzare sul canale stable; Trunk, Gradle, AGP, NDK, JDK e Android SDK Platform rispettano invece i vincoli di versione sopra indicati.
- Playwright e Chromium devono restare coerenti: aggiornare il browser soltanto quando manca o quando la versione Playwright installata richiede un'altra revisione.
- Xcode/Windows SDK/Visual Studio e le estensioni VS Code devono essere controllati attraverso i rispettivi cataloghi prima di invocare l'aggiornamento.
- Le dipendenze applicative Rust/Gradle/Python dichiarate nei manifest e lockfile non vanno aggiornate in blocco da questa task: si aggiornano gli strumenti dell'ambiente, non le dipendenze del prodotto.

## Verifica

I controlli diagnostici iniziali e finali restano integrati negli script `update-environment`. Il riepilogo deve indicare, per ogni componente, versione installata, versione disponibile, azione eseguita oppure motivo per cui non è stato aggiornato. Gli aggiornamenti del sistema operativo restano esclusi.
