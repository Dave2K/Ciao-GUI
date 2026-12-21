# Gestione dei file e delle aree di lavoro

Per il ruolo dei tre sistemi, i percorsi effettivi noti e le regole Git, vedere anche [Ambienti di sviluppo](environments.md).

## Principio fondamentale

Il progetto dispone di tre cloni Git locali indipendenti: uno su Kubuntu/Linux, uno nella VM Windows e uno nella VM macOS. Tutti puntano alla stessa repository remota GitHub, ma ciascun clone ha la propria directory `.git`, working tree e directory locale `build/`.

Il repository contiene soltanto file sorgente e file di progetto versionati. Tutti gli output di compilazione, le cache degli strumenti e i risultati temporanei di packaging restano nella directory locale `build`, esclusa da Git.

## Percorsi operativi

| Ambiente | Repository locale | Directory build |
|---|---|---|
| Kubuntu | `/home/davide/My_Workspace/repos/Ciao-GUI` | `/home/davide/My_Workspace/repos/Ciao-GUI/build` |
| Windows VM | `C:\Users\Davide\Desktop\repos\Ciao-GUI` | `C:\Users\Davide\Desktop\repos\Ciao-GUI\build` |
| macOS VM | `/Volumes/My_Workspace/repos/Ciao-GUI` | `/Volumes/My_Workspace/repos/Ciao-GUI/build` |

Questi sono i percorsi assoluti attuali dei tre cloni. Gli script e le task usano percorsi relativi al workspace, ma la documentazione operativa riporta qui le root effettive.

## Regole per i file

- Sorgenti, manifest Cargo, asset originali, configurazioni e documentazione restano nella root del clone.
- Cache Cargo, distribuzione Trunk, progetto/DerivedData Xcode, bundle macOS, output Gradle/JNI Android, staging e log restano nella directory locale `build/`.
- Il repository non deve contenere cartelle `target`, `dist` o `DerivedData` generate fuori da `build/`.
- Non trasferire manualmente binari o cache da una piattaforma all'altra.
- Non riutilizzare una cache Cargo tra Linux, Windows e macOS.
- Non sincronizzare o versionare `build/` con Git.
- Non spostare la cartella `build/` mentre Cargo, Trunk, Xcode o l'emulatore Android stanno compilando.

## Terminatori di riga

Il repository usa `.gitattributes` per normalizzare i file di testo a LF nell'indice Git e nei working tree. `.editorconfig` e `.vscode/settings.json` impostano LF anche per il salvataggio dagli editor.

Per diagnosticare il formato effettivo usare:

~~~bash
git ls-files --eol
git check-attr text eol -- sources/apps/native/src/lib.rs sources/apps/native/ui/main.slint scripts/run/run-linuxOS.sh
~~~

Con gli attributi applicati, i file di testo devono riportare `attr/text eol=lf`; il working tree normalizzato deve risultare `w/lf`. Non creare commit delle sole modifiche di fine riga.

## Operazioni Git

Le tre copie locali si sincronizzano esclusivamente tramite il remote GitHub e il branch operativo `da-sistemare`:

1. controllare `git status --short --branch`;
2. prima di aggiornare, salvaguardare eventuali modifiche locali;
3. recuperare gli aggiornamenti remoti con pull fast-forward;
4. dopo le modifiche, eseguire i test pertinenti, creare un commit e inviarlo al remote;
5. sugli altri host, recuperare i commit tramite Git.

Non aggiornare `main` come ramo operativo e non usare la condivisione di filesystem per trasferire le modifiche. Un pull su un clone non aggiorna automaticamente gli altri cloni.

La preparazione della directory `build/` va eseguita dopo il clone iniziale o quando la directory viene ricreata. Non occorre ripeterla dopo un normale pull.
