# Layout responsive multi-target

## Obiettivo

Usare il client Web come riferimento di comportamento responsive e applicare gli stessi principi alle interfacce Native su Linux, Windows, macOS, Android e iOS, senza tentare di condividere il CSS con Slint.

La logica applicativa resta in `ciao-core`; ogni UI conserva il proprio sistema di presentazione. Il Web continua a usare CSS Grid/Flexbox. I target Native usano i layout Slint e i relativi vincoli minimi, massimi e di stretch.

## Breakpoint di riferimento

I breakpoint principali riprendono quelli già presenti in `sources/apps/web/style.css`:

| Larghezza della finestra | Comportamento |
|---|---|
| Fino a 700 px | Navigazione a drawer; To Do in una colonna e barra comandi in due righe |
| Da 701 a 859 px | Navigazione a drawer; To Do a due pannelli e testata comandi su più righe |
| Da 860 a 955 px | Sidebar persistente; To Do in layout compatto a colonna singola |
| Da 956 a 1050 px | Sidebar persistente; To Do a due pannelli, testata su due livelli |
| Oltre 1050 px | Sidebar persistente; testata To Do su una riga con titolo e azioni affiancati |

La sidebar Native usa 198 px nella fascia 860–1120 px e 232 px oltre 1120 px, come il Web. I valori Native sono centralizzati in `sources/apps/native/ui/responsive.slint`, nel global `AppResponsive`. Non duplicare numeri di breakpoint nei singoli componenti.

La modalità compatta di To Do viene decisa dalla larghezza della finestra principale e passata alla pagina con `compact_layout`. Include la fascia desktop 860–955 px prevista dal Web. La testata To Do usa `stacked_header` e `narrow_header`, mantenendo sempre visibili le diciture dei pulsanti. Ciao e Indovina mantengono i titoli visibili anche in modalità compatta. Non dedurre il layout dalla sola larghezza residua del pannello: con una sidebar persistente, quest'ultima è inevitabilmente più stretta della finestra.

## Composizione delle testate e dei comandi

- Ciao e Indovina mantengono il titolo visibile a tutte le larghezze; dimensione e allineamento cambiano tra compatto e desktop.
- Indovina usa una larghezza massima di 720 px, allineata alla pagina Web; Ciao mantiene 680 px.
- La testata To Do non nasconde né titolo né diciture dei pulsanti. Oltre 1050 px titolo e barra azioni condividono la riga; sotto tale soglia il titolo passa sopra la barra.
- Nella fascia desktop intermedia i quattro comandi Native mantengono la larghezza naturale. Sotto 700 px, sugli altri target Native, si dispongono in due colonne su due righe, conservando icona e testo.
- Su Android e iOS i quattro comandi To Do sono configurati come sole icone su un'unica riga, così da ridurre l'ingombro orizzontale sugli smartphone.
- La disposizione compatta del contenuto To Do segue anche la fascia Web 860–955 px, non soltanto il breakpoint mobile di 700 px.

## Regole di implementazione

1. Preferire `HorizontalLayout`, `VerticalLayout` e, quando appropriato, `FlexboxLayout` alle coordinate assolute per organizzare i controlli.
2. Usare `horizontal-stretch` / `vertical-stretch` per distribuire lo spazio disponibile.
3. Usare `min-width`, `min-height`, `max-width` e `max-height` per controllare la crescita e lo shrink dei pannelli.
4. Usare larghezze massime per centrare i moduli Ciao e Indovinello; non calcolare la larghezza sottraendo a mano sidebar e margini.
5. Riservare `x`, `y`, larghezze e altezze fisse a icone, affordance touch e sovrapposizioni che hanno una geometria intenzionale.
6. Rispettare safe area e area effettivamente disponibile sopra la tastiera virtuale su Android e iOS.
7. Non cambiare il layout Web già validato, salvo correzioni necessarie per mantenere coerenti le soglie documentate.

## Stato dell'implementazione

### Fase 1 — shell e soglie comuni

- Aggiunto `AppResponsive` con i breakpoint Native e i vincoli di larghezza condivisi.
- Allineata la soglia della sidebar Native a 860 px, come il Web.
- La pagina To Do usa 700 px come soglia di modalità compatta, passata dalla finestra principale.
- Ciao e Indovinello usano `max-width` e l'allineamento del layout per centrare i pannelli, anziché formule di larghezza basate sulle dimensioni della finestra.
- La pagina To Do usa la larghezza disponibile dell'area contenuto.

La prima tranche è stata integrata in `main` tramite [PR #11](https://github.com/Dave2K/Ciao-GUI/pull/11), merge commit `9635b215ceeb7ccbfa189c8c57828a28fe6651c2`. La build iOS Release è stata completata e la UI To Do è stata verificata su iPhone reale il 18 dicembre 2026: i quattro comandi sono visibili su un'unica riga come sole icone. Questa verifica copre il comportamento dei comandi To Do su iOS, non l'intera matrice responsive.

Restano da eseguire le build e le verifiche pratiche sugli altri target, oltre ai controlli completi di resize, dialoghi, safe area e tastiera virtuale. L'integrazione della prima tranche in `main` non equivale alla chiusura dell'attività.

### Fasi successive

1. Rivedere le righe e le azioni To Do che usano coordinate relative come `parent.width - Npx`; mantenere hit-area touch adeguate e prevenire larghezze negative.
2. Rendere elastici i controlli e i dialoghi con contenuti lunghi o finestre basse.
3. Verificare comportamento della tastiera virtuale, safe area, orientamento e resize.
4. Confrontare le schermate Web e Native a larghezze equivalenti e verificare le soglie attorno a 700 e 860 px.
5. Eseguire build e test separati su desktop Linux/Windows/macOS e Android; la build iOS Release e la prova To Do su iPhone sono già state superate il 18 dicembre 2026. Una build riuscita non sostituisce la verifica visiva e funzionale.

## Matrice minima di verifica

| Profilo | Dimensioni / condizione da provare |
|---|---|
| Desktop | Finestra larga, finestra ridotta sotto 860 px, larghezza minima consentita, altezza ridotta |
| Tablet | Orientamento verticale e orizzontale, larghezze attorno a 700/860 px |
| Smartphone | Ritratto, landscape, tastiera aperta nei campi Ciao/Indovinello/To Do |
| Tutti | Testi lunghi, gruppi/attività numerosi, selezioni, dialoghi, scorrimento e safe area |

Registrare per ogni test il target, le dimensioni logiche effettive, il profilo Debug/Release, il comportamento osservato e l'esito.
