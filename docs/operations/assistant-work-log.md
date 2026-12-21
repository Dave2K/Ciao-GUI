# Registro operativo sintetico

Scopo: conservare soltanto baseline recenti utili a evitare test inutili. I problemi aperti sono elencati esclusivamente in [known-issues.md](known-issues.md).

## Baseline

### Kubuntu
- CONTROL ambiente: 30 OK, 0 avvisi, 0 errori.
- Native Desktop Debug/Release: build e avvio riusciti.
- UI E2E Native Desktop, Android AVD e Web Playwright: superati il 21/12/2026.
- Android AVD prioritario: `Medium_Phone_API_37.0`.

### Windows
- Test Rust: 38 superati; check Native riuscito.
- CONTROL ambiente: 19 OK, 0 errori, 2 avvisi.

### macOS/iOS
- CONTROL ambiente macOS: superato.
- Native Desktop Debug/Release: eseguiti.
- Build iOS Debug su iPhone reale: riuscita; non equivale al collaudo Google Drive iOS.

## Regole

- Registrare solo nuove baseline o risultati che cambiano la decisione operativa.
- Indicare target, data/ora, comando/task e risultato osservato.\n- Per le attività ancora aperte, mantenere la cronologia in [Cronologia attività](activity-history.md); applicare lo [standard di tracciabilità](documentation-lifecycle.md).
- Non registrare output estesi, cronologie di tentativi o dettagli già presenti nei report.
- Non ripetere test superati senza una modifica pertinente o una regressione.
- Non dichiarare PASS senza evidenza.
