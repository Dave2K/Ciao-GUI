# Problemi trasversali

Voci che coinvolgono più target o non sono attribuibili a un solo target. Le voci specifiche sono nei rispettivi `targets/{target}/problemi.md`.

## K04 — Native: gestione errori e logging end-to-end

- **Creato:** non ricostruibile.
- **Ultimo aggiornamento:** 2026-12-21 17:14.
- **Cronologia introdotta:** 2026-12-21 17:14.
- **Stato:** TESTATO.
- **Target:** Linux e Android; estensione agli altri target Native.
- **Gravità/Priorità:** S3/P2.
- **Problema:** gestione Native degli errori e logging non verificata end-to-end su tutti i target.
- **Prossimo passo:** confermare visivamente il MessageBox su Linux e provare un guasto filesystem controllato; poi verificare separatamente gli altri target. I test già superati non vanno ripetuti.
- **Cronologia:** 2026-12-21 17:14 — Assistente: voce separata dal registro misto; timestamp di registrazione introdotto, data originaria non ricostruibile.

## K05 — To Do: scrollbar non raggiunge sempre il fine corsa

- **Creato:** non ricostruibile.
- **Ultimo aggiornamento:** 2026-12-21 17:14.
- **Cronologia introdotta:** 2026-12-21 17:14.
- **Stato:** DA SISTEMARE.
- **Target:** Native e Web; target esatto da riprodurre.
- **Gravità/Priorità:** S3/P2.
- **Problema:** la scrollbar non raggiunge sempre il fine corsa.
- **Prossimo passo:** riprodurre con gruppi e attività numerosi; verificare separatamente ogni target interessato.
- **Cronologia:** 2026-12-21 17:14 — Assistente: voce separata dal registro misto; timestamp di registrazione introdotto, data originaria non ricostruibile.

## K06 — Avvio backend Google Drive Web su macOS

- **Creato:** non ricostruibile.
- **Ultimo aggiornamento:** 2026-12-21 17:14.
- **Cronologia introdotta:** 2026-12-21 17:14.
- **Stato:** DA SISTEMARE.
- **Target:** macOS / Web.
- **Gravità/Priorità:** S3/P2.
- **Problema:** Google Drive Web non viene avviato dallo script macOS.
- **Prossimo passo:** integrare l'avvio del backend locale nello script macOS e provare OAuth/import/export.
- **Cronologia:** 2026-12-21 17:14 — Assistente: voce separata dal registro misto; timestamp di registrazione introdotto, data originaria non ricostruibile.

## K09 — Tastiera e focus non uniformi

- **Creato:** non ricostruibile.
- **Ultimo aggiornamento:** 2026-12-21 17:14.
- **Cronologia introdotta:** 2026-12-21 17:14.
- **Stato:** DA VERIFICARE.
- **Target:** Native e Web.
- **Gravità/Priorità:** S3/P3.
- **Problema:** comportamento di tastiera e focus non uniforme.
- **Prossimo passo:** verificare Tab/Shift+Tab, Invio/Spazio, Esc, focus iniziale e ripristino nelle modali, separatamente per target.
- **Cronologia:** 2026-12-21 17:14 — Assistente: voce separata dal registro misto; timestamp di registrazione introdotto, data originaria non ricostruibile.

## K10 — Layout responsive Native incompleto

- **Creato:** non ricostruibile.
- **Ultimo aggiornamento:** 2026-12-21 17:14.
- **Cronologia introdotta:** 2026-12-21 17:14.
- **Stato:** DA VERIFICARE.
- **Target:** Native — Linux, Windows, macOS, Android e iOS.
- **Gravità/Priorità:** S3/P3.
- **Problema:** copertura responsive Native incompleta.
- **Prossimo passo:** completare la matrice di dimensioni e orientamenti, registrando separatamente i target realmente provati.
- **Cronologia:** 2026-12-21 17:14 — Assistente: voce separata dal registro misto; timestamp di registrazione introdotto, data originaria non ricostruibile.

## K11 — Importazione To Do non verificata su tutti i target

