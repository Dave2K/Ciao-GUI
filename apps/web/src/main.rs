use leptos::prelude::*;

#[component]
fn App() -> impl IntoView {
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
    leptos::mount::mount_to_body(App);
}
