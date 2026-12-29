# Cronologia Linux

**Ambito:** problemi e correzioni dell'updater Linux e degli strumenti condivisi quando hanno un impatto verificato sul target Linux. Le evidenze di test restano in [Testing](testing.md), i problemi aperti in [Problemi](problemi.md).

| Data e ora (Europe/Rome) | Evento | Stato / evidenza |
|---|---|---|
| 2026-12-29 (ora non riportata) | Audit updater Linux | Registrato LIN-001: l'updater usa alcune operazioni hard-coded nonostante i relativi comandi siano dichiarati in `project.json`. Gli elenchi APT sono già letti dal manifest e la policy latest-stable comune resta invariata. Nessuna correzione ancora applicata. |

| 2026-12-29 (ora non riportata) | Correzione startup workspace per host | Su Linux il coordinatore esegue soltanto `setup-build.py` e non avvia la pulizia AppleDouble macOS; test unitari Linux/Windows/Darwin e job Actions Ubuntu aggiornati. In verifica CI. |

| 2026-12-29 (ora non riportata) | Provenienza task VS Code | Le task condivise e quelle del workspace Linux mostrano ora il file sorgente nel prefisso della label; il validatore controlla la corrispondenza. IN VERIFICA CI. |

**Ultimo aggiornamento:** 2026-12-29.
