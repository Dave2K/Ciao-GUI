# Roadmap

La roadmap contiene soltanto obiettivi futuri. I difetti concreti e le verifiche residue sono nel [registro dei problemi aperti](../targets/README.md).

## Priorità di prodotto e manutenzione

1. Allineare gli script di Kubuntu e macOS alla versione Windows, che è il riferimento: mantenere soltanto le differenze tecniche necessarie per ciascun sistema operativo e allineare contestualmente le task VS Code e la documentazione. Attività aperta e distinta dalla copertura UI E2E.
2. Allineare e completare la copertura UI multipiattaforma: portare su Windows e macOS gli E2E Native Desktop Slint e Web Playwright già presenti su Kubuntu; adattare gli scenari Native condivisi ad Android e iOS, mantenendo distinti host, simulatori e dispositivi reali. Aggiornare suite e task VS Code dove tecnicamente supportato.
2. Stabilizzare i flussi Google Drive Native/Web per i target supportati.
3. Completare l'allineamento responsive Native.
4. Migliorare accessibilità, navigazione da tastiera e gestione degli errori Web.
5. Valutare la pubblicazione Web con backend HTTPS remoto.
6. Valutare PWA e funzionalità offline.
7. Valutare ulteriori lingue oltre all'italiano.

## Idee non pianificate

- Impostazioni applicative per preferenze e logging.
- Rotazione e conservazione configurabile dei log.
- Cloud Browser e supporto a provider cloud aggiuntivi.

Queste voci sono proposte, non decisioni né funzionalità implementate. Non trasformarle in attività operative finché non viene definito un requisito concreto.

## Manutenzione

Quando un obiettivo viene approvato, descriverne requisito e criteri di completamento. Se emerge un difetto riproducibile, spostarlo nel [registro dei problemi aperti](../targets/README.md). Evitare di duplicare stati, percorsi e risultati dei test.


**Ultimo aggiornamento:** 2026-12-21 17:29 — riferimenti ai problemi aggiornati all'indice per target.
