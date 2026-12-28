# Ambiente — Kubuntu

**Ruolo:** host Linux principale per Native desktop, Android e sviluppo/test Web.

La root del clone locale non va duplicata qui: è mantenuta esclusivamente in [Workspace e sincronizzazione Git](../../comuni/workspace-e-sincronizzazione.md).

## Guide operative

- [Toolchain](toolchain.md)
- [Build Native Linux](build.md)
- [Testing Native Linux](testing.md)
- [Android](../android/README.md)
- [Web](../web/README.md)

## Updater Linux e configurazione centralizzata

`scripts/setup/update-environment/update-environment.py` legge `project.json` v2 tramite il lettore comune e supporta `-c FILE`. I moduli APT, Rustup, repository VS Code, Android SDK/NDK/JDK, Gradle, Trunk e Playwright sono selezionati dalla configurazione dell'host.

L'updater verifica anche i file effettivi della SDK Platform, dei Build-Tools e dell'NDK; se la Platform stabile più recente è parziale e manca `android.jar`, rimuove e reinstalla soltanto quel pacchetto. Le system image sono selezionate esclusivamente tra percorsi API numerici associati a SDK Platform stabili; i canali Beta/Canary e le directory preview sono esclusi. La correzione è integrata in `main` con PR #60; non rimuove automaticamente system image Canary già presenti nell'SDK locale.

Per le toolchain Android non vengono memorizzate release specifiche: UPDATE installa le versioni stabili più recenti, accetta JDK >=17, verifica Gradle tramite checksum SHA-256 ufficiale e usa la SDK Platform stabile più recente. `minSdk=26` resta il requisito di compatibilità minima dell'app; `compileSdk` e `targetSdk` seguono l'API stabile installata.

La CI esegue l'updater desktop/Web su runner Ubuntu e ripete `--check-only`; verifica anche i passi `test-runner` e `setup-environment`, il workspace, la desktop entry, Rust Native/Web, Native UI E2E su Xvfb e Web Playwright E2E. I job Android aggiornano la toolchain, risolvono dinamicamente l'ultima API stabile con immagine Google APIs x86_64 e verificano Phone/Tablet.

**Verifica locale Kubuntu — 2026-12-28 08:48 (Europe/Rome):** `chk-pull.py --branch main` ha confermato working tree pulita e clone allineato a `main` (`1d7805ec39cdf786e404dfa7dac76f836ee3fd9e`). L'aggiornamento `update-environment.py --platform linux --target desktop web android` e il successivo `--check-only` sono terminati. Il controllo finale rileva Python 3.14.8, SDK Platform stabile `android-37.2-ext25` con `android.jar`, Build-Tools 37.0.0, NDK 30.0.16248370, JDK 17, Gradle 9.9.4 verificato SHA-256, Playwright/Chromium, Rust e Trunk. I due AVD esistenti continuano a usare `android-37.0/google_apis_playstore/x86_64`. L'aggiornamento ha però installato anche `system-images/android-canary-20261209/google_apis_ps16k/x86_64`, comportamento non conforme corretto da PR #60. La correzione evita nuove selezioni Preview/Canary, ma non rimuove il pacchetto Canary già installato. Il controllo segnala inoltre `upki-fetch.service` failed per errori HTTP 503 del servizio Ubuntu; questo problema di rete/servizio è separato dai prerequisiti Ciao-GUI. La diagnostica systemd del 28 dicembre rileva due core dump SIGSEGV di `plasmashell` (22 e 27 dicembre), con stack Qt/QML in `QSortFilterProxyModel::mapToSource`; causa e widget coinvolto ancora da identificare.

**Verifica locale successiva:** in attesa di sincronizzazione a `main` dopo il PASS della CI post-merge; ripetere aggiornamento e `--check-only` e registrare il risultato effettivo.

Per i comandi e i criteri di verifica consultare la [documentazione dell'updater](../../../scripts/setup/update-environment/README.md) e la [guida testing Kubuntu](testing.md).

## Regole

- Usare il workspace VS Code Kubuntu.
- Tenere `build/` locale al clone e prepararlo tramite `scripts/setup/setup-build.py`: su Kubuntu vengono create soltanto le directory `host.kubuntu` (Native Linux, Web Linux e Android), non quelle degli host parcheggiati.
- Android si compila su Kubuntu o sui runner Android dedicati; selezionare sempre esplicitamente l'AVD per le prove locali.
- Non considerare un test Linux come verifica di altri host.

**Ultimo aggiornamento:** 2026-12-28 — corretta la policy system image Android e separato il filtro futuro dalla pulizia di pacchetti Canary già installati; check locale post-fix ancora da ripetere.
