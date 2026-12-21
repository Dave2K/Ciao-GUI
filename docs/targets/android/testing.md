# Testing — Android

**Host:** Kubuntu/Linux. **Target:** Native Android. **Ambiente UI prioritario:** Android Virtual Device (AVD).

## Comandi

| Step | Comando | Scopo |
|---|---|---|
| Google Drive 401 | `python3 scripts/test/test-suite.py --step android-cloud-auth` | Test deterministici invalidazione, rinnovo e retry singolo token; nessuna chiamata Google reale |
| UI E2E Android | `python3 scripts/test/test-suite.py --step android-ui-e2e` | Flusso UI Native Slint su AVD |
| Smoke ADB | `python3 scripts/test/test-suite.py --step android-smoke` | Avvio e sopravvivenza del processo installato |
| Probe UI ADB | `python3 scripts/test/test-suite.py --step android-ui-probe` | Diagnostica identificatori e controlli esposti |

Lo smoke test non sostituisce l'E2E e non compila né installa l'APK. La probe è diagnostica, non certificazione funzionale.

## Stato noto

- 2026-12-21: UI E2E Android verificato su `Medium_Phone_API_37.0`.
- Preferire AVD; dispositivi fisici non sono vietati ma non sostituiscono il test prioritario su AVD.
- Non ripetere test già superati senza modifiche pertinenti.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — estratti comandi e stato Android dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-21 17:14.

I criteri di stato e il formato delle evidenze sono in [Testing comune](../../comuni/testing.md). Problemi specifici sono in [problemi.md](problemi.md).
