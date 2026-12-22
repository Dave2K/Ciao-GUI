# Interazione degli script Python

## Decisione

Gli script Python destinati all'uso sia manuale sia automatizzato distinguono due modalità:

- **Interattiva:** quando lo script viene lanciato direttamente da un terminale, richiede all'utente le scelte e i parametri necessari che non siano già stati forniti.
- **Non interattiva:** quando lo script viene invocato da un orchestratore, da un altro programma o da un processo automatizzato, non mostra prompt. Ogni parametro obbligatorio mancante produce un errore esplicito e diagnostico.

La modalità automatica viene rilevata dalla disponibilità di un terminale interattivo; il chiamante può e deve forzare la modalità non interattiva quando avvia un componente secondario, anche se eredita un terminale. Le CLI espongono override espliciti per entrambe le modalità.

## Regole

1. Nessuna scelta operativa deve essere presa silenziosamente tramite un valore predefinito.
2. Un parametro già fornito da CLI, JSON o ambiente viene rispettato e non viene richiesto nuovamente.
3. In modalità interattiva, ogni scelta operativa ancora mancante viene richiesta con opzioni e descrizioni comprensibili.
4. Le informazioni tecniche individuabili automaticamente (SDK, ADB, NDK, JDK, ABI, percorsi) vengono rilevate, non chieste all'utente.
5. Le costanti interne che non rappresentano decisioni dell'utente (nomi di file temporanei, intervalli tecnici interni, valori di protocollo) non diventano prompt.
6. In modalità non interattiva, un parametro obbligatorio mancante interrompe la procedura prima di avviare operazioni con effetti collaterali.
7. Un orchestratore passa esplicitamente tutti i parametri necessari e forza la modalità non interattiva per ogni script secondario.
8. Le opzioni CLI e i file JSON continuano a consentire configurazioni ripetibili; la configurazione esplicita prevale sulle richieste interattive.
9. L'help documenta le scelte richieste, le modalità e i parametri necessari.

## Primitive condivise

`tools/common/interaction.py` fornisce:
- rilevamento/override della modalità;
- richiesta di un valore obbligatorio;
- selezione tra opzioni;
- conferma sì/no;
- errore esplicito quando una scelta manca in modalità automatica.

Gli script non devono duplicare queste funzioni. I test sono eseguibili con:

```bash
python3 tools/common/test_interaction.py
```

## Integrazione progressiva

Le primitive condivise costituiscono la base comune. Ogni script viene adattato durante la rispettiva migrazione o manutenzione; non si presume che gli script esistenti siano già interattivi finché il relativo codice e i test non lo dimostrano.

L'orchestratore Android e i test specifici devono sempre operare in modalità non interattiva. Il loro contratto è passare tutte le scelte richieste tramite argomenti o configurazione e ricevere un errore strutturato se la configurazione è incompleta.
