# Ripristino dell'ambiente da zero

Questa guida descrive l'ordine di lavoro per riprendere Ciao-GUI dopo la formattazione del PC o la ricostruzione delle VM. Le procedure sono pensate per ricreare l'ambiente, non per migrare vecchie cache.

## 1. Ripristinare prima l'area condivisa

La struttura prevista è una sola area di lavoro condivisa, accessibile dai tre sistemi:

| Sistema | Root repository |
|---|---|
| Kubuntu | /home/davide/My_Workspace/repos/Ciao-GUI |
| Windows VM | W:\repos\Ciao-GUI |
| macOS VM | /Volumes/My_Workspace/repos/Ciao-GUI |

Ripristinare prima il disco/volume condiviso e i relativi mount o mapping. In ogni sistema controllare che la root contenga Cargo.toml, Cargo.lock, README.md e la cartella apps. Le tre posizioni devono riferirsi agli stessi file, non a cloni indipendenti.

La directory Ciao-GUI-build è una directory sorella nella stessa area di lavoro. Non collocare il repository né le build dentro il disco locale di Windows/macOS guest.

## 2. Installare gli strumenti di base

Seguire la guida [Toolchain e dipendenze](toolchains.md). L'ordine corretto è:

1. sistema operativo e dipendenze native;
2. Git e VS Code;
3. Rustup, stable Rust, componenti rustfmt/clippy;
4. target Rust richiesti dal sistema;
5. strumenti Web (Trunk 0.22.2);
6. Android SDK Platform 37 (Preview), Build-Tools 36.0.0, NDK r30 LTS, JDK 17 e cargo-apk2 1.5.0 su Kubuntu;
7. Xcode completo, XcodeGen e target iOS su macOS; per installare/debuggare dispositivi iOS 15 usare Xcode 26.6.

Non installare componenti di una piattaforma in una VM diversa da quella prevista dalla matrice. Windows non è l'ambiente Android/iOS del progetto.

## 3. Recuperare il repository

Il repository è Dave2K/Ciao-GUI e il ramo di lavoro condiviso è main.

Se l'area condivisa non contiene ancora il repository, clonarlo una sola volta dalla posizione Kubuntu prevista:

~~~bash
cd /home/davide/My_Workspace/repos
git clone https://github.com/Dave2K/Ciao-GUI.git
cd Ciao-GUI
git switch main
git pull --ff-only origin main
~~~

Se la cartella esiste già, non clonare sopra e non cancellarla. Verificare prima il remote, il ramo e lo stato:

~~~bash
git -C /home/davide/My_Workspace/repos/Ciao-GUI remote -v
git -C /home/davide/My_Workspace/repos/Ciao-GUI branch --show-current
git -C /home/davide/My_Workspace/repos/Ciao-GUI status --short --branch
~~~

Non eseguire pull se il working tree contiene modifiche non comprese o non salvate.

Windows e macOS devono aprire la stessa root condivisa. Non eseguire un secondo git clone nelle VM.

## 4. Creare Ciao-GUI-build

Dopo il clone iniziale, eseguire una sola volta lo script del sistema operativo in uso.

Kubuntu/macOS:

~~~bash
cd /home/davide/My_Workspace/repos/Ciao-GUI
bash scripts/setup-build.sh
~~~

Windows PowerShell:

~~~powershell
Set-Location W:\repos\Ciao-GUI
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/setup-build.ps1
~~~

Gli script validano che la cartella corrente sia la root Ciao-GUI con Cargo.toml e Cargo.lock. Calcolano la directory sorella Ciao-GUI-build, creano la struttura prevista per Linux, Windows, macOS, Android, iOS e Web e non eliminano o spostano file.

La stessa operazione è disponibile in VS Code con la task Ciao-GUI: prepara directory build.

### È necessario ripeterlo dopo ogni pull?

No. Il pull aggiorna i file del repository; Ciao-GUI-build è esterna al repository e non viene rimossa da Git. Ripetere il setup è necessario solo dopo una nuova installazione, dopo avere ricreato la directory di build o dopo una modifica deliberata allo schema. È idempotente: se le directory esistono già, le lascia intatte.

## 5. Configurare rust-analyzer

La directory usata da rust-analyzer è distinta dalle cache delle build normali. In VS Code, aprire **Preferences: Open User Settings (JSON)** su ogni sistema e impostare il percorso relativo al workspace corrispondente:

Kubuntu:

~~~json
{
  "rust-analyzer.cargo.targetDir": "../Ciao-GUI-build/linux/rust-analyzer"
}
~~~

Windows:

~~~json
{
  "rust-analyzer.cargo.targetDir": "../Ciao-GUI-build/windows/rust-analyzer"
}
~~~

macOS:

~~~json
{
  "rust-analyzer.cargo.targetDir": "../Ciao-GUI-build/macos/rust-analyzer"
}
~~~

Se sono già presenti altre impostazioni utente, aggiungere soltanto la proprietà, non sostituire l'intero file. Riavviare rust-analyzer o VS Code dopo la modifica. Per estensioni, task e configurazioni di debug vedere [Visual Studio Code](vscode.md).

Per comandi Cargo lanciati manualmente dalla shell, impostare CARGO_TARGET_DIR alla cache host-specific. Non eseguire cargo build/test/check con la destinazione predefinita dentro il repository condiviso.

## 6. Primo controllo dopo l'installazione

Da Kubuntu:

~~~bash
cd /home/davide/My_Workspace/repos/Ciao-GUI
CARGO_TARGET_DIR="../Ciao-GUI-build/linux/native/cargo" cargo test --locked -p ciao-core
CARGO_TARGET_DIR="../Ciao-GUI-build/linux/native/cargo" cargo check --locked -p ciao-gui-native
~~~

Da Windows:

~~~powershell
Set-Location W:\repos\Ciao-GUI
$env:CARGO_TARGET_DIR = 'W:\repos\Ciao-GUI-build\windows\native\cargo'
cargo test --locked -p ciao-core
cargo check --locked -p ciao-gui-native
~~~

Da macOS:

~~~bash
cd /Volumes/My_Workspace/repos/Ciao-GUI
CARGO_TARGET_DIR="../Ciao-GUI-build/macos/native/cargo" cargo test --locked -p ciao-core
CARGO_TARGET_DIR="../Ciao-GUI-build/macos/native/cargo" cargo check --locked -p ciao-gui-native
~~~

Questi sono controlli Cargo; non sostituiscono la build iOS, Android o Web. Per le verifiche complete consultare la guida Test e verifiche locali, ancora pianificata e indicata nell'[indice documentazione](../README.md), insieme alle guide di piattaforma quando disponibili.

## 7. Riprendere lo sviluppo

- Aprire la root Ciao-GUI in VS Code.
- Controllare che il ramo sia main e il working tree pulito.
- Attendere il completamento del caricamento Cargo e rust-analyzer prima di avviare build.
- Usare le task/script previsti per l'host.
- Aggiornare Cargo.lock intenzionalmente e non rimuoverlo: le build Trunk e le task Cargo usano --locked.

## Cose da non fare

- Non eseguire gli script prepare-build.sh e prepare-build.ps1: sono stati rimossi perché usavano il vecchio schema.
- Non eseguire script di pulizia generici trovati in vecchie note o backup.
- Non cancellare l'intera Ciao-GUI-build per risolvere un errore di permessi.
- Non copiare artefatti binari da Windows a macOS/Linux o viceversa.
- Non usare più una directory Web comune per i tre sistemi.
- Non creare cloni aggiuntivi del repository nelle VM.
