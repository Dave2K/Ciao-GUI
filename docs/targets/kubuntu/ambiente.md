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

L'updater verifica anche i file effettivi della SDK Platform, dei Build-Tools e dell'NDK; se la Platform stabile più recente è parziale e manca `android.jar`, rimuove e reinstalla soltanto quel pacchetto.

Per le toolchain Android non vengono memorizzate release specifiche: UPDATE installa le versioni stabili più recenti, accetta JDK >=17, verifica Gradle tramite checksum SHA-256 ufficiale e usa la SDK Platform stabile più recente. `minSdk=26` resta il requisito di compatibilità minima dell'app; `compileSdk` e `targetSdk` seguono l'API stabile installata.

La CI esegue l'updater desktop/Web su runner Ubuntu e ripete `--check-only`; verifica anche i passi `test-runner` e `setup-environment`, il workspace, la desktop entry, Rust Native/Web, Native UI E2E su Xvfb e Web Playwright E2E. I job Android aggiornano la toolchain, risolvono dinamicamente l'ultima API stabile con immagine Google APIs x86_64 e verificano Phone/Tablet. Resta necessaria soltanto la conferma dell'ambiente locale Kubuntu.

Per i comandi e i criteri di verifica consultare la [documentazione dell'updater](../../../scripts/setup/update-environment/README.md) e la [guida testing Kubuntu](testing.md).

## Regole

- Usare il workspace VS Code Kubuntu.
- Tenere `build/` locale al clone e prepararlo tramite `scripts/setup/setup-build.py`: su Kubuntu vengono create soltanto le directory `host.kubuntu` (Native Linux, Web Linux e Android), non quelle degli host parcheggiati.
- Android si compila su Kubuntu o sui runner Android dedicati; selezionare sempre esplicitamente l'AVD per le prove locali.
- Non considerare un test Linux come verifica di altri host.

**Ultimo aggiornamento:** 2026-12-27 — toolchain Linux/Android aggiornata alla policy latest-stable.
