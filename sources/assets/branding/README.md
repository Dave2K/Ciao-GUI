# Icona dell'applicazione

Questa cartella contiene la grafica canonica dell'app Ciao-GUI. Il file sorgente è:

`Robot italiano sorridente in primo piano ritagliato.png`

Usare questa stessa illustrazione per tutti i target, senza creare varianti grafiche indipendenti.

## Utilizzo per piattaforma

- **Linux/X11 e Windows:** la finestra Native Slint carica direttamente questo PNG tramite la proprietà `Window.icon`.
- **Linux/Wayland:** `scripts/run/run-linuxOS.sh` registra `~/.local/share/applications/ciao-gui.desktop` con `Icon` che punta al PNG canonico; Rust imposta l'XDG app ID `ciao-gui` prima di creare la finestra. Il nome della desktop entry corrisponde quindi all'app ID richiesto da KDE/Wayland.
- **macOS:** `scripts/macOS-run.sh` ricava le dimensioni richieste da `iconutil`, genera `AppIcon.icns` e avvia l'eseguibile dentro `Ciao-GUI.app`. Il bundle viene creato sul disco locale del Mac.
- **Android e iOS:** i cataloghi launcher nativi mantengono i rispettivi formati e ritagli, usando la stessa grafica.

La foto visualizzata nella schermata Ciao è un file distinto e si trova in `apps/native/ui/assets/`.
