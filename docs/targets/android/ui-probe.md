# Android UI probe

**Host:** Kubuntu/Linux. **Target:** Android AVD.

## Esito runtime — 26 dicembre 2026

Eseguito come parte del target aggregato:

```bash
python3 scripts/test/test-suite.py --target android
```

Risultato dello step `android-ui-probe`: **PASS**. Il runner ha riutilizzato l'AVD `Medium_Phone_API_37.0` già attivo (`emulator-5554`), ha acquisito uno screenshot PNG e una gerarchia UIAutomator di 2 nodi. Il cleanup dell'app e del port forwarding è riuscito; l'AVD è stato mantenuto acceso.

Il probe è diagnostico, non un test funzionale: Slint non espone a UIAutomator i controlli cliccabili necessari per certificare l'interazione. Il risultato PASS conferma l'esecuzione e l'acquisizione delle evidenze, non la copertura dei controlli UI. Per i flussi funzionali fare riferimento a [UI E2E Android](testing.md).

## Gestione AVD

Nel target aggregato `--target android`, l'orchestratore seleziona l'AVD configurato, lo avvia se spento e propaga il seriale agli step successivi. Non è richiesto avviare manualmente l'emulatore. Se l'AVD era già acceso prima dell'esecuzione, il runner lo lascia acceso; se lo avvia lui, applica la policy di ownership configurata.

La precedente esecuzione del 21/12, con nessun dispositivo ADB autorizzato, resta una baseline storica BLOCKED e non descrive più la procedura corrente.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:29 — report storico riclassificato nella cartella Android e interpretazione BLOCKED preservata.
- **Ultimo aggiornamento:** 2026-12-26 — registrato probe PASS con screenshot e gerarchia UIAutomator; chiarito il limite diagnostico.
