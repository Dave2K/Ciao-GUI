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

La CI esegue l'updater desktop/Web su runner Ubuntu e ripete `--check-only`; verifica anche i passi `test-runner` e `setup-environment`, il workspace, la desktop entry, Rust Native/Web, Native UI E2E su Xvfb e Web Playwright E2E. I job Android aggiornano la toolchain, risolvono dinamicamente l'ultima API stabile con immagine Google APIs x86_64 e verificano Phone/Tablet.

**Verifica locale Kubuntu — 2026-12-28 07:34 (Europe/Rome):** `chk-pull.py --branch main` ha completato con working tree pulita e clone allineato a `main` (`a03dd5decc9982e2011510a77d5723c43c98be9f`). Il successivo `update-environment.py --platform linux --target desktop web android --check-only` ha rilevato tre errori: pacchetto APT `default-jdk` assente (pur rilevando JDK 17 installato), file `platforms/android-37.2-ext25/android.jar` assente nella SDK Platform stabile rilevata e Gradle 9.9.4 assente/non valido nel percorso di cache configurato. È stato inoltre segnalato `upki-fetch.service` in stato `failed`; il controllo del journal è PASS. Rust/workspace, Playwright/Chromium, SDK/NDK di base, ADB, Emulator, AVD e Trunk risultano presenti. Questa esecuzione è diagnostica e non ha installato o aggiornato componenti. La verifica locale resta NON PASS finché i tre errori non sono risolti e il controllo ripetuto; l'avviso systemd è separato dai prerequisiti Ciao-GUI. Resta necessaria soltanto la conferma dell'ambiente locale Kubuntu.

Per i comandi e i criteri di verifica consultare la [documentazione dell'updater](../../../scripts/setup/update-environment/README.md) e la [guida testing Kubuntu](testing.md).

## Regole

- Usare il workspace VS Code Kubuntu.
- Tenere `build/` locale al clone e prepararlo tramite `scripts/setup/setup-build.py`: su Kubuntu vengono create soltanto le directory `host.kubuntu` (Native Linux, Web Linux e Android), non quelle degli host parcheggiati.
- Android si compila su Kubuntu o sui runner Android dedicati; selezionare sempre esplicitamente l'AVD per le prove locali.
- Non considerare un test Linux come verifica di altri host.

**Ultimo aggiornamento:** 2026-12-28 — registrato il controllo non modificante Kubuntu con tre prerequisiti mancanti e un avviso systemd.
