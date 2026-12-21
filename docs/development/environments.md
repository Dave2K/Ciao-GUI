# Ambienti di sviluppo

**Ambito:** ruolo dei sistemi, repository locali indipendenti e regole operative per lavorare su Ciao-GUI.  
**Configurazione descritta:** Kubuntu/Linux host, VM Windows e VM macOS, tutti collegati alla stessa repository remota GitHub.

Per ricostruire gli host seguire [Ripristino completo dell'ambiente](recovery-from-zero.md). Prima di formattare, consultare [Backup e recupero dei dati locali](../operations/backup-and-recovery.md).

## 1. Architettura delle repository

Ogni piattaforma mantiene **una propria copia locale indipendente** della repository Git:

- Kubuntu/Linux: `/home/davide/My_Workspace/repos/Ciao-GUI`;
- Windows: `C:\Users\Davide\Desktop\repos\Ciao-GUI`;
- macOS: `/Volumes/My_Workspace/repos/Ciao-GUI`.

I tre cloni hanno lo stesso remote GitHub (`Dave2K/Ciao-GUI`) e lavorano sul branch operativo `da-sistemare`. Non sono mount della stessa directory e non condividono `.git`, working tree o directory `build/`.

Percorsi canonici dei tre cloni locali:

| Host | Root del clone locale |
|---|---|
| Kubuntu | `/home/davide/My_Workspace/repos/Ciao-GUI` |
| Windows | `C:\Users\Davide\Desktop\repos\Ciao-GUI` |
| macOS | `/Volumes/My_Workspace/repos/Ciao-GUI` |

Gli script e i workspace usano comunque percorsi relativi alla root del clone, così la configurazione resta portabile.

## 2. Responsabilità dei sistemi

| Sistema | Attività previste | Strumenti specifici |
|---|---|---|
| Kubuntu | Sviluppo Native Linux, build e test Android, sviluppo Web | Rust stable, toolchain Linux, Android SDK/NDK/JDK, Trunk, VS Code |
| VM Windows | Sviluppo e build Native Windows, sviluppo e debug Web | Rust MSVC, Visual Studio Build Tools e Windows SDK, Trunk, VS Code |
| VM macOS | Sviluppo e build Native macOS, build e debug iOS, sviluppo Web | Rust, Xcode, XcodeGen, toolchain iOS, Trunk, VS Code |

La matrice evita di duplicare toolchain non necessarie:
- le build Android previste dal progetto si eseguono su Kubuntu/Linux;
- le build iOS richiedono macOS e Xcode;
- Windows e macOS non devono installare Android Studio o l'NDK per le normali attività descritte dal progetto;
- tutte e tre le piattaforme possono lavorare sulla UI Web, ciascuna con la propria cache Cargo e la propria distribuzione Trunk.

Queste sono responsabilità previste dalla configurazione versionata e dagli script, non una dichiarazione che ogni build sia stata collaudata su una nuova installazione.

## 3. Regole Git e sincronizzazione

Ogni host opera esclusivamente sul proprio clone locale. Il flusso di sincronizzazione è Git:

1. controllare branch e working tree locale;
2. recuperare gli aggiornamenti remoti dal branch `da-sistemare` prima di iniziare un nuovo lavoro, quando necessario;
3. eseguire modifiche e test nel clone locale;
4. creare commit e inviarli al remote;
5. sugli altri host, recuperare i commit con pull fast-forward.

Non usare SMB, mount o cartelle condivise come meccanismo di sincronizzazione dei sorgenti. Non copiare manualmente file modificati da un clone all'altro. Non eseguire operazioni Git concorrenti sullo stesso clone; i cloni distinti possono avere working tree e cache indipendenti.

Prima di un pull verificare che la working tree locale non contenga modifiche da conservare. Non usare `reset --hard`, checkout distruttivi o pulizie generiche per risolvere divergenze senza aver prima salvaguardato le modifiche locali.

## 4. Configurazione per host

### Kubuntu

Root del progetto:

~~~bash
cd /home/davide/My_Workspace/repos/Ciao-GUI
~~~

Kubuntu è l'ambiente previsto per le build Android e per lo sviluppo Native Linux. Le task VS Code impostano le directory di output Linux; Android usa la radice autonoma `build/android`.

### Windows VM

Il clone locale Windows si trova in `C:\Users\Davide\Desktop\repos\Ciao-GUI`. Aprire il workspace da questa root. Non sostituire il clone con una directory di rete condivisa.

Per le build Native il terminale deve essere configurato per MSVC, in modo che `cl.exe` e `link.exe` siano disponibili. Le task VS Code usano `build/windows` e invocano PowerShell per gli script Windows.

### macOS VM

Il clone locale macOS si trova in `/Volumes/My_Workspace/repos/Ciao-GUI`. Aprire il workspace da questa root. Il percorso `/Volumes/My_Workspace` identifica il volume che ospita il clone macOS: non va confuso con il vecchio mount SMB usato in precedenza per condividere la working tree Kubuntu. Il clone macOS resta indipendente, con la propria directory `.git`.

macOS compila Native in `build/macos/native/cargo`; iOS usa `build/ios/xcode/project`, `build/ios/xcode/DerivedData` e `build/ios/cargo`. Web usa `build/macos/web`.

Le anomalie storiche di `core.filemode` osservate sul mount SMB non costituiscono più una configurazione richiesta per i cloni locali. Non applicare `core.filemode=false` come rimedio generale: verificare il filesystem locale e le modalità Git soltanto se emerge un problema reale.

## 5. Dati locali e credenziali

Le repository locali contengono sorgenti, manifest, configurazioni, asset originali, script e documentazione. Ogni host mantiene separatamente:
- la propria directory `build/`, esclusa da Git;
- le cache Cargo, Trunk, Gradle e Xcode;
- certificati, provisioning profile, keystore e credenziali locali;
- i dati applicativi To Do dell'installazione o dell'origine browser.

Non aggiungere chiavi private, password, keystore personali o token alla repository. L'importazione/esportazione JSON è il meccanismo esplicito per trasferire un archivio To Do; non c'è sincronizzazione automatica tra i tre sistemi.

## 6. Apertura e chiusura del lavoro

Procedura ordinaria:
1. verificare che il clone locale esista e appartenga a `Dave2K/Ciao-GUI`;
2. verificare il branch `da-sistemare` e lo stato Git;
3. sincronizzare tramite Git quando necessario;
4. aprire il workspace VS Code specifico dell'host;
5. attendere che rust-analyzer completi il caricamento;
6. usare task e script coerenti con il sistema corrente;
7. eseguire commit e push delle modifiche da condividere con gli altri host.

Per le estensioni, le task e le configurazioni di debug vedere [VS Code](vscode.md). Le procedure di compilazione e avvio sono descritte in [Build e avvio](build-and-run.md); per i test vedere [Test e verifiche locali](testing.md).

## 7. Stato delle verifiche

Questa guida descrive l'architettura prevista: tre cloni locali distinti, un solo remote GitHub e sincronizzazione tramite Git. Non certifica che ogni clone sia già installato o aggiornato in ogni VM, né che ogni task o debugger funzioni su una nuova installazione.

Registrare eventuali differenze reali indicando sistema, percorso locale, branch, comando e risultato.
