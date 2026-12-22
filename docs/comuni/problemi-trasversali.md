# Problemi trasversali

Voci che coinvolgono più target o non sono attribuibili a un solo target. Le voci specifiche sono nei rispettivi `targets/{target}/problemi.md`.

## K04 — Native: gestione errori e logging end-to-end

- **Creato:** non ricostruibile.
- **Ultimo aggiornamento:** 2026-12-21 17:14.
- **Cronologia introdotta:** 2026-12-21 17:14.
- **Stato:** TESTATO.
- **Target:** Kubuntu/Linux e Android; estensione agli altri target Native.
- **Gravità/Priorità:** S3/P2.
- **Problema:** gestione Native degli errori e logging non verificata end-to-end su tutti i target.
- **Prossimo passo:** confermare visivamente il MessageBox su Kubuntu e provare un guasto filesystem controllato; poi verificare separatamente gli altri target. I test già superati non vanno ripetuti.
- **Cronologia:** 2026-12-21 17:14 — Assistente: voce separata dal registro misto; timestamp di registrazione introdotto, data originaria non ricostruibile.

## K05 — To Do: scrollbar non raggiunge sempre il fine corsa

- **Creato:** non ricostruibile.
- **Ultimo aggiornamento:** 2026-12-21 17:14.
- **Cronologia introdotta:** 2026-12-21 17:14.
- **Stato:** DA SISTEMARE.
- **Target:** Native e Web; target esatto da riprodurre.
- **Gravità/Priorità:** S3/P2.
- **Problema:** la scrollbar non raggiunge sempre il fine corsa.
- **Prossimo passo:** riprodurre con gruppi e attività numerosi; verificare separatamente ogni target interessato.
- **Cronologia:** 2026-12-21 17:14 — Assistente: voce separata dal registro misto; timestamp di registrazione introdotto, data originaria non ricostruibile.

## K06 — Avvio backend Google Drive Web su macOS

- **Creato:** non ricostruibile.
- **Ultimo aggiornamento:** 2026-12-21 17:14.
- **Cronologia introdotta:** 2026-12-21 17:14.
- **Stato:** DA SISTEMARE.
- **Target:** macOS / Web.
- **Gravità/Priorità:** S3/P2.
- **Problema:** Google Drive Web non viene avviato dallo script macOS.
- **Prossimo passo:** integrare l'avvio del backend locale nello script macOS e provare OAuth/import/export.
- **Cronologia:** 2026-12-21 17:14 — Assistente: voce separata dal registro misto; timestamp di registrazione introdotto, data originaria non ricostruibile.

## K09 — Tastiera e focus non uniformi

- **Creato:** non ricostruibile.
- **Ultimo aggiornamento:** 2026-12-21 17:14.
- **Cronologia introdotta:** 2026-12-21 17:14.
- **Stato:** DA VERIFICARE.
- **Target:** Native e Web.
- **Gravità/Priorità:** S3/P3.
- **Problema:** comportamento di tastiera e focus non uniforme.
- **Prossimo passo:** verificare Tab/Shift+Tab, Invio/Spazio, Esc, focus iniziale e ripristino nelle modali, separatamente per target.
- **Cronologia:** 2026-12-21 17:14 — Assistente: voce separata dal registro misto; timestamp di registrazione introdotto, data originaria non ricostruibile.

## K10 — Layout responsive Native incompleto

- **Creato:** non ricostruibile.
- **Ultimo aggiornamento:** 2026-12-21 17:14.
- **Cronologia introdotta:** 2026-12-21 17:14.
- **Stato:** DA VERIFICARE.
- **Target:** Native — Kubuntu, Windows, macOS, Android e iOS.
- **Gravità/Priorità:** S3/P3.
- **Problema:** copertura responsive Native incompleta.
- **Prossimo passo:** completare la matrice di dimensioni e orientamenti, registrando separatamente i target realmente provati.
- **Cronologia:** 2026-12-21 17:14 — Assistente: voce separata dal registro misto; timestamp di registrazione introdotto, data originaria non ricostruibile.

## K11 — Importazione To Do non verificata su tutti i target

- **Creato:** non ricostruibile.
- **Ultimo aggiornamento:** 2026-12-21 17:14.
- **Cronologia introdotta:** 2026-12-21 17:14.
- **Stato:** DA VERIFICARE.
- **Target:** Windows, macOS, Android, iOS e Web; Linux già confermato.
- **Gravità/Priorità:** S3/P3.
- **Problema:** importazione To Do con conferma/sostituzione non verificata su tutti i target.
- **Prossimo passo:** verificare selezione file, sostituzione archivio e import Google Drive separatamente per ogni target non ancora confermato.
- **Cronologia:** 2026-12-21 17:14 — Assistente: voce separata dal registro misto; timestamp di registrazione introdotto, data originaria non ricostruibile.

## K14 — Estensione Python mancante in Visual Studio Code

- **Creato:** 2026-12-22.
- **Ultimo aggiornamento:** 2026-12-22.
- **Stato:** DA SISTEMARE.
- **Target:** strumenti di sviluppo condivisi (Kubuntu, Windows e macOS).
- **Gravità/Priorità:** S4/P3.
- **Problema:** l'estensione ufficiale Python di Microsoft per Visual Studio Code (`ms-python.python`) non è inclusa nelle estensioni raccomandate e gestite dal repository.
- **Prossimo passo:** aggiungere `ms-python.python` a `.vscode/extensions.json` e agli elenchi di controllo/installazione degli script di aggiornamento ambiente per i sistemi supportati; verificare che VS Code la rilevi correttamente.
