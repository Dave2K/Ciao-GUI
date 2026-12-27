# Ambiente — Kubuntu

**Ruolo:** host Linux principale per Native desktop, Android e sviluppo/test Web. La VM Windows e la VM macOS sono host distinti per i rispettivi target.

La root del clone locale non va duplicata qui: è mantenuta esclusivamente in [Workspace e sincronizzazione Git](../../comuni/workspace-e-sincronizzazione.md).

## Guide operative

- [Toolchain](toolchain.md)
- [Build Native Linux](build.md)
- [Testing Native Linux](testing.md)
- [Android](../android/README.md)
- [Web](../web/README.md)

## Updater Linux e configurazione centralizzata

`scripts/setup/update-environment/update-environment.py` legge `project.json` v2 tramite il lettore comune e supporta `-c FILE`. I moduli APT, Rustup, repository VS Code, Android SDK/NDK/JDK, Gradle, Trunk e Playwright sono selezionati dalla configurazione dell'host.

Non mantiene fallback hardcoded per il virtualenv Playwright o per la cache/installazione Gradle: il virtualenv è dichiarato nel modulo Playwright e i percorsi Gradle sono risolti da `execution.build_layout`. La versione minima Rust proviene da `Cargo.toml`, la versione minima Trunk da `project.json` e la versione JDK Android dal pacchetto APT configurato. La directory dell'Android SDK resta una preferenza locale rilevata da `ANDROID_SDK_ROOT`/`ANDROID_HOME` o dal percorso convenzionale utente.

La CI Linux verifica i test dell'updater, il workspace, la desktop entry, Rust Native/Web, Native UI E2E su Xvfb e Web Playwright E2E. Un job Android separato esegue le suite API 37.0 su emulatori Phone e Tablet. Le prove CI non sostituiscono le verifiche che dipendono dalla sessione KDE/Wayland o da preferenze locali dell'host.

Per i comandi e i criteri di verifica consultare la [documentazione dell'updater](../../../scripts/setup/update-environment/README.md) e la [guida testing Kubuntu](testing.md).

## Regole

- Usare il workspace VS Code Kubuntu.
- Tenere `build/` locale al clone e prepararlo tramite `scripts/setup/setup-build.py`: su Kubuntu vengono create soltanto le directory `host.kubuntu` (Native Linux, Web Linux e Android), non quelle Windows/macOS/iOS.
- Android si compila su Kubuntu o sui runner Android dedicati; selezionare sempre esplicitamente l'AVD per le prove locali.
- Non considerare un test Linux come verifica Windows o macOS.

**Ultimo aggiornamento:** 2026-12-27 — updater Linux senza fallback di configurazione; build layout condiviso e copertura CI Native/Web/Android.
