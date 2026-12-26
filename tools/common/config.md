# Configurazione comune degli strumenti Python

## Decisione

Gli strumenti Python del repository usano un file JSON come unica fonte dei parametri operativi. La convenzione nasce in Ciao-GUI ed è progettata per essere riutilizzabile in strumenti di altri progetti.

Ogni strumento mantiene:
- `params.json`: configurazione effettiva dell'ambiente;
- `params.example.json`: esempio completo e documentato della struttura ammessa.

I file effettivi possono contenere percorsi locali e impostazioni specifiche; non inserire segreti o credenziali nel repository.

## Avvio

L'unico argomento operativo ammesso sulla riga di comando è `-path`, che indica il file JSON:

    python3 main.py
    python3 main.py -path /percorso/params.json

Senza `-path`, lo strumento cerca `params.json` nella propria cartella. Un percorso relativo passato con `-path` è risolto rispetto alla directory corrente; un percorso assoluto viene usato direttamente.

Non sono ammessi parametri operativi né override tramite variabili d'ambiente o precedenze tra CLI, ambiente e JSON. È riservato il flag di contesto `--vscode` per gli script che devono adattare la sola interazione del terminale quando sono avviati da una task VS Code; non modifica la configurazione operativa e non sostituisce `-path`. Gli strumenti che non gestiscono interazioni terminali non devono aggiungerlo. Anche opzioni come profilo, timeout, modalità, dry-run e verbose appartengono al JSON quando previste dallo strumento.

## Comportamento ed errori

Il modulo condiviso `tools/common/config.py`:
- risolve il percorso predefinito o quello esplicito;
- legge JSON UTF-8 (anche con BOM);
- richiede un oggetto JSON alla radice;
- rifiuta chiavi duplicate e, se fornito lo schema, chiavi sconosciute;
- verifica la presenza delle chiavi obbligatorie;
- produce errori con percorso, riga e colonna quando il JSON non è valido;
- offre validatori rigorosi per scelta, booleano e numero.

Un file mancante, illeggibile, incompleto o non valido interrompe lo strumento prima delle operazioni con effetti collaterali. Non vengono inventati valori operativi mancanti. I dati tecnici ricavabili dall'ambiente (per esempio SDK, ADB, NDK, JDK e ABI) continuano a essere rilevati automaticamente.

Ogni strumento deve validare l'intero JSON prima di iniziare operazioni esterne. Gli schemi specifici appartengono alla documentazione e ai test dello strumento.

## Integrazione

Le primitive comuni sono importate da `tools/common/config.py`. Usare `parse_params_path()` per analizzare gli argomenti degli strumenti configurabili: accetta soltanto `-path` e rifiuta qualsiasi altro argomento. Gli script che gestiscono una pausa terminale e possono essere avviati da VS Code possono inoltre dichiarare esplicitamente `--vscode` come flag di contesto, mantenendolo separato dal caricamento JSON. Usare `load_params()` per caricare e validare il JSON. Non duplicare parsing, risoluzione del percorso o validazioni equivalenti nei singoli strumenti. Ogni strumento deve avere test che coprano almeno:
- caricamento predefinito e percorso `-path`;
- file mancante e JSON malformato;
- chiavi duplicate, sconosciute e obbligatorie;
- tipi e limiti dei parametri specifici;
- assenza di argomenti CLI diversi da `-path`.

## Stato della migrazione

Il modulo comune costituisce la prima implementazione dello standard. Gli strumenti esistenti vengono adeguati progressivamente; fino all'adeguamento, la loro interfaccia precedente è da considerare legacy e non conforme al nuovo standard. Lo stato aggiornato per ogni strumento è registrato in [stato-strumenti.md](../../docs/comuni/stato-strumenti.md).

## Test

Esecuzione dalla root del repository:

    python3 tools/common/test_config.py
