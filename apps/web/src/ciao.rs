//! Pagina di saluto della versione Web.

use leptos::{html, prelude::*};

use ciao_i18n::{greeting_message, Locale};

#[component]
pub(super) fn CiaoPage(
    name: ReadSignal<String>,
    set_name: WriteSignal<String>,
    greeting: ReadSignal<String>,
    set_greeting: WriteSignal<String>,
    debug_status: ReadSignal<String>,
    set_debug_status: WriteSignal<String>,
    greet_source: ReadSignal<String>,
    set_greet_source: WriteSignal<String>,
    name_input: NodeRef<html::Input>,
    build_profile: String,
    build_timestamp: String,
) -> impl IntoView {
    view! {
                        <section class="page ciao-page" aria-labelledby="ciao-title">
                            <p class="build-label">"Build: Web"</p>
                            <p class="build-label">{format!("PROFILO: {build_profile}")}</p>
                            <p class="build-label">{format!("Build: {build_timestamp}")}</p>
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
                                let outcome = ciao_core::prepare_greeting(&name.get());
                                set_greeting.set(greeting_message(Locale::default(), &outcome));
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
    }
}
