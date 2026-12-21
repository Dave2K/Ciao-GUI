# Testing — Windows desktop

**Host:** VM Windows. **Target:** Native desktop.

## Comandi

Gli step disponibili includono `manifest`, `format`, `native-tests` e `native-check`. Eseguire soltanto quelli pertinenti alla modifica. La UI e il launcher devono essere verificati nella VM Windows: un PASS su Kubuntu non vale come PASS Windows.

Comando aggregato, solo quando si intende ripetere l'intero gruppo:

```powershell
python scripts/test/test-suite.py --target windows-desktop
```

Per una verifica circoscritta usare `--step <nome>`.

## Stato noto

- 2026-12-21 13:05: controllo ambiente Windows eseguito da VS Code: 22 OK, 0 avvisi, 0 errori.
- Il controllo ambiente non è un test funzionale UI né una verifica E2E.
- DISM `/ScanHealth` ha riportato «L'archivio dei componenti è ripristinabile» pur terminando con codice 0; non è stata eseguita una riparazione. SFC `/verifyonly` non ha rilevato violazioni.
- Non interpretare il controllo ambiente come certificazione completa dell'applicazione.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — estratti i comandi e le evidenze Windows dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-21 17:14.

I criteri di stato e il formato delle evidenze sono in [Testing comune](../../comuni/testing.md). Problemi specifici sono in [problemi.md](problemi.md).
