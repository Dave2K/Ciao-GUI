# Ripristino dell'ambiente

Runbook comune per ricostruire il progetto dopo formattazione, reinstallazione host o ricreazione VM. I passaggi specifici di ciascun sistema devono essere eseguiti soltanto consultando il documento `ambiente.md` e `toolchain.md` del relativo target.

## Sequenza

1. Salvare i dati non versionati secondo [Backup](backup.md).
2. Ripristinare host, VM, rete e accesso ai dispositivi necessari.
3. Clonare la repository Git indipendentemente su ciascun host e usare il branch operativo `main`.
4. Configurare il remote e sincronizzare con `git pull --ff-only origin main`.
5. Installare le toolchain indicate nella guida del target.
6. Ricreare `build/` e aggiornare i componenti gestiti dal repository usando gli script previsti.
7. Aprire il workspace VS Code del sistema.
8. Eseguire i controlli non distruttivi e poi build/test specifici del target.
9. Ripristinare dati applicativi, credenziali, firma e autorizzazioni dai backup.
10. Registrare separatamente build riuscita, avvio, test automatici e verifica manuale.

## Criteri di completamento

Il ripristino è concluso solo quando il clone è sul branch corretto, le toolchain richieste sono presenti, gli script di controllo hanno esito noto, le build/test pertinenti sono eseguiti e i dati locali necessari sono ripristinati. Non dichiarare ripristinato un target sulla base del solo fatto che il repository è stato clonato.

**Ultimo aggiornamento:** 2026-12-26 — branch operativo e pull di ripristino allineati a `main`.