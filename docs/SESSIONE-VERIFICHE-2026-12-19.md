# Sessione temporanea — verifiche Ciao-GUI

> Documento di lavoro temporaneo. Da eliminare dal branch al termine delle verifiche e dopo aver trasferito altrove le eventuali informazioni da conservare.

## Contesto

- Repository: `Dave2K/Ciao-GUI`
- Branch: `feature/project-workspace-structure`
- Ambiente di test: Kubuntu
- Percorso locale usato dall'utente: `~/My_Workspace/repos/Ciao-GUI`
- Directory Cargo configurata: `build/target`
- Le modifiche al repository vengono effettuate direttamente su GitHub; non modificare localmente i file del repository.
- Non eseguire merge su `main` senza verifica completata e autorizzazione esplicita.

## Verifiche eseguite

### 20 CONTROL - Test ciao-core

Comando:
```bash
cargo test --locked -p ciao-core
```

Esito: **SUPERATO**

- 21 test unitari superati.
- 0 falliti, 0 ignorati.
- Doc-test: 0 test, esito regolare.
- Prima esecuzione completata in circa 3,81 secondi.
- Output prodotto sotto `build/target`.

### 21 CONTROL - Check Native

Comando:
```bash
cargo check --locked -p ciao-gui-native
```

Esito: **SUPERATO**

- Controllo di compilazione del crate `ciao-gui-native` completato.
- Nessun errore o warning riportato nel log condiviso.
- Profilo `dev` completato in circa 35,80 secondi.
- Output prodotto sotto `build/target`.

### 22 CONTROL - Verifica modularizzazione

Esito: **SUPERATO COME TASK AGGREGATIVO**

- Il task è definito in `.vscode/tasks.json` come task senza comando proprio, con `dependsOn` sui task 20 e 21 e `dependsOrder: "sequence"`.
- Il task 22 quindi non esegue un terzo controllo autonomo: orchestra in sequenza i due controlli già descritti.
- Entrambe le dipendenze sono state eseguite nuovamente e concluse correttamente:
  1. `cargo test --locked -p ciao-core`: 21 test superati, 0 falliti.
  2. `cargo check --locked -p ciao-gui-native`: completato correttamente.
- La rapidità della seconda esecuzione è dovuta alla cache Cargo.

**Limite della verifica:** il task 22, non avendo uno script o comando di analisi dedicato, non costituisce da solo una verifica strutturale completa della modularizzazione. Attesta il superamento dei due controlli che aggrega.

### 23 CONTROL - Controllo ambiente

Comando:
```bash
bash scripts/check-environment.sh
```

Esito finale: **SUPERATO**.

Riepilogo dell'ultima esecuzione, 19 dicembre 2026 alle 23:37:42 CET:
- **30 OK, 0 avvisi, 0 errori**.
- dpkg, APT, systemd, journal e pacchetti APT verificati.
- Android SDK, NDK r30, JDK 17, Android CLI, Platform 37.0, Build-Tools 37.0.0, ADB, Emulator, AVD `Medium_Phone_API_37.0` e target Rust Android presenti.
- Git 2.55.0, Rust/Cargo 1.100.1, stable, rustup 1.29.4, rustfmt, clippy, WASM, workspace/lock Cargo, Trunk 0.22.2 ed estensioni VS Code presenti.
- Nessuna unità systemd in stato `failed`.

Il controllo è non distruttivo e non installa, aggiorna, ripara o rimuove componenti.

### Diagnosi e risoluzione delle unità Snap obsolete

Il servizio Snap non era disabilitato:
- `snapd.service`: enabled e active;
- `snapd.socket`: attivo come trigger;
- `snap version`: snapd 2.78;
- i pacchetti Snap correnti erano installati e funzionanti.

Le cinque unità fallite facevano riferimento a revisioni Snap non più presenti sotto `/var/lib/snapd/snaps`:
- `snap-core24-2124.mount` (revisione corrente 2322);
- `snap-firefox-9036.mount` (9372);
- `snap-gnome\\x2d46\\x2d2404-168.mount` (188);
- `snap-snapd-28254.mount` (28332);
- `snap-thunderbird-1282.mount` (1359).

È stato verificato che i cinque fragment sotto `/etc/systemd/system/` erano file regolari riferiti alle revisioni obsolete. Sono stati rimossi esclusivamente quei cinque file; poi sono stati eseguiti `systemctl daemon-reload` e `systemctl reset-failed`. Esito immediato: `0 loaded units listed`. Il successivo task 23 ha confermato l'assenza di unità fallite. Nessun pacchetto Snap è stato rimosso e snapd è rimasto attivo e abilitato.

### 30 UPDATE - Aggiorna ambiente

Eseguito tramite il task VS Code richiesto, senza aggiornare Android:
- APT: nessun aggiornamento richiesto per i pacchetti gestiti;
- rustup 1.29.4 e Rust stable 1.100.1;
- rustfmt, clippy e target WASM presenti/aggiornati;
- Trunk 0.22.2 reinstallato e build release completata correttamente;
- estensioni VS Code richieste già installate;
- target Rust Android ARM64 e x86_64 presenti/aggiornati;
- nessun aggiornamento Android CLI o SDK deliberatamente eseguito.

Cargo ha segnalato che alcune dipendenze nel lockfile sono yanked (`pin-project-lite 0.2.17`, `serde_derive 1.0.229`, `serde_core 1.0.229`, `serde 1.0.229`); non hanno impedito il completamento. Il lockfile non è stato modificato.


## Stato complessivo

| Task | Stato |
|---|---|
| 20 CONTROL - Test ciao-core | SUPERATO |
| 21 CONTROL - Check Native | SUPERATO |
| 22 CONTROL - Verifica modularizzazione | SUPERATO (aggregativo; nessuna analisi strutturale autonoma) |
| 23 CONTROL - Controllo ambiente | SUPERATO (30 OK, 0 avvisi, 0 errori) |

## Prossimo passo

Eseguire l'audit strutturale della modularizzazione in sola lettura. Il task 22 è soltanto aggregativo e non sostituisce questo audit.

## Chiusura del documento

Questo file è solo un promemoria temporaneo della sessione. Quando le verifiche saranno concluse e lo stato sarà stato trasferito nel riepilogo di lavoro, eliminare questo file dal branch `feature/project-workspace-structure`. Non conservarlo nella versione finale del progetto.


## Audit strutturale della modularizzazione — prima lettura statica

Branch esaminato: \`feature/project-workspace-structure\`.

### Confini confermati

- \`ciao-core\` contiene le regole condivise di Ciao, Indovinello e To Do.
- \`ciao-i18n\` converte gli esiti e gli errori strutturati in messaggi.
- Native e Web hanno interfacce distinte e adattatori di persistenza separati.
- I flussi To Do Native e Web sono suddivisi in moduli per azioni, viste, storage, dialoghi/trasferimento e layout.

### Rilievi statici registrati nel registro canonico

1. **Concentrazione Cloud:** \`sources/apps/native/src/cloud/mod.rs\` (circa 34 KB) riunisce provider Google Drive, OAuth, token, portachiavi e adattamenti desktop/iOS/Android. Anche \`sources/apps/web-server/src/main.rs\` (circa 21 KB) riunisce listener/parsing HTTP, controlli origine/anti-CSRF, configurazione, portachiavi, OAuth e operazioni Drive. Da valutare una separazione interna per responsabilità, senza refactoring automatico.
2. **Duplicazione della normalizzazione To Do:** \`trim().to_lowercase()\` per individuare elementi duplicati è implementato in \`ciao-core\`, Native e Web. Da valutare un'API di dominio condivisa.
3. **Generazione ID nel dominio:** \`ciao-core/src/todo.rs\` usa \`SystemTime\` su Native e \`js_sys::Date/Math\` su WASM. Da valutare se mantenere la soluzione documentata o iniettare il generatore dagli adattatori.
4. **Documentazione incompleta:** la mappa dei moduli aveva percorsi duplicati \`sources/sources/\` e ometteva i moduli Cloud Native/Web. La guida è stata corretta sul branch di lavoro e il riferimento aggiornato al branch esaminato.

I rilievi sono osservazioni statiche: non dimostrano difetti runtime. Non è stato modificato codice applicativo.

### Prossimo passo

Completare l'audit dei confini e delle dipendenze dei moduli, poi definire per ogni rilievo se è sufficiente documentare la scelta attuale o se serve un refactoring mirato. Prima di ogni modifica al codice, definire il perimetro e i test necessari; tutte le modifiche continueranno a essere effettuate direttamente su GitHub.


### Progettazione della modularizzazione Cloud

È stato creato \`docs/architecture/cloud-modularization-plan.md\` con la struttura proposta per il provider Native e il backend Web, i confini di responsabilità, i contratti da preservare, la sequenza di migrazione e la matrice di verifica.

La proposta evita per ora un crate comune Native/Web e non introduce dipendenze. La facciata del provider Native resta stabile; il backend Web viene separato in configurazione, credenziali, OAuth, Drive, API e trasporto HTTP.

La verifica statica non ha rilevato test inline nei due file principali (\`cloud/mod.rs\` Native e \`web-server/src/main.rs\`). Prima del refactoring va quindi creata una baseline di test caratterizzanti con trasporto e storage sostituibili. Nessun codice applicativo è stato modificato e nessuna build è stata dichiarata superata da questa attività.
