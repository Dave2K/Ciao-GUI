# Organizzazione dell'interfaccia Slint

La finestra nativa è stata divisa in componenti piccoli, così è possibile studiare o modificare una parte alla volta.

## File

- `main.slint`: finestra principale, stato condiviso, menu laterale e instradamento degli eventi verso Rust.
- `pages/ciao_page.slint`: contenuto della schermata Ciao.
- `pages/guess_page.slint`: contenuto del gioco Indovinello e visualizzazione del feedback.
- `components/dark_text_field.slint`: campo di testo riutilizzabile con colori espliciti e gestione del focus.
- `components/sidebar_item.slint`: voce selezionabile della barra laterale.
- `assets/`: immagini caricate dall'interfaccia.

Il campo Ciao riceve il focus all'avvio e ogni volta che si seleziona Ciao nel menu. La richiesta è ritardata di 200 ms, così anche iOS può mostrare prima la finestra e poi attivare il campo. Invio viene gestito sia dal callback `accepted` sia dall'evento `Key.Return` delle tastiere mobili. Dopo Invio o Saluta il focus viene rimosso e la tastiera virtuale si chiude; si riapre entrando di nuovo in Ciao. Quando la tastiera è aperta, il contenuto si centra nell'area libera e la foto viene nascosta per lasciare visibile il pulsante Saluta. Il campo passa inoltre alla tastiera il suggerimento di usare la maiuscola a inizio frase; la tastiera può ignorare questo suggerimento. Su iPhone e Android il gioco usa lo stesso tastierino numerico integrato, così i due layout mobili restano allineati.

## Proprietà e callback

Le proprietà `in` ricevono un valore dal componente genitore e lo leggono. Le proprietà `in-out` sono condivise nei due sensi: l'utente modifica il campo, la proprietà si aggiorna e il contenitore può leggere il nuovo valore. L'operatore `<=>` crea questo collegamento bidirezionale.

Una callback rappresenta un evento. Per esempio, `GuessPage` emette `submit_guess` quando si preme Invio o il pulsante **Prova**. `main.slint` inoltra il valore a `MainWindow`; `apps/native/src/lib.rs` registra l'evento con `on_submit_guess` e applica le regole del gioco. Infine Rust aggiorna `game_message`, che viene mostrato da `GuessPage`.

Per il saluto il percorso è analogo: `CiaoPage` invia il nome e la provenienza dell'azione; Rust chiama `ciao_core::greeting` e aggiorna la proprietà `greeting`.

## Modificare i colori

La palette della UI nativa è scritta nei componenti Slint: `#172033` è lo sfondo principale, `#f8fafc` il testo chiaro, `#26364a` le superfici dei campi e `#2563eb` il colore di evidenza. Campi e testi usano colori espliciti per mantenere lo stesso contrasto su piattaforme diverse.
