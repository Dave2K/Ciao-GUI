# Update Environment — Linux

Implementazione Python dell'aggiornamento dell'ambiente Linux. La configurazione è letta da `project.json` v2 tramite il lettore comune; il file alternativo può essere selezionato con `-c FILE`.

## Comandi

Dalla root del repository:

```bash
python3 scripts/setup/update-environment/update-environment.py --platform linux --target desktop web android --check-only
python3 scripts/setup/update-environment/update-environment.py --platform linux --target desktop web android --check-only --verbose
python3 scripts/setup/update-environment/update-environment.py --platform linux --target desktop web android
python3 scripts/setup/update-environment/update-environment.py --platform linux --target android -c project-test.json --check-only
```

- `--target` accetta uno o più target: `desktop`, `web`, `android`.
- `--check-only` esegue diagnostica e selezione senza installare o aggiornare componenti. Un pacchetto APT richiesto ma assente resta `FAIL`; l'esito `apt-get check` riguarda invece la coerenza delle dipendenze già installate. La simulazione `--only-upgrade` non installa pacchetti assenti.
- Modalità predefinita: nasconde l'output ordinario dei comandi e conclude con gli esiti nominativi di Python, integrità Linux/prerequisiti selezionati, Playwright/Chromium e Rust/workspace. Errori e warning residui precedono gli esiti e i conteggi `PASS`, `FAIL`, `BLOCKED`, `SKIP`.
- `--verbose` mostra il flusso leggibile dello script e dei comandi figli, senza modificare controlli o codici di uscita. I payload strutturati acquisiti solo per il parsing (per esempio JSON di `cargo metadata` e output puntuali di `dpkg-query`/`pip`) restano catturati e sono rappresentati dall'esito del controllo.
- `--silent` sopprime output ordinario e riepilogo; gli errori fatali restano su stderr.
- Se il Python globale non dispone di `pip`, il controllo Playwright risulta `BLOCKED`: non viene confusa l'impossibilità di verificarlo con l'assenza del pacchetto Playwright. Il requisito APT `python3-pip` resta un controllo Linux separato e può risultare `FAIL`.
- `-c FILE` seleziona un documento alternativo; il percorso è risolto rispetto alla repository, indipendentemente dal cwd.

L'esecuzione effettiva può modificare il sistema e richiedere privilegi amministrativi. Il check-only è la modalità preliminare non modificante. `params.example.json` appartiene al formato legacy e non è un input valido per l'updater Linux corrente: usare `project.json` v2 o un documento alternativo v2 con `-c FILE`.

## Fonte dei parametri

| Componente | Fonte canonica |
|---|---|
| APT: refresh indici e pacchetti, repository/comandi VS Code, installer Rustup, canale/componenti/target Rust | `execution.environment.platform.linux.targets.common.modules.apt` (`update_command`, `packages`); modulo VS Code; `common.components.rust` |
| Pacchetto Debian per la conversione della chiave repository VS Code | `common.modules.executables.vscode.repository.gpg_package` |
| Android SDK Platform, Build-Tools, NDK e system image | Catalogo Android SDK stabile: selezione automatica delle release più recenti |
| Python minimo e pip globale dell'updater Linux | `execution.environment.platform.linux.targets.common.modules.executables.python.minimum_version`; pacchetto APT `python3-pip` |
| JDK Android | Pacchetto `default-jdk`; `execution.environment.platform.linux.targets.android.modules.sdk.jdk.minimum_major_version`; Java/Javac devono avere lo stesso major |
| Versione minima Rust | `workspace.package.rust-version` in `Cargo.toml` |
| Versione minima Trunk | `execution.environment.platform.linux.targets.web.modules.cargo.trunk.minimum_version` |
| Python minimo, pacchetti e browser Playwright | `execution.environment.platform.linux.targets.web.modules.python.playwright` |
| Raccomandazioni estensioni VS Code | `.vscode/extensions.json` tramite `load_vscode_extensions()` condiviso da Linux/macOS |
| Interprete e pacchetto Playwright | `sys.executable` dell'updater; pacchetto nel site-packages utente tramite `pip --user --break-system-packages` |
| Gradle | Release stabile corrente da `services.gradle.org/versions/current`; checksum SHA-256 ufficiale verificato. Cache/installazione da `execution.build_layout` e modulo Gradle |

