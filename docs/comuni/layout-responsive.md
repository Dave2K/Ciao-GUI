# Layout responsive

## Principio

Il Web è il riferimento di comportamento responsive, ma CSS e Slint restano sistemi di presentazione distinti. La logica applicativa resta in `ciao-core`; ogni UI implementa il layout con le proprie primitive.

## Breakpoint di riferimento

Le soglie Web definite in `sources/apps/web/style.css` sono:

| Larghezza finestra | Comportamento |
|---|---|
| Fino a 700 px | Drawer; To Do a una colonna e comandi su due righe |
| 701–859 px | Drawer; To Do a due pannelli e testata su più righe |
| 860–955 px | Sidebar persistente; To Do compatto a colonna singola |
| 956–1050 px | Sidebar persistente; To Do a due pannelli, testata su due livelli |
| Oltre 1050 px | Sidebar persistente; titolo e azioni affiancati |

Native centralizza le soglie in `sources/apps/native/ui/responsive.slint` nel global `AppResponsive`. Non duplicare i breakpoint nei singoli componenti.

## Regole

- Preferire layout elastici e vincoli min/max a coordinate assolute.
- Usare larghezze massime per centrare i pannelli; non calcolare manualmente la larghezza sottraendo sidebar e margini.
- Mantenere visibili titoli e diciture dei pulsanti; sui telefoni Native i comandi To Do possono usare sole icone.
- Rispettare safe area, orientamento e spazio sopra la tastiera virtuale.
- Verificare resize, testi lunghi, dialoghi, scorrimento e dimensioni minime su ogni target.

La prima tranche responsive è stata integrata tramite PR #11 e verificata su iPhone per i quattro comandi To Do; ciò non certifica l'intera matrice. Gli esiti correnti sono nei documenti `testing.md` e `problemi.md` dei singoli target.

**Cronologia introdotta:** 2026-12-21 17:29 (Europe/Rome).