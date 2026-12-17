//! Interfaccia Web in Leptos, allineata alle schermate native Slint.
//!
//! Il browser riusa la logica di saluto e del gioco da `ciao_core` e presenta
//! le schermate Ciao e Indovinello, con menu laterale e tema scuro.
use leptos::{html, prelude::*};
use ciao_core::GuessGame;

mod ciao;
mod guess;
mod todo;
use ciao::CiaoPage;
use guess::{random_number, GuessPage};
use todo::{handle_todo_dialog_keydown, TodoDialogs, TodoPage, TodoState};

/// Componente radice della pagina Web.
#[component]
fn App() -> impl IntoView {
    // Profilo e timestamp vengono incorporati nel WebAssembly durante la build.
    let build_profile = if cfg!(debug_assertions) {
        "DEBUG".to_owned()
    } else {
        "RELEASE".to_owned()
    };
    let build_timestamp = env!("CIAO_GUI_BUILD_TIMESTAMP").to_owned();

    // Stato della schermata Ciao e dei messaggi mostrati sotto ai controlli.
    let (name, set_name) = signal(String::new());
    let (greeting, set_greeting) = signal(String::new());
    let (debug_status, set_debug_status) = signal("DIAGNOSTICA: in attesa".to_owned());
    let (greet_source, set_greet_source) = signal("INVIO".to_owned());

    // Le regole e lo stato della partita sono condivisi con tutte le interfacce.
    // Il browser fornisce soltanto il generatore del numero casuale.
    let (guess_input, set_guess_input) = signal(String::new());
    let (game_message, set_game_message) = signal("Indovina un numero da 1 a 100.".to_owned());
    let (guess_game, set_guess_game) = signal(GuessGame::new(random_number()));

    // Stato della navigazione e del messaggio informativo per l'uscita dal browser.
    let (current_page, set_current_page) = signal("Ciao".to_owned());
    let (sidebar_open, set_sidebar_open) = signal(false);
    let (ciao_focus_request, set_ciao_focus_request) = signal(0_u32);
    let name_input = NodeRef::<html::Input>::new();
    let (guess_focus_request, set_guess_focus_request) = signal(0_u32);
    let guess_input_ref = NodeRef::<html::Input>::new();

        let todo_state = TodoState::new();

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

    // Quando si apre l'indovinello, porta il cursore direttamente sul campo numerico.
    Effect::new(move |_| {
        let _focus_request = guess_focus_request.get();
        if current_page.get() == "Indovina un numero" {
            if let Some(input) = guess_input_ref.get() {
                let _ = input.focus();
            }
        }
    });

        let todo_focus_state = todo_state.clone();
        let todo_keydown_state = todo_state.clone();
        todo_state.install_focus_effect(current_page);

    view! {
        <main class="app-shell">
            <section
                class="app-window"
                aria-label="Ciao-GUI"
                on:keydown:capture=move |event: web_sys::KeyboardEvent| {
                    handle_todo_dialog_keydown(event, &todo_keydown_state);
                }
            >
                <div class="page-content" class:ciao-page-active=move || current_page.get() == "Ciao" class:todo-page-active=move || current_page.get() == "To Do">
                    <Show when=move || current_page.get() == "Ciao" fallback=|| ()>
                        <CiaoPage
                            name=name
                            set_name=set_name
                            greeting=greeting
                            set_greeting=set_greeting
                            debug_status=debug_status
                            set_debug_status=set_debug_status
                            greet_source=greet_source
                            set_greet_source=set_greet_source
                            name_input=name_input
                            build_profile=build_profile.clone()
                            build_timestamp=build_timestamp.clone()
                        />
                    </Show>

                    <Show when=move || current_page.get() == "Indovina un numero" fallback=|| ()>
                        <GuessPage
                            guess_input=guess_input
                            set_guess_input=set_guess_input
                            game_message=game_message
                            set_game_message=set_game_message
                            guess_game=guess_game
                            set_guess_game=set_guess_game
                            guess_input_ref=guess_input_ref
                        />
                    </Show>

                    <TodoPage current_page=current_page state=todo_state.clone() />


                </div>

                <TodoDialogs state=todo_state />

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
                </Show>

                <nav class="sidebar" class:open=move || sidebar_open.get() aria-label="Navigazione principale">
                    <div class="sidebar-brand">
                        <span class="sidebar-brand-mark">"✓"</span>
                        <span>"Ciao-GUI"</span>
                    </div>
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
                    >
                        <img class="sidebar-icon" src="assets/icons/home.svg" alt="" aria-hidden="true" />
                        <span>"Ciao"</span>
                    </button>
                    <button
                        class:active=move || current_page.get() == "Indovina un numero"
                        class="sidebar-item"
                        type="button"
                        on:click=move |_| {
                            set_current_page.set("Indovina un numero".to_owned());
                            set_sidebar_open.set(false);
                            set_guess_focus_request.update(|request| *request += 1);
                        }
                    >
                        <img class="sidebar-icon" src="assets/icons/puzzle.svg" alt="" aria-hidden="true" />
                        <span>"Indovinello"</span>
                    </button>
                    <button
                        class:active=move || current_page.get() == "To Do"
                        class="sidebar-item"
                        type="button"
                        on:click=move |_| {
                            set_current_page.set("To Do".to_owned());
                            set_sidebar_open.set(false);
                            todo_focus_state.request_group_focus();
                        }
                    >
                        <img class="sidebar-icon" src="assets/icons/list-checks.svg" alt="" aria-hidden="true" />
                        <span>"To Do"</span>
                    </button>
                    <div class="sidebar-spacer"></div>
                    <p class="sidebar-footer">"Semplice. Elegante. Su misura per te."</p>
                </nav>
            </section>
        </main>
    }
}


fn main() {
    // Monta l'applicazione Web nel body del documento HTML.
    leptos::mount::mount_to_body(App);
}
