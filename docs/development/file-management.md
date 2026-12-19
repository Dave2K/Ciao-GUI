# Gestione dei file e dell'area di lavoro

Per il ruolo dei tre sistemi, i percorsi effettivi e l'ordine di lavoro condiviso, vedere anche [Ambienti di sviluppo](environments.md).

## Principio fondamentale

Il repository contiene soltanto file sorgente e file di progetto versionati. Tutti gli output di compilazione, le cache degli strumenti e i risultati temporanei di packaging devono rimanere nella directory locale `build/Ciao-GUI-build`.

Non clonare il repository una seconda volta dentro le VM Windows o macOS. Le tre installazioni accedono allo stesso albero dei sorgenti tramite la condivisione configurata sull'host.

## Percorsi operativi

Questi sono i percorsi dell'area di lavoro usati negli ambienti correnti e da ripristinare dopo la reinstallazione:

| Ambiente | Repository | Directory build sorella |
|---|---|---|
| Kubuntu | /home/davide/My_Workspace/Ciao-GUI | /home/davide/My_Workspace/Ciao-GUI/build/Ciao-GUI-build |
| Windows VM | W:\Ciao-GUI | W:\Ciao-GUI\build\Ciao-GUI-build |
| macOS VM | /Volumes/My_Workspace/Ciao-GUI | /Volumes/My_Workspace/Ciao-GUI/build/Ciao-GUI-build |

I percorsi devono risolvere alla stessa area condivisa. Se una lettera di unità o un volume non è montato, non avviare build e non creare un repository alternativo sul disco interno della VM.

## Regole per i file

- Sorgenti, manifest Cargo, asset originali, configurazioni e documentazione restano in Ciao-GUI.
- Cache Cargo, distribuzione Trunk, progetto/DerivedData Xcode, bundle macOS, output Gradle/JNI Android, staging e log restano in build/Ciao-GUI-build. Ogni target ha una radice autonoma; Web resta sotto l'host compilatore.
- Il repository non deve contenere cartelle target, dist o DerivedData generate.
- Non trasferire manualmente binari o cache da una piattaforma all'altra.
- Non riutilizzare una cache Cargo tra Linux, Windows e macOS.
- Non sincronizzare o versionare build/Ciao-GUI-build con Git.
- Non spostare la cartella build mentre Cargo, Trunk, Xcode o l'emulatore Android stanno compilando.

## Condivisioni delle VM

La directory condivisa viene montata con percorsi diversi nei sistemi guest. Kubuntu è la sorgente dell'area di lavoro; Windows vi accede tramite il volume W: e macOS tramite /Volumes/My_Workspace. Il montaggio effettivo deve essere controllato prima di aprire il repository.

Non confondere W: con vecchie mappature di prova come Z:. Una lettera di unità può essere riutilizzata da altri share e non è una prova che punti al repository corretto. In Windows verificare che W:\Ciao-GUI contenga Cargo.toml, Cargo.lock e la stessa revisione mostrata su Kubuntu. Su macOS verificare che /Volumes/My_Workspace/Ciao-GUI sia il volume condiviso atteso.

### Git e permessi sul mount SMB macOS

Sul mount SMB macOS può esporre i file con il bit eseguibile attivo anche quando l'indice Git li registra come 100644. Il risultato può essere un working tree con decine o centinaia di file segnalati come modificati, pur senza differenze di contenuto. Verificare prima con git diff --summary e confrontare gli hash dei contenuti; non scartare né ripristinare i file sulla sola base del numero di modifiche.

Per questo repository condiviso è prevista la configurazione:

~~~bash
git config --local core.filemode false
~~~

La configurazione --local risiede in .git/config, che è condiviso tramite SMB: vale quindi anche quando Git viene usato da Kubuntu o Windows sulla stessa working tree. Git ignorerà le variazioni del bit eseguibile rilevate dal filesystem; per registrare intenzionalmente una modifica del modo eseguibile usare git update-index --chmod=+x -- percorso o git update-index --chmod=-x -- percorso. Il controllo ambiente macOS verifica la configurazione, ma non la imposta automaticamente.

### Normalizzazione dei terminatori di riga tra Windows, Kubuntu e macOS

Il repository usa `.gitattributes` per normalizzare i file di testo a LF sia nell'indice Git sia nei working tree. I file binari vengono lasciati invariati. `.editorconfig` e `.vscode/settings.json` impostano LF anche per il salvataggio dei file dagli editor.

Questa regola evita che il passaggio tra Windows e Linux trasformi interi file da LF a CRLF e li presenti come modifiche locali. Non sostituisce la configurazione dei permessi sul mount SMB macOS descritta sopra: sono due problemi distinti.

Per diagnosticare il formato effettivo usare:

~~~bash
git ls-files --eol
git check-attr text eol -- sources/apps/native/src/lib.rs sources/apps/native/ui/main.slint scripts/linuxOS-run.sh
~~~

Con gli attributi applicati, i file di testo devono riportare `attr/text eol=lf`; il working tree normalizzato deve risultare `w/lf`. Non creare commit delle sole modifiche di fine riga. Se `git diff --ignore-space-at-eol --stat` non mostra differenze e `git diff --summary` non mostra cambi di modalità, le modifiche locali possono essere ripristinate dal contenuto già registrato nell'indice prima di aggiornare il branch.

## Operazioni Git

Il normale flusso è:

1. aggiornare main sul repository condiviso;
2. controllare che il working tree sia pulito prima di pull o merge;
3. eseguire git pull sul repository condiviso;
4. riaprire o ricaricare il workspace nelle altre VM se necessario.

Il pull modifica i file versionati in Ciao-GUI, non la directory locale `build/Ciao-GUI-build`. Per questo motivo non si deve rieseguire la preparazione dopo ogni pull.

Dopo una nuova installazione del PC, una nuova area di lavoro o la ricreazione della directory build, eseguire lo script setup-build appropriato. Lo script verifica la root, controlla i collegamenti simbolici nei percorsi attesi e crea solo le directory mancanti.

## Vecchie directory

Le vecchie strutture, per esempio build/Ciao-GUI-build/cargo, build/Ciao-GUI-build/web, build/Ciao-GUI-build/logs, linux/android e macos/ios, non vengono più usate dai nuovi script. Possono essere ancora presenti da compilazioni precedenti; non cancellarle senza aver verificato che non contengano dati da conservare.

Il setup corrente non le cancella e non ne migra il contenuto. Non eliminarle in blocco: prima verificare che non contengano l'unica copia di un file che si intende conservare e che non siano usate da processi ancora attivi. La nuova struttura è descritta in build-artifacts.md.
