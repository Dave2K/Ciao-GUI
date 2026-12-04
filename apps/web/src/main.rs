//! Interfaccia Web scritta con Leptos.
//!
//! La Web UI riusa `ciao_core::greeting`, così la regola per comporre il saluto
//! è la stessa dell'applicazione nativa Slint.
use leptos::prelude::*;

/// Componente radice della pagina Web.
#[component]
fn App() -> impl IntoView {
    // Un signal è uno stato reattivo: quando cambia, Leptos aggiorna le viste
    // che lo leggono senza dover ridisegnare manualmente tutta la pagina.
    let (name, set_name) = signal(String::new());
    let (greeting, set_greeting) = signal(String::new());

    view! {
        <main class="app">
            <section class="card">
                <h1>"Ciao-GUI"</h1>
                <p class="subtitle">
                    "Una piccola applicazione Rust multipiattaforma."
                </p>

                <form on:submit=move |event: leptos::ev::SubmitEvent| {
                    // Blocca la navigazione HTML predefinita e aggiorna il signal
                    // con la risposta della funzione Rust condivisa.
                    event.prevent_default();
                    set_greeting.set(ciao_core::greeting(&name.get()));
                }>
                    <label for="name">"Inserisci il tuo nome"</label>
                    <input
                        id="name"
                        name="name"
                        type="text"
                        placeholder="Il tuo nome"
                        autocomplete="name"
                        bind:value=(name, set_name)
                    />
                    <button type="submit">"Saluta"</button>
                </form>

                <p class="greeting" role="status" aria-live="polite">
                    {move || greeting.get()}
                </p>
            </section>
        </main>
    }
}

fn main() {
    // Monta il componente App nel body del documento HTML.
    leptos::mount::mount_to_body(App);
}
