//! Interfaccia Web in Leptos, allineata alle schermate native Slint.
//!
//! Il browser riusa la logica del saluto di `ciao_core` e presenta le stesse
//! schermate Ciao e Indovinello, con menu laterale e tema scuro.
use leptos::{html, prelude::*};

/// Componente radice della pagina Web.
#[component]
fn App() -> impl IntoView {
    // Stato della schermata Ciao e dei messaggi mostrati sotto ai controlli.
    let (name, set_name) = signal(String::new());
    let (greeting, set_greeting) = signal(String::new());
    let (debug_status, set_debug_status) = signal("DIAGNOSTICA: in attesa".to_owned());
    let (greet_source, set_greet_source) = signal("INVIO".to_owned());

    // Stato del gioco: il segreto viene scelto dal generatore casuale del browser.
    let (guess_input, set_guess_input) = signal(String::new());
    let (game_message, set_game_message) = signal("Indovina un numero da 1 a 100.".to_owned());
    let (secret_number, set_secret_number) = signal(random_number());
    let (attempts, set_attempts) = signal(0_u32);

    // Stato della navigazione e del messaggio informativo per l'uscita dal browser.
    let (current_page, set_current_page) = signal("Ciao".to_owned());
    let (sidebar_open, set_sidebar_open) = signal(false);
    let (ciao_focus_request, set_ciao_focus_request) = signal(0_u32);
    let (exit_notice, set_exit_notice) = signal(String::new());
    let name_input = NodeRef::<html::Input>::new();

    // L'effetto viene eseguito all'apertura e ogni volta che si sceglie Ciao
    // dal menu, anche se la schermata era già selezionata.
    Effect::new(move |_| {
        let _focus_request = ciao_focus_request.get();
        if current_page.get() == "Ciao" {
            if let Some(input) = name_input.get() {
                let _ = input.focus();
            }
        }
    });

    view! {
        <main class="app-shell">
            <section class="app-window" aria-label="Ciao-GUI">
                <div class="page-content">
                    <Show when=move || current_page.get() == "Ciao" fallback=|| ()>
                        <section class="page ciao-page" aria-labelledby="ciao-title">
                            <p class="build-label">"Build: Web"</p>
                            <h1 id="ciao-title">"Ciao-GUI"</h1>
                            <img
                                class="presentation-photo"
                                src="assets/ciao-foto.jpg"
                                alt="Foto di presentazione"
                                width="220"
                                height="150"
                            />

                            <form class="form" on:submit=move |event: leptos::ev::SubmitEvent| {
                                event.prevent_default();
                                let source = greet_source.get();
                                set_greeting.set(ciao_core::greeting(&name.get()));
                                set_debug_status.set(format!("BREAKPOINT GREET: {source}"));
                                // Il prossimo invio senza un click esplicito proviene da Invio.
                                set_greet_source.set("INVIO".to_owned());
                                if let Some(input) = name_input.get() {
                                    let _ = input.blur();
                                }
                            }>
                                <label for="name">"Inserisci il tuo nome"</label>
                                <input
                                    id="name"
                                    name="name"
                                    type="text"
                                    placeholder="Il tuo nome"
                                    autocomplete="name"
                                    bind:value=(name, set_name)
                                    node_ref=name_input
                                />
                                <button
                                    class="primary-button"
                                    type="submit"
                                    on:click=move |event| {
                                        // I click del mouse o del tocco hanno detail > 0;
                                        // la pressione di Invio genera un click sintetico con detail 0.
                                        let source = if event.detail() > 0 { "PULSANTE" } else { "INVIO" };
                                        set_greet_source.set(source.to_owned());
                                    }
                                >"Saluta"</button>
                            </form>

                            <p class="greeting" role="status" aria-live="polite">
                                {move || greeting.get()}
                            </p>
                            <p class="debug-status" role="status" aria-live="polite">
                                {move || debug_status.get()}
                            </p>
                        </section>
                    </Show>

                    <Show when=move || current_page.get() == "Indovina un numero" fallback=|| ()>
                        <section class="page guess-page" aria-labelledby="guess-title">
                            <h1 id="guess-title">"Indovina il numero!"</h1>
                            <p class="instruction">"Ho pensato a un numero da 1 a 100."</p>

                            <form class="form" on:submit=move |event: leptos::ev::SubmitEvent| {
                                event.prevent_default();
                                let parsed = guess_input.get().trim().parse::<u32>();
                                let number = match parsed {
                                    Ok(number) if (1..=100).contains(&number) => number,
                                    Ok(_) => {
                                        set_game_message.set("Inserisci un numero compreso tra 1 e 100.".to_owned());
                                        return;
                                    }
                                    Err(_) => {
                                        set_game_message.set("Inserisci un numero valido.".to_owned());
                                        return;
                                    }
                                };

                                let completed_attempts = attempts.get() + 1;
                                set_attempts.set(completed_attempts);
                                let message = if number < secret_number.get() {
                                    format!("Il numero {number} è troppo basso. Prova con uno più alto.")
                                } else if number > secret_number.get() {
                                    format!("Il numero {number} è troppo alto. Prova con uno più basso.")
                                } else {
                                    set_secret_number.set(random_number());
                                    set_attempts.set(0);
                                    format!("Hai indovinato in {completed_attempts} tentativi! Nuova partita: ho scelto un altro numero.")
                                };

                                set_game_message.set(message);
                                set_guess_input.set(String::new());
                            }>
                                <label for="guess">"La tua ipotesi"</label>
                                <input
                                    id="guess"
                                    name="guess"
                                    type="number"
                                    min="1"
                                    max="100"
                                    inputmode="numeric"
                                    placeholder="La tua ipotesi"
                                    bind:value=(guess_input, set_guess_input)
                                />
                                <button class="primary-button" type="submit">"Prova"</button>
                            </form>

                            <p class="game-message" role="status" aria-live="polite">
                                {move || game_message.get()}
                            </p>
                        </section>
                    </Show>

                    <Show when=move || !exit_notice.get().is_empty() fallback=|| ()>
                        <p class="exit-notice" role="status">{move || exit_notice.get()}</p>
                    </Show>
                </div>

                // Pulsante hamburger fisso: il pannello laterale si sovrappone
                // alla schermata senza spostarne il contenuto.
                <button
                    class="menu-toggle"
                    type="button"
                    aria-label=move || if sidebar_open.get() { "Chiudi menu" } else { "Apri menu" }
                    aria-expanded=move || if sidebar_open.get() { "true" } else { "false" }
                    on:click=move |_| set_sidebar_open.update(|open| *open = !*open)
                >
                    <span></span>
                    <span></span>
                    <span></span>
                </button>

                <Show when=move || sidebar_open.get() fallback=|| ()>
                    <button
                        class="menu-backdrop"
                        type="button"
                        aria-label="Chiudi menu"
                        on:click=move |_| set_sidebar_open.set(false)
                    ></button>
                    <nav class="sidebar" aria-label="Navigazione principale">
                        <p class="sidebar-heading">"NAVIGAZIONE"</p>
                        <button
                            class:active=move || current_page.get() == "Ciao"
                            class="sidebar-item"
                            type="button"
                            on:click=move |_| {
                                set_current_page.set("Ciao".to_owned());
                                set_sidebar_open.set(false);
                                set_ciao_focus_request.update(|request| *request += 1);
                            }
                        >"Ciao"</button>
                        <button
                            class:active=move || current_page.get() == "Indovina un numero"
                            class="sidebar-item"
                            type="button"
                            on:click=move |_| {
                                set_current_page.set("Indovina un numero".to_owned());
                                set_sidebar_open.set(false);
                            }
                        >"Indovinello"</button>
                        <button
                            class="sidebar-item"
                            type="button"
                            on:click=move |_| {
                                set_sidebar_open.set(false);
                                set_exit_notice.set("Per uscire, chiudi questa scheda del browser.".to_owned());
                            }
                        >"Esci"</button>
                    </nav>
                </Show>
            </section>
        </main>
    }
}

/// Restituisce un intero casuale compreso tra 1 e 100 usando il browser.
fn random_number() -> u32 {
    (js_sys::Math::random() * 100.0).floor() as u32 + 1
}

fn main() {
    // Monta l'applicazione Web nel body del documento HTML.
    leptos::mount::mount_to_body(App);
}