- **Creato:** non ricostruibile.
- **Ultimo aggiornamento:** 2026-12-21 17:14.
- **Cronologia introdotta:** 2026-12-21 17:14.
- **Stato:** DA VERIFICARE.
- **Target:** Windows, macOS, Android, iOS e Web; Linux già confermato.
- **Gravità/Priorità:** S3/P3.
- **Problema:** importazione To Do con conferma/sostituzione non verificata su tutti i target.
- **Prossimo passo:** verificare selezione file, sostituzione archivio e import Google Drive separatamente per ogni target non ancora confermato.
- **Cronologia:** 2026-12-21 17:14 — Assistente: voce separata dal registro misto; timestamp di registrazione introdotto, data originaria non ricostruibile.

## K14 — Estensione Python mancante in Visual Studio Code

- **Creato:** 2026-12-22.
- **Ultimo aggiornamento:** 2026-12-22.
- **Stato:** DA SISTEMARE.
- **Target:** strumenti di sviluppo condivisi (Linux, Windows e macOS).
- **Gravità/Priorità:** S4/P3.
- **Problema:** l'estensione ufficiale Python di Microsoft per Visual Studio Code (`ms-python.python`) non è inclusa nelle estensioni raccomandate e gestite dal repository.
- **Prossimo passo:** aggiungere `ms-python.python` a `.vscode/extensions.json` e agli elenchi di controllo/installazione degli script di aggiornamento ambiente per i sistemi supportati; verificare che VS Code la rilevi correttamente.

## K15 — Provenienza delle task VS Code non visibile all'avvio

- **Creato:** 2026-12-29.
- **Ultimo aggiornamento:** 2026-12-29.
- **Stato:** IN VERIFICA CI.
- **Target:** strumenti VS Code condivisi e workspace Linux/macOS.
- **Gravità/Priorità:** S3/P2.
- **Problema:** all'avvio di una task VS Code il terminale mostra il titolo (`label`), ma non il file JSON che la definisce. Le task sono distribuite tra `.vscode/tasks.json`, `Ciao-GUI.Linux.code-workspace` e `Ciao-GUI.macOS.code-workspace`; non è quindi immediato identificare la sorgente della task eseguita.
- **Correzione applicata:** tutte le label riportano il percorso esatto del file sorgente come prefisso, quindi la riga di avvio del terminale mostra insieme file e titolo. Aggiornati i riferimenti `dependsOn`, `preLaunchTask` e i test che individuano le task. Il validatore ora rifiuta label il cui prefisso non corrisponde al file che le contiene.
- **Verifica automatica:** test repository, dipendenze cross-file e label delle task aggiornati; la CI esegue il validatore nello step `test-runner` su Linux e macOS.
- **Stato residuo:** IN VERIFICA CI sul nuovo SHA. La conferma visiva nell'interfaccia VS Code non è simulabile in Actions; la configurazione delle label e i relativi riferimenti sono coperti dai test automatici.
- **Cronologia:** 2026-12-29 — label, dipendenze, launch config, validatore e test aggiornati; in attesa di Actions.

## K17 — Raccomandazioni VS Code duplicate tra project.json e extensions.json

- **Creato:** 2026-12-29.
- **Ultimo aggiornamento:** 2026-12-29.
- **Stato:** IN VERIFICA CI.
- **Target:** configurazione VS Code e updater Linux/macOS.
- **Gravità/Priorità:** S3/P2.
- **Problema:** gli stessi ID di estensione erano mantenuti sia in `.vscode/extensions.json` sia in `execution.environment.shared.vscode_extensions` di `project.json`. Gli updater Linux e macOS leggevano `project.json` mentre VS Code usa `.vscode/extensions.json`, consentendo divergenze tra raccomandazioni e aggiornamento automatico.
- **Correzione applicata:** `.vscode/extensions.json` è l'unica fonte degli ID. Il lettore condiviso `load_vscode_extensions()` valida e carica le raccomandazioni; entrambi gli updater lo usano. Rimossi `vscode_extensions` da `project.json` e dallo schema.
- **Verifica automatica:** test del lettore comune per file mancante, JSON non valido, ID vuoti e duplicati; test degli updater Linux/macOS sulla lista canonica. CI in attesa.
- **Stato residuo:** IN VERIFICA CI.
- **Cronologia:** 2026-12-29 — unica fonte canonica introdotta e lettori Linux/macOS allineati.