APT distingue il refresh degli indici dall'aggiornamento dei pacchetti. `common.modules.apt.update_command` fornisce il comando `sudo apt-get update`; gli elenchi `packages` dei soli moduli selezionati definiscono i pacchetti installabili. Non viene eseguito `apt-get upgrade` sull'intero sistema. VS Code usa i comandi dedicati in `common.executables.vscode`: l'aggiornamento è limitato al pacchetto `code` tramite `apt-get install --only-upgrade`. La diagnostica `--check-only` simula gli aggiornamenti dei soli pacchetti richiesti, senza installare o aggiornare.

Playwright usa l'interprete globale che esegue l'updater e installa il pacchetto nel site-packages dell'utente. `--user` mantiene i file Python fuori dalle directory gestite da APT; `--break-system-packages` abilita esplicitamente lo schema utente sui sistemi che marcano Python come externally-managed. `playwright install --with-deps chromium` prepara le dipendenze native e Chromium resta nella cache Playwright dell'utente. Non viene creato alcun virtualenv nella repository.

L'aggiornamento Android interroga il catalogo senza abilitare i canali Beta o Canary. Le system image vengono accettate soltanto se il percorso contiene un'API numerica e corrisponde a una SDK Platform stabile disponibile; directory preview e canary vengono escluse anche se presenti nell'elenco dei pacchetti installati. L'aggiornamento verifica gli artefatti reali della SDK Platform, dei Build-Tools e dell'NDK dopo l'installazione. Se la Platform stabile più recente risulta presente come directory ma non contiene `android.jar`, l'updater rimuove soltanto quel pacchetto incompleto e lo reinstalla prima della verifica finale.

La directory dell'Android SDK resta una preferenza locale: viene rilevata tramite `ANDROID_SDK_ROOT`/`ANDROID_HOME` o il percorso convenzionale dell'utente. Non viene salvata in `project.json`. La scelta e la creazione degli AVD restano operazioni distinte dall'installazione dell'SDK; lo script non crea profili AVD.

## Verifiche automatiche

I test unitari sono in `scripts/setup/update-environment/tests/test_update_environment.py` e fanno parte della discovery Python della CI. Coprono selezione dei moduli, diagnostica, selezione dinamica di SDK/NDK/Build-Tools, risoluzione Gradle latest-stable con checksum e rifiuto di parametri mancanti o traversal.

La suite `scripts/setup/update-environment/tests` ha superato **89/89 test** nella [run CI #52663281360](https://github.com/Dave2K/Ciao-GUI/actions/runs/52663281360). Nella stessa run il job CI generale è fallito per cinque test della suite aggregata `scripts/test/tests`. Come baseline storica, la [run PR #658](https://github.com/Dave2K/Ciao-GUI/actions/runs/52496284768) sulla head `1025afc394e687fd8d6fac25eb2a936795c9beef` aveva superato 86/86 test updater. Il job `Linux updater latest-stable runtime` ha completato con successo l'aggiornamento Linux desktop/Web, i passi test-runner e setup-environment e la verifica `--check-only` finale: pacchetti APT richiesti installati, nessun aggiornamento pendente per tali pacchetti, Playwright con tre revisioni/componenti browser, Rust stable, Trunk e le estensioni VS Code conformi. Il log runtime conferma il refresh degli indici Ubuntu e Microsoft e l'installazione di `code` dal repository Microsoft. Il job Linux host infrastructure è anch'esso success, inclusi compilazione Native/Web, Native UI E2E e Web Playwright E2E. La run aggregata non è green, ma i job Linux pertinenti sono tutti conclusi con successo. Un job preliminare seleziona l'API stabile più recente con system image Google APIs x86_64; i due job Android aggiornano la toolchain e verificano le suite runtime Phone/Tablet. Per l'inventario pip di Playwright, stdout JSON e stderr diagnostico sono acquisiti separatamente: warning e notifiche del package manager non devono corrompere il parsing JSON. Questi test non sostituiscono la verifica dell'aggiornamento effettivo e delle preferenze locali sul sistema Linux dell'utente.

La verifica locale `--check-only` del 2026-12-30 ha rilevato `python3-pip` assente e Playwright `BLOCKED` con `/usr/bin/python3`; l'esito è coerente con il controllo non modificante e non prova l'installazione effettiva.

**Ultimo aggiornamento:** 2026-12-30 — Playwright Linux usa il Python globale e il site-packages utente; APT installa `python3-pip`, Playwright prepara le dipendenze native con `--with-deps` e l'updater espone output essenziale/verboso.
