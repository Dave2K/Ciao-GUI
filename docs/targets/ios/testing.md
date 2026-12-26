# Testing — iOS

**Host:** macOS con Xcode. **Target:** Native iOS Simulator e/o iPhone reale.

## Verifiche

La discovery trasversale dei test unitari Python, inclusi quelli dei moduli iOS/macOS con dipendenze simulate, si esegue dall'host macOS:

```bash
python3 scripts/test/test-suite.py --target python-unit-tests
```

Questo controllo non sostituisce build Xcode, firma/provisioning, Simulator o test su iPhone reale. Le future conversioni Python di script iOS/macOS che svolgono test o verifiche automatiche adottano la convenzione di output essenziale/verboso comune; gli script Bash legacy restano temporanei e non vengono convertiti uno-a-uno per conservarli.

La suite Python non dispone attualmente di un target iOS automatico. Le verifiche seguono Xcode e gli script iOS del repository. È aperta l'attività di allineare la copertura funzionale Native già presente su Linux/Android: definire ed eseguire su iOS gli stessi scenari applicativi pertinenti (navigazione, Indovinello, To Do/CRUD e persistenza), adattando l'automazione alle API e agli strumenti iOS, senza presumere che lo script Slint E2E Linux/Android sia direttamente riutilizzabile. Coprire separatamente iOS Simulator e iPhone reale e conservare report distinti. La copertura Web su Safari iOS va valutata e documentata separatamente, senza confonderla con Native iOS.

Registrare separatamente compilazione Debug/Release, installazione, avvio, interazione UI e versione iOS/modello dispositivo. Una build riuscita non equivale a una verifica funzionale; simulatore e iPhone reale sono ambienti distinti.

## Copertura da allineare

- **Native iOS UI:** portare gli scenari funzionali condivisi di Desktop/Android su iOS con automazione compatibile con Xcode (ad esempio UI testing/XCTest, se praticabile); distinguere Simulator e dispositivo reale.
- **Web su iOS:** valutare e documentare la verifica browser Safari come scenario Web distinto dal target Native iOS.
- Non esiste al momento uno step iOS nella suite Python; definire il flusso di test e i relativi report prima di dichiarare copertura automatica.

## Baseline registrate

- **21/12/2026:** build iOS Debug su iPhone reale riuscita secondo il registro operativo sintetico.
- Questa build non dimostra il flusso Google Drive end-to-end né certifica il simulatore.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14.
- **Ultimo aggiornamento:** 2026-12-21 17:29 — baseline build iOS trasferita dal registro operativo sintetico.