## K16 — Startup condiviso esegue la pulizia esclusiva macOS su ogni host

- **Creato:** 2026-12-29.
- **Ultimo aggiornamento:** 2026-12-29.
- **Stato:** IN VERIFICA CI.
- **Target:** coordinatore workspace condiviso; Linux e macOS.
- **Gravità/Priorità:** S3/P2.
- **Problema:** `scripts/setup/workspace-startup.py` usa una sequenza fissa che esegue sempre `cleanup-macos-metadata.py`, anche quando VS Code apre il workspace Linux o Windows. La pulizia AppleDouble/Finder è specifica macOS, mentre `setup-build.py` è il passaggio condiviso e host-aware.
- **Correzione applicata:** `steps_for_system()` esegue `cleanup-macos-metadata.py` soltanto su Darwin e `setup-build.py` su Linux, Windows e macOS. Il coordinatore passa agli script indice e numero di step effettivi: il log `setup-build.py` è quindi `STEP 1/1` su Linux/Windows e `STEP 2/2` su macOS. Il coordinatore mantiene ordine e propagazione del primo errore.
- **Verifica automatica:** test unitari per Darwin/Linux/Windows verificano sequenza e numerazione dinamica. Il job macOS Web E2E esegue il coordinatore sul runner `macos-15`; il job Linux esistente lo esegue su Ubuntu.
- **Stato residuo:** IN VERIFICA CI sul nuovo SHA; non dichiarato risolto prima del PASS dei job Linux e macOS.
- **Cronologia:** 2026-12-29 — modifica del coordinatore, test e CI applicati; in attesa di verifica Actions.

## K18 — Updater Windows non consuma la configurazione centralizzata

- **Creato:** 2026-12-29.
- **Ultimo aggiornamento:** 2026-12-29.
- **Stato:** DA AFFRONTARE NELLA FASE WINDOWS.
- **Target:** Windows host / strumenti di sviluppo.
- **Gravità/Priorità:** S3/P2.
- **Problema:** `project.json` dichiara già le policy Windows per Python, Git, Visual Studio, Trunk e Playwright, ma la task VS Code `30 UPDATE - Verifica e aggiorna ambiente` richiama `scripts/setup/update-environment.ps1`, che non legge `project.json` e non esegue parsing JSON. Gli ID Winget, le soglie Python e parte dei parametri Visual Studio/Playwright sono mantenuti direttamente nel PowerShell. Il file contiene inoltre quattro blocchi di circa 239 righe quasi identici.
- **Conseguenza:** manifest e comportamento dell'updater possono divergere; `project.json` non è una fonte unica effettiva per Windows.
- **Verifica dell'audit:** scansione statica completa del PowerShell (1.260 righe): nessun riferimento a `project.json` o `ConvertFrom-Json`; il file ripete Python minimo `3.11.0`, Rust MSRV `1.95.0`, ID Winget `Python.Python.3.11` e `Git.Git`, mentre il manifest contiene gli stessi valori e ulteriori policy. La soglia Trunk `0.22.2` dichiarata nel manifest non viene verificata dal PowerShell, che controlla soltanto il formato della versione e installa la release stable più recente.
- **Prossimo passo:** nella fase Windows, introdurre un consumer verificabile delle dichiarazioni del manifest, eliminare i blocchi duplicati, coprire con test gli argomenti Winget/Visual Studio/Playwright/Trunk e completare una prova runtime sulla VM Windows.
- **Stato residuo:** nessuna modifica al codice Windows eseguita durante la fase macOS corrente. Audit e documentazione completati; centralizzazione Windows ancora da realizzare.
- **Cronologia:** 2026-12-29 — lacuna di centralizzazione accertata confrontando manifest, task VS Code e consumer PowerShell; dettaglio in [audit centralizzazione pacchetti](audit-centralizzazione-pacchetti.md).
