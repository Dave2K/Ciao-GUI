# Icona dell'applicazione

Questa cartella contiene la grafica canonica dell'app Ciao-GUI. Il file sorgente è:

`Robot italiano sorridente in primo piano ritagliato.png`

Usare questa stessa illustrazione per tutti i target, senza creare varianti grafiche indipendenti.

## Utilizzo per piattaforma

- **Linux e Windows:** la finestra Native Slint carica direttamente questo PNG tramite la proprietà `Window.icon`; il window manager mostra l'icona nella barra del titolo o nella taskbar quando supportato.
- **macOS:** `scripts/macOS-run.sh` ricava le dimensioni richieste da `iconutil`, genera `AppIcon.icns` e avvia l'eseguibile dentro `Ciao-GUI.app`. Il bundle viene creato sul disco locale del Mac.
- **Android e iOS:** i cataloghi launcher nativi mantengono i rispettivi formati e ritagli, usando la stessa grafica.

La foto visualizzata nella schermata Ciao è un file distinto e si trova in `apps/native/ui/assets/`.
