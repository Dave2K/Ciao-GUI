# Cronologia delle attività aperte

Registro cronologico degli eventi relativi alle attività non ancora concluse. Lo standard è definito in [Tracciabilità delle attività e delle modifiche](documentation-lifecycle.md); il riepilogo dei problemi correnti resta in [Problemi aperti](known-issues.md).

## Eventi

Aggiungere gli eventi in ordine cronologico, raggruppati per ID. Non ricostruire timestamp non disponibili.

### Modello

```markdown
## KXX — Titolo breve

- Creato: AAAA-MM-GG HH:MM
- Ultimo aggiornamento: AAAA-MM-GG HH:MM

| Data e ora | Tipo | Evento ed evidenza |
|---|---|---|
| AAAA-MM-GG HH:MM | Segnalazione utente | Richiesta o sintomo riferito. |
| AAAA-MM-GG HH:MM | Intervento | Modifica effettuata; file/commit. |
| AAAA-MM-GG HH:MM | Test | Comando e risultato osservato. |
| AAAA-MM-GG HH:MM | Verifica utente | Conferma manuale o esito ancora atteso. |
```

Quando l'attività è conclusa, trasferire la cronologia utile in [Cronologia incidenti e correzioni](incident-history.md) e rimuovere qui la relativa sezione.
