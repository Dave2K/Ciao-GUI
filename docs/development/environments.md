# Ambienti di sviluppo

**Ambito:** ruolo dei sistemi, area sorgenti condivisa e regole operative per lavorare sul repository.  
**Configurazione descritta:** percorsi e modalità previste per Kubuntu, VM Windows e VM macOS.

Per ricostruire gli host dopo una formattazione seguire [Ripristino completo dell'ambiente](recovery-from-zero.md). Prima di formattare, consultare [Backup e recupero dei dati locali](../operations/backup-and-recovery.md).

## 1. Architettura dell'area di lavoro

Il progetto usa **un solo repository Git** condiviso fra i tre sistemi. Kubuntu ospita l'area di lavoro principale; le VM Windows e macOS accedono alla stessa directory tramite i rispettivi mount.

| Sistema | Repository | Directory build locale |
|---|---|---|
| Kubuntu | /home/davide/My_Workspace/Ciao-GUI | /home/davide/My_Workspace/Ciao-GUI/build/Ciao-GUI-build |
| Windows VM | W:\Ciao-GUI | W:\Ciao-GUI\build\Ciao-GUI-build |
| macOS VM | /Volumes/My_Workspace/Ciao-GUI | /Volumes/My_Workspace/Ciao-GUI/build/Ciao-GUI-build |

I tre percorsi del repository devono mostrare gli stessi file e la stessa revisione Git. Non sono tre cloni: sono tre punti di accesso allo stesso albero di sorgenti.

La condivisione di rete e il mount devono essere attivi prima di aprire il progetto nelle VM. Non creare un clone alternativo sul disco interno di Windows o macOS quando il volume condiviso non è disponibile.

Per la struttura delle directory generate e la loro separazione per sistema operativo, vedere [Struttura degli artefatti](build-artifacts.md). Per le regole Git e i controlli sui mount, vedere [Gestione dei file](file-management.md).

## 2. Responsabilità dei sistemi

| Sistema | Attività previste | Strumenti specifici |
|---|---|---|
| Kubuntu | Sviluppo Native Linux, build e test Android, sviluppo Web, gestione principale del repository | Rust stable, toolchain Linux, Android SDK/NDK/JDK, Trunk, VS Code |
| VM Windows | Sviluppo e build Native Windows, sviluppo e debug Web | Rust MSVC, Visual Studio Build Tools e Windows SDK, Trunk, VS Code |
| VM macOS | Sviluppo e build Native macOS, build e debug iOS, sviluppo Web | Rust, Xcode, XcodeGen, toolchain iOS, Trunk, VS Code |

La matrice evita di duplicare toolchain non necessarie:
- le build Android previste dal progetto si eseguono su Kubuntu/Linux;
- le build iOS richiedono macOS e Xcode;
- Windows e macOS non devono installare Android Studio o l'NDK per le normali attività descritte dal progetto;
- tutte e tre le piattaforme possono lavorare sulla UI Web, ciascuna con la propria cache Cargo e la propria distribuzione Trunk.

Queste sono responsabilità previste dalla configurazione versionata e dagli script, non una dichiarazione che ogni build sia stata collaudata su una nuova installazione.

## 3. Regole per il repository condiviso

### Una sola working tree

Il repository condiviso contiene anche la directory .git. Di conseguenza:
- non eseguire operazioni Git concorrenti da più sistemi;
- completare pull, commit, checkout o merge prima di iniziare la stessa operazione da un'altra VM;
- non cambiare ramo mentre un'altra piattaforma sta compilando o modificando sorgenti;
- prima di un pull verificare che non ci siano modifiche locali non salvate;
- mantenere il flusso di lavoro sul ramo main, salvo una decisione esplicita diversa.

Un aggiornamento Git effettuato da un sistema diventa visibile agli altri perché i file sono condivisi. Non serve fare pull separati nelle VM.

### Verificare sempre il mount

Prima di aprire VS Code o lanciare una build:
1. controllare che il percorso previsto esista;
2. verificare che nella root siano presenti Cargo.toml, Cargo.lock, README.md e le directory apps, crates e scripts;
3. verificare che il remote Git e il ramo siano quelli attesi;
4. confrontare il commit HEAD con quello mostrato dagli altri sistemi, se vi sono dubbi.

Su Windows la lettera W: deve puntare alla condivisione del progetto: non assumere che una vecchia mappatura o una lettera riutilizzata sia corretta. Su macOS deve essere montato il volume My_Workspace previsto. Se il mount manca o mostra una directory vuota, fermarsi: non inizializzare un nuovo repository e non lanciare setup-build in un percorso sostitutivo.

### Scritture e build

Il repository condiviso contiene sorgenti, manifest, configurazioni, asset originali, script e documentazione. Le compilazioni devono scrivere nella directory locale `build/Ciao-GUI-build`.

Ogni host usa una propria directory Cargo e una propria cartella Trunk. Non condividere cache Cargo o output Web tra Linux, Windows e macOS. Non aprire la stessa cartella di build da più host e non eliminare cache mentre Cargo, Trunk, Xcode o un emulatore è in esecuzione.

## 4. Configurazione per host

### Kubuntu

Root del progetto:

~~~bash
cd /home/davide/My_Workspace/Ciao-GUI
~~~

Kubuntu è il sistema di riferimento per il repository e l'ambiente previsto per le build Android. Le task VS Code impostano le directory di output Linux; Android usa la radice autonoma `build/Ciao-GUI-build/android`. Il debug desktop Linux usa il binario sotto build/Ciao-GUI-build/linux/native/cargo.

### Windows VM

Root del progetto:

~~~powershell
Set-Location W:\Ciao-GUI
~~~

Prima di aprire il repository, verificare che W: sia il volume condiviso corretto. Per le build Native il terminale deve essere configurato per MSVC, in modo che cl.exe e link.exe siano disponibili. Le task VS Code usano `build/Ciao-GUI-build/windows` e invocano PowerShell per gli script Windows.

### macOS VM

Root del progetto:

~~~bash
cd /Volumes/My_Workspace/Ciao-GUI
~~~

Verificare che My_Workspace sia montato prima di usare VS Code o Xcode. macOS compila Native in `build/Ciao-GUI-build/macos/native`; iOS è un target autonomo e Xcode genera il progetto in `build/Ciao-GUI-build/ios/xcode/project`, usa DerivedData in `ios/xcode/DerivedData` e Cargo in `ios/cargo`. Le Release per iPhone fisico producono anche archivi in `ios/archive` e IPA in `ios/ipa`; Web usa `build/Ciao-GUI-build/macos/web`.

Il repository è esposto al guest tramite SMB (smbfs). Su questo mount macOS può presentare come eseguibili anche file che Git registra con modalità 100644; Git può quindi mostrare molti file modificati pur avendo contenuti identici. Dalla root del repository, impostare una sola volta:

~~~bash
git config --local core.filemode false
~~~

**Attenzione:** questa opzione è scritta in .git/config, che appartiene alla working tree condivisa. La configurazione è quindi visibile anche da Kubuntu e Windows, non è limitata al Mac. Non impostarla globalmente per tutti i repository. Con core.filemode=false Git non rileva automaticamente i successivi cambiamenti del bit eseguibile: per versionare intenzionalmente una modifica di modalità usare git update-index --chmod=+x -- percorso oppure git update-index --chmod=-x -- percorso, quindi verificare git diff --summary.

Lo script scripts/check-environment.sh verifica questa impostazione quando viene eseguito su macOS e il repository si trova effettivamente su smbfs; il controllo segnala un avviso e stampa il comando necessario, senza modificare la configurazione.

## 5. Dati locali e credenziali

La condivisione riguarda i sorgenti, non i dati privati delle applicazioni:
- l'archivio To Do Native resta nella directory dati dell'installazione;
- l'archivio To Do Web resta nel database IndexedDB dell'origine browser;
- i file di firma, i certificati, i provisioning profile e le credenziali restano nella piattaforma o nell'account che li gestisce;
- non aggiungere chiavi private, password, keystore personali o token al repository condiviso.

L'importazione/esportazione JSON è il meccanismo esplicito per trasferire un archivio To Do. Non c'è sincronizzazione automatica tra i tre sistemi.

## 6. Apertura e chiusura del lavoro

Procedura ordinaria:
1. assicurarsi che l'area condivisa sia montata;
2. verificare che il repository sia sulla revisione attesa e che il working tree non contenga modifiche inattese;
3. aprire in VS Code la root Ciao-GUI, non build/Ciao-GUI-build;
4. attendere che rust-analyzer completi il caricamento;
5. usare task e script coerenti con il sistema corrente;
6. fermare server Web, build o simulatori prima di scollegare il volume condiviso.

Per le estensioni, le task e le configurazioni di debug vedere [VS Code](vscode.md). Le procedure di compilazione e avvio sono descritte in [Build e avvio](build-and-run.md); per i test vedere [Test e verifiche locali](testing.md).

## 7. Stato delle verifiche

I percorsi e le regole di separazione sono documentati in base alla configurazione del progetto e alle informazioni operative correnti. Questa guida non certifica:
- che ogni mount venga ripristinato automaticamente dopo un riavvio;
- che tutti i filesystem condivisi abbiano prestazioni equivalenti a un disco locale;
- che ogni task o debugger funzioni già su una nuova installazione;
- che una build riuscita su un host garantisca la build sulle altre piattaforme.

Registrare eventuali differenze reali in modo riproducibile, indicando sistema, percorso, comando e risultato.
