//! Interfaccia Web in Leptos, allineata alle schermate native Slint.
//!
//! Il browser riusa la logica di saluto e del gioco da `ciao_core` e presenta
//! le schermate Ciao e Indovinello, con menu laterale e tema scuro.
use leptos::{html, prelude::*};
use ciao_core::{GuessGame, TodoArchive};
use rexie::{ObjectStore, Rexie, TransactionMode};
use wasm_bindgen::{closure::Closure, JsCast};
use wasm_bindgen_futures::{spawn_local, JsFuture};

/// Riga della lista compatta, allineata al modello piatto usato dalla UI nativa.
#[derive(Clone)]
struct TodoListRow {
    key: String,
    group_id: String,
    task_id: String,
    label: String,
    is_group: bool,
    is_empty: bool,
}

fn todo_list_rows(archive: &TodoArchive, expanded_group_id: &str) -> Vec<TodoListRow> {
    let mut rows = Vec::new();

    let mut groups = archive.groups.clone();
    groups.sort_by(|left, right| left.name.to_lowercase().cmp(&right.name.to_lowercase()));

    for group in &groups {
        rows.push(TodoListRow {
            key: format!("group:{}", group.id),
            group_id: group.id.clone(),
            task_id: String::new(),
            label: group.name.clone(),
            is_group: true,
            is_empty: false,
        });

        if group.id != expanded_group_id {
            continue;
        }

        if group.tasks.is_empty() {
            rows.push(TodoListRow {
                key: format!("empty:{}", group.id),
                group_id: group.id.clone(),
                task_id: String::new(),
                label: String::new(),
                is_group: false,
                is_empty: true,
            });
        } else {
            let mut tasks = group.tasks.clone();
            tasks.sort_by(|left, right| left.text.to_lowercase().cmp(&right.text.to_lowercase()));
            for task in &tasks {
                rows.push(TodoListRow {
                    key: format!("task:{}", task.id),
                    group_id: group.id.clone(),
                    task_id: task.id.clone(),
                    label: task.text.clone(),
                    is_group: false,
                    is_empty: false,
                });
            }
        }
    }

    rows
}

fn todo_task_completed(archive: &TodoArchive, group_id: &str, task_id: &str) -> bool {
    archive.groups.iter()
        .find(|group| group.id == group_id)
        .and_then(|group| group.tasks.iter().find(|task| task.id == task_id))
        .map(|task| task.completed)
        .unwrap_or(false)
}


/// Normalizza i nomi con le stesse regole dei controlli duplicati di ciao-core.
fn todo_duplicate_key(value: &str) -> String {
    value.trim().to_lowercase()
}

/// Seleziona il gruppo già esistente quando si tenta di crearne un duplicato.
fn todo_select_duplicate_group(
    archive: &TodoArchive,
    name: &str,
    set_selected_group_id: WriteSignal<String>,
    set_selected_task_id: WriteSignal<String>,
    set_expanded_group_id: WriteSignal<String>,
    set_duplicate_target: WriteSignal<(String, String)>,
) -> bool {
    let key = todo_duplicate_key(name);
    let Some(group) = archive.groups.iter().find(|group| todo_duplicate_key(&group.name) == key) else {
        return false;
    };
    let group_id = group.id.clone();
    set_selected_group_id.set(group_id.clone());
    set_selected_task_id.set(String::new());
    set_expanded_group_id.set(group_id.clone());
    set_duplicate_target.set((group_id, String::new()));
    true
}

/// Seleziona l'attività già esistente nel gruppo quando si tenta di duplicarla.
fn todo_select_duplicate_task(
    archive: &TodoArchive,
    group_id: &str,
    text: &str,
    set_selected_group_id: WriteSignal<String>,
    set_selected_task_id: WriteSignal<String>,
    set_expanded_group_id: WriteSignal<String>,
    set_duplicate_target: WriteSignal<(String, String)>,
) -> bool {
    let key = todo_duplicate_key(text);
    let Some(group) = archive.groups.iter().find(|group| group.id == group_id) else {
        return false;
    };
    let Some(task) = group.tasks.iter().find(|task| todo_duplicate_key(&task.text) == key) else {
        return false;
    };
    let task_id = task.id.clone();
    set_selected_group_id.set(group_id.to_owned());
    set_selected_task_id.set(task_id.clone());
    set_expanded_group_id.set(group_id.to_owned());
    set_duplicate_target.set((group_id.to_owned(), task_id));
    true
}

/// Scorre la vista visibile fino al gruppo o all'attività individuata.
fn scroll_to_todo_duplicate(group_id: &str, task_id: &str) {
    let Some(document) = web_sys::window().and_then(|window| window.document()) else {
        return;
    };
    for layout in ["desktop", "mobile"] {
        let element_id = if task_id.is_empty() {
            format!("todo-group-{layout}-{group_id}")
        } else {
            format!("todo-task-{layout}-{task_id}")
        };
        if let Some(element) = document.get_element_by_id(&element_id) {
            element.scroll_into_view();
        }
    }
}

/// Avvia l'evidenziazione dopo la chiusura dell'avviso e porta la voce al centro.
fn trigger_todo_duplicate_highlight(
    target: (String, String),
    set_highlight: WriteSignal<(String, String)>,
) {
    if target.0.is_empty() {
        return;
    }
    set_highlight.set((String::new(), String::new()));
    let fallback_target = target.clone();
    if let Some(window) = web_sys::window() {
        let callback = Closure::<dyn FnMut(f64)>::new(move |_| {
            set_highlight.set(target.clone());
            scroll_to_todo_duplicate(&target.0, &target.1);
        });
        if window.request_animation_frame(callback.as_ref().unchecked_ref()).is_ok() {
            callback.forget();
        } else {
            drop(callback);
            set_highlight.set(fallback_target.clone());
            scroll_to_todo_duplicate(&fallback_target.0, &fallback_target.1);
        }
    } else {
        set_highlight.set(fallback_target.clone());
        scroll_to_todo_duplicate(&fallback_target.0, &fallback_target.1);
    }
}

#[component]
fn TodoMobileRow(
    row: TodoListRow,
    archive: ReadSignal<TodoArchive>,
    set_archive: WriteSignal<TodoArchive>,
    set_status: WriteSignal<String>,
    expanded_group_id: ReadSignal<String>,
    set_expanded_group_id: WriteSignal<String>,
    selected_group_id: ReadSignal<String>,
    selected_task_id: ReadSignal<String>,
    set_selected_group_id: WriteSignal<String>,
    set_selected_task_id: WriteSignal<String>,
    set_delete_request: WriteSignal<(String, String)>,
    duplicate_highlight: ReadSignal<(String, String)>,
) -> impl IntoView {
    let group_id = StoredValue::new(row.group_id.clone());
    let group_id_for_expand = StoredValue::new(row.group_id.clone());
    let group_id_for_aria = StoredValue::new(row.group_id.clone());
    let group_id_for_chevron = StoredValue::new(row.group_id.clone());
    let group_id_for_count = StoredValue::new(row.group_id.clone());
    let group_id_for_delete = StoredValue::new(row.group_id.clone());
    let group_id_for_check = StoredValue::new(row.group_id.clone());
    let group_id_for_pressed = StoredValue::new(row.group_id.clone());
    let group_id_for_check_label = StoredValue::new(row.group_id.clone());
    let group_id_for_toggle = StoredValue::new(row.group_id.clone());
    let group_id_for_icon = StoredValue::new(row.group_id.clone());
    let group_id_for_completed_class = StoredValue::new(row.group_id.clone());
    let group_id_for_selected_class = StoredValue::new(row.group_id.clone());
    let group_id_for_select = StoredValue::new(row.group_id.clone());
    let group_id_for_task_delete = StoredValue::new(row.group_id.clone());
    let group_id_for_duplicate_highlight = StoredValue::new(row.group_id.clone());

    let task_id_for_duplicate_highlight = StoredValue::new(row.task_id.clone());
    let task_id_for_check = StoredValue::new(row.task_id.clone());
    let task_id_for_pressed = StoredValue::new(row.task_id.clone());
    let task_id_for_check_label = StoredValue::new(row.task_id.clone());
    let task_id_for_toggle = StoredValue::new(row.task_id.clone());
    let task_id_for_icon = StoredValue::new(row.task_id.clone());
    let task_id_for_completed_class = StoredValue::new(row.task_id.clone());
    let task_id_for_selected_class = StoredValue::new(row.task_id.clone());
    let task_id_for_select = StoredValue::new(row.task_id.clone());
    let task_id_for_delete = StoredValue::new(row.task_id.clone());

    let group_label = StoredValue::new(row.label.clone());
    let task_label = StoredValue::new(row.label.clone());
    let is_group = row.is_group;
    let is_empty = row.is_empty;
    let row_dom_id = if is_group {
        format!("todo-group-mobile-{}", row.group_id)
    } else if is_empty {
        String::new()
    } else {
        format!("todo-task-mobile-{}", row.task_id)
    };
    let is_duplicate_highlight = move || {
        let target = duplicate_highlight.get();
        !is_empty
            && target.0 == group_id_for_duplicate_highlight.get_value()
            && (if is_group {
                target.1.is_empty()
            } else {
                target.1 == task_id_for_duplicate_highlight.get_value()
            })
    };

    let group_count = {
        let archive = archive;
        move || archive.get().groups.iter()
            .find(|item| item.id == group_id_for_count.get_value())
            .map(|item| item.tasks.len())
            .unwrap_or(0)
            .to_string()
    };
    let is_checked = {
        let archive = archive;
        move || todo_task_completed(&archive.get(), &group_id_for_check.get_value(), &task_id_for_check.get_value())
    };
    let is_pressed = {
        let archive = archive;
        move || if todo_task_completed(&archive.get(), &group_id_for_pressed.get_value(), &task_id_for_pressed.get_value()) { "true" } else { "false" }
    };
    let check_label = {
        let archive = archive;
        move || if todo_task_completed(&archive.get(), &group_id_for_check_label.get_value(), &task_id_for_check_label.get_value()) { "Riapri attività" } else { "Completa attività" }
    };
    let is_completed = {
        let archive = archive;
        move || todo_task_completed(&archive.get(), &group_id_for_completed_class.get_value(), &task_id_for_completed_class.get_value())
    };
    let is_selected = move || selected_group_id.get() == group_id_for_selected_class.get_value()
        && selected_task_id.get() == task_id_for_selected_class.get_value();

    view! {
        <div
            id=row_dom_id
            class:duplicate-highlight=is_duplicate_highlight
            class=move || {
            if is_group {
                "todo-mobile-group"
            } else if is_empty {
                "todo-mobile-empty"
            } else {
                "todo-task todo-mobile-task-row"
            }
        }>
            <Show when=move || is_group fallback=|| ()>
                <div class="todo-mobile-group-heading">
                    <button
                        class="todo-mobile-group-select"
                        type="button"
                        aria-expanded=move || if expanded_group_id.get() == group_id_for_aria.get_value() { "true" } else { "false" }
                        on:click=move |_| {
                            set_selected_group_id.set(group_id.get_value());
                            set_selected_task_id.set(String::new());
                            if expanded_group_id.get() == group_id_for_expand.get_value() {
                                set_expanded_group_id.set(String::new());
                            } else {
                                set_expanded_group_id.set(group_id_for_expand.get_value());
                            }
                        }
                    >
                        <span class="todo-mobile-chevron">{move || if expanded_group_id.get() == group_id_for_chevron.get_value() { "⌄" } else { "›" }}</span>
                        <span class="todo-mobile-group-name">{group_label.get_value()}</span>
                        <span class="todo-group-count">{group_count}</span>
                    </button>
                    <button
                        class="todo-icon-button todo-delete-button"
                        type="button"
                        aria-label="Elimina gruppo"
                        title="Elimina gruppo"
                        on:click=move |_| set_delete_request.set((group_id_for_delete.get_value(), String::new()))
                    >
                        <img class="todo-action-icon" src="assets/icons/trash-2.svg" alt="" aria-hidden="true" />
                    </button>
                </div>
            </Show>
            <Show when=move || !is_group && !is_empty fallback=|| ()>
                <button
                    class="todo-check"
                    class:checked=is_checked
                    type="button"
                    aria-pressed=is_pressed
                    aria-label=check_label
                    on:click=move |_| {
                        let mut updated_archive = archive.get();
                        match updated_archive.toggle_task(&group_id_for_toggle.get_value(), &task_id_for_toggle.get_value()) {
                            Ok(_) => {
                                set_selected_group_id.set(group_id_for_toggle.get_value());
                                set_selected_task_id.set(task_id_for_toggle.get_value());
                                set_expanded_group_id.set(group_id_for_toggle.get_value());
                                persist_todo_archive(updated_archive, set_archive, set_status);
                            }
                            Err(error) => set_status.set(error),
                        }
                    }
                >
                    {move || if todo_task_completed(&archive.get(), &group_id_for_icon.get_value(), &task_id_for_icon.get_value()) { "✓" } else { "" }}
                </button>
                <button
                    class="todo-task-label"
                    class:completed=is_completed
                    class:selected=is_selected
                    type="button"
                    on:click=move |_| {
                        set_selected_group_id.set(group_id_for_select.get_value());
                        set_selected_task_id.set(task_id_for_select.get_value());
                        set_expanded_group_id.set(group_id_for_select.get_value());
                    }
                >
                    {task_label.get_value()}
                </button>
                <button
                    class="todo-icon-button todo-delete-button"
                    type="button"
                    aria-label="Elimina attività"
                    title="Elimina attività"
                    on:click=move |_| set_delete_request.set((group_id_for_task_delete.get_value(), task_id_for_delete.get_value()))
                >
                    <img class="todo-action-icon" src="assets/icons/trash-2.svg" alt="" aria-hidden="true" />
                </button>
            </Show>
            <Show when=move || is_empty fallback=|| ()>
                <p class="todo-empty">"Questo gruppo non contiene ancora attività."</p>
            </Show>
        </div>
    }
}

/// Componente radice della pagina Web.
#[component]
fn App() -> impl IntoView {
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

    // Ogni browser mantiene un archivio IndexedDB indipendente dall'installazione nativa.
    let (todo_archive, set_todo_archive) = signal(TodoArchive::new());
    let (todo_group_input, set_todo_group_input) = signal(String::new());
    let (todo_task_input, set_todo_task_input) = signal(String::new());
    let (todo_task_focus_request, set_todo_task_focus_request) = signal(0_u32);
    let todo_task_input_ref = NodeRef::<html::Input>::new();
    let todo_task_input_mobile_ref = NodeRef::<html::Input>::new();
    let (todo_selected_group_id, set_todo_selected_group_id) = signal(String::new());
    let (todo_expanded_group_id, set_todo_expanded_group_id) = signal(String::new());
    let (todo_selected_task_id, set_todo_selected_task_id) = signal(String::new());
    // Coppia (gruppo, attività): attività vuota significa eliminazione del gruppo.
    let (todo_delete_request, set_todo_delete_request) = signal((String::new(), String::new()));
    let (todo_import_confirm_open, set_todo_import_confirm_open) = signal(false);
    let (todo_duplicate_alert_open, set_todo_duplicate_alert_open) = signal(false);
    let (todo_duplicate_target, set_todo_duplicate_target) = signal((String::new(), String::new()));
    let (todo_duplicate_highlight, set_todo_duplicate_highlight) = signal((String::new(), String::new()));
    let (todo_status, set_todo_status) = signal("Apertura archivio locale…".to_owned());
    let todo_import_input = NodeRef::<html::Input>::new();

    // Carica i dati locali all'avvio senza attendere il caricamento della UI.
    spawn_local(async move {
        match load_todo_archive().await {
            Ok(archive) => {
                set_todo_archive.set(archive);
                set_todo_status.set("Archivio locale pronto.".to_owned());
            }
            Err(error) => set_todo_status.set(format!("Archivio locale non disponibile: {error}")),
        }
    });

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

    // Dopo la creazione di un gruppo, il campo attività viene montato
    // dalla vista selezionata e riceve il focus tramite questo effetto.
    Effect::new(move |_| {
        let _focus_request = todo_task_focus_request.get();
        // I due campi esistono entrambi nel DOM, ma uno è nascosto dal layout responsive.
        // Il browser ignora focus() sul campo non visibile.
        if let Some(input) = todo_task_input_mobile_ref.get() {
            let _ = input.focus();
        }
        if let Some(input) = todo_task_input_ref.get() {
            let _ = input.focus();
        }
    });

    view! {
        <main class="app-shell">
            <section class="app-window" aria-label="Ciao-GUI">
                <div class="page-content" class:todo-page-active=move || current_page.get() == "To Do">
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
                                let input = guess_input.get();
                                let mut game = guess_game.get();
                                let outcome = game.submit_guess(&input, random_number);
                                set_guess_game.set(game);
                                set_game_message.set(outcome.message());
                                if outcome.should_clear_input() {
                                    set_guess_input.set(String::new());
                                }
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

                    <Show when=move || current_page.get() == "To Do" fallback=|| ()>
                        <section class="page todo-page" aria-labelledby="todo-title">
                            <header class="todo-header">
                                <div class="todo-title-block">
                                    <h1 id="todo-title">"To Do"</h1>
                                    <p class="instruction">"Organizza le tue attività per gruppi."</p>
                                </div>
                                <div class="todo-actions">
                                    <input
                                        node_ref=todo_import_input
                                        class="todo-file-input"
                                        type="file"
                                        accept=".json,application/json"
                                        on:change=move |_| {
                                            let selected_file = todo_import_input.get()
                                                .and_then(|input| input.files())
                                                .and_then(|files| files.get(0));
                                            let Some(file) = selected_file else { return; };
                                            let promise = file.text();
                                            spawn_local(async move {
                                                let result = match JsFuture::from(promise).await {
                                                    Ok(value) => value.as_string()
                                                        .ok_or_else(|| "Il file non contiene testo.".to_owned())
                                                        .and_then(|json| TodoArchive::from_json(&json)),
                                                    Err(error) => Err(format!("Lettura del file fallita: {error:?}")),
                                                };
                                                match result {
                                                    Ok(archive) => {
                                                        let selected_group_id = archive.groups
                                                            .first()
                                                            .map(|group| group.id.clone())
                                                            .unwrap_or_default();
                                                        let group_count = archive.groups.len();
                                                        let task_count = archive.groups.iter()
                                                            .map(|group| group.tasks.len())
                                                            .sum::<usize>();
                                                        set_todo_expanded_group_id.set(selected_group_id.clone());
                                                        set_todo_selected_group_id.set(selected_group_id);
                                                        set_todo_selected_task_id.set(String::new());
                                                        set_todo_archive.set(archive.clone());
                                                        set_todo_status.set("Salvataggio dell'archivio importato…".to_owned());
                                                        spawn_local(async move {
                                                            match save_todo_archive(&archive).await {
                                                                Ok(()) => set_todo_status.set(format!(
                                                                    "Archivio importato: {group_count} gruppi e {task_count} attività."
                                                                )),
                                                                Err(error) => set_todo_status.set(format!(
                                                                    "Salvataggio non riuscito: {error}"
                                                                )),
                                                            }
                                                        });
                                                    }
                                                    Err(error) => set_todo_status.set(error),
                                                }
                                            });
                                            if let Some(input) = todo_import_input.get() {
                                                input.set_value("");
                                            }
                                        }
                                    />
                                    <button
                                        class="todo-button"
                                        type="button"
                                        on:click=move |_| set_todo_import_confirm_open.set(true)
                                        aria-label="Importa archivio"
                                        title="Importa archivio"
                                    >
                                        <img class="todo-button-icon" src="assets/icons/import.svg" alt="" aria-hidden="true" />
                                        <span>"Importa"</span>
                                    </button>
                                    <a
                                        class="todo-button"
                                        href=move || {
                                            let json = todo_archive.get().to_json().unwrap_or_default();
                                            let encoded = js_sys::encode_uri_component(&json).as_string().unwrap_or_default();
                                            format!("data:application/json;charset=utf-8,{encoded}")
                                        }
                                        download="todo.json"
                                        aria-label="Esporta archivio"
                                        title="Esporta archivio"
                                    >
                                        <img class="todo-button-icon" src="assets/icons/export.svg" alt="" aria-hidden="true" />
                                        <span>"Esporta"</span>
                                    </a>
                                </div>
                            </header>

                            <div class="todo-workspace">
                                <section class="todo-panel todo-groups-panel" aria-label="Gruppi">
                                    <header class="todo-panel-heading">
                                        <h2>"Gruppi"</h2>
                                        <span class="todo-count">{move || todo_archive.get().groups.len().to_string()}</span>
                                    </header>
                                    <div class="todo-create-row">
                                        <input
                                            class="todo-input"
                                            type="text"
                                            placeholder="Nuovo gruppo"
                                            autocomplete="off"
                                            bind:value=(todo_group_input, set_todo_group_input)
                                            on:keydown=move |event: web_sys::KeyboardEvent| {
                                                if event.key() == "Enter" {
                                                    event.prevent_default();
                                                    let mut archive = todo_archive.get();
                                                    match archive.add_group(&todo_group_input.get()) {
                                                        Ok(id) => {
                                                            set_todo_expanded_group_id.set(id.clone());
                                                            set_todo_selected_group_id.set(id);
                                                            set_todo_selected_task_id.set(String::new());
                                                            set_todo_group_input.set(String::new());
                                                            set_todo_task_focus_request.update(|request| *request += 1);
                                                            persist_todo_archive(archive, set_todo_archive, set_todo_status);
                                                        }
                                                        Err(error) => {
                                                            if error.starts_with("Esiste già ") {
                                                                todo_select_duplicate_group(
                                                                    &archive,
                                                                    &todo_group_input.get(),
                                                                    set_todo_selected_group_id,
                                                                    set_todo_selected_task_id,
                                                                    set_todo_expanded_group_id,
                                                                    set_todo_duplicate_target,
                                                                );
                                                                set_todo_duplicate_alert_open.set(true);
                                                            }
                                                            set_todo_status.set(error);
                                                        },
                                                    }
                                                }
                                            }
                                        />
                                        <button
                                            class="todo-button todo-add-button"
                                            type="button"
                                            on:click=move |_| {
                                                let mut archive = todo_archive.get();
                                                match archive.add_group(&todo_group_input.get()) {
                                                    Ok(id) => {
                                                        set_todo_expanded_group_id.set(id.clone());
                                                        set_todo_selected_group_id.set(id);
                                                        set_todo_selected_task_id.set(String::new());
                                                        set_todo_group_input.set(String::new());
                                                        set_todo_task_focus_request.update(|request| *request += 1);
                                                        persist_todo_archive(archive, set_todo_archive, set_todo_status);
                                                    }
                                                    Err(error) => {
                                                        if error.starts_with("Esiste già ") {
                                                                todo_select_duplicate_group(
                                                                    &archive,
                                                                    &todo_group_input.get(),
                                                                    set_todo_selected_group_id,
                                                                    set_todo_selected_task_id,
                                                                    set_todo_expanded_group_id,
                                                                    set_todo_duplicate_target,
                                                                );
                                                                set_todo_duplicate_alert_open.set(true);
                                                            }
                                                        set_todo_status.set(error);
                                                    },
                                                }
                                            }
                                            aria-label="Crea gruppo"
                                            title="Crea gruppo"
                                        >
                                            <img class="todo-button-icon" src="assets/icons/folder-plus.svg" alt="" aria-hidden="true" />
                                        </button>
                                    </div>
                                    <div class="todo-group-list">
                                        <For
                                            each=move || {
                                                let mut groups = todo_archive.get().groups;
                                                groups.sort_by(|left, right| left.name.to_lowercase().cmp(&right.name.to_lowercase()));
                                                groups
                                            }
                                            key=|group| group.id.clone()
                                            children=move |group| {
                                                let group_id = group.id.clone();
                                                let group_id_for_class = group.id.clone();
                                                let group_id_for_delete = group.id.clone();
                                                let group_id_for_count = group.id.clone();
                                                let group_id_for_duplicate_highlight = group.id.clone();
                                                let group_dom_id = format!("todo-group-desktop-{}", group.id);
                                                view! {
                                                    <div
                                                        id=group_dom_id
                                                        class="todo-group-item"
                                                        class:active=move || todo_selected_group_id.get() == group_id_for_class
                                                        class:duplicate-highlight=move || {
                                                            let target = todo_duplicate_highlight.get();
                                                            target.0 == group_id_for_duplicate_highlight && target.1.is_empty()
                                                        }
                                                    >
                                                        <button
                                                            class="todo-group-select"
                                                            type="button"
                                                            on:click=move |_| {
                                                                set_todo_selected_group_id.set(group_id.clone());
                                                                set_todo_selected_task_id.set(String::new());
                                                                set_todo_expanded_group_id.set(group_id.clone());
                                                                set_todo_expanded_group_id.set(group_id.clone());
                                                            }
                                                        >
                                                            <span class="todo-group-name">{group.name.clone()}</span>
                                                            <span class="todo-group-count">{move || {
                                                                todo_archive.get().groups.iter()
                                                                    .find(|item| item.id == group_id_for_count)
                                                                    .map(|item| item.tasks.len())
                                                                    .unwrap_or(0)
                                                                    .to_string()
                                                            }}</span>
                                                        </button>
                                                        <button
                                                            class="todo-icon-button todo-delete-button"
                                                            type="button"
                                                            aria-label="Elimina gruppo"
                                                            title="Elimina gruppo"
                                                            on:click=move |_| {
                                                                set_todo_delete_request.set((group_id_for_delete.clone(), String::new()));
                                                            }
                                                        >
                                                            <img class="todo-action-icon" src="assets/icons/trash-2.svg" alt="" aria-hidden="true" />
                                                        </button>
                                                    </div>
                                                }
                                            }
                                        />
                                        <Show when=move || todo_archive.get().groups.is_empty() fallback=|| ()>
                                            <p class="todo-empty">"Non ci sono ancora gruppi. Creane uno, ad esempio Spesa."</p>
                                        </Show>
                                    </div>
                                </section>

                                <section class="todo-panel todo-tasks-panel" aria-label="Attività del gruppo selezionato">
                                    <Show
                                        when=move || !todo_selected_group_id.get().is_empty()
                                        fallback=|| view! {
                                            <div class="todo-no-group">
                                                <img src="assets/icons/list-checks.svg" alt="" aria-hidden="true" />
                                                <h2>"Le tue attività"</h2>
                                                <p>"Seleziona un gruppo per visualizzarne le attività."</p>
                                            </div>
                                        }
                                    >
                                        <For
                                            each=move || {
                                                todo_archive.get().groups
                                                    .into_iter()
                                                    .filter(|group| group.id == todo_selected_group_id.get())
                                                    .collect::<Vec<_>>()
                                            }
                                            key=|group| group.id.clone()
                                            children=move |group| {
                                                let group_id = group.id.clone();
                                                let group_id_for_count = group.id.clone();
                                                let group_id_for_input = group.id.clone();
                                                let group_id_for_task_list = group.id.clone();
                                                let group_id_for_task_actions = group.id.clone();
                                                let group_id_for_empty = group.id.clone();
                                                let group_name = group.name.clone();
                                                view! {
                                                    <header class="todo-panel-heading todo-task-heading">
                                                        <h2>{group_name}</h2>
                                                        <span class="todo-count">{move || {
                                                            todo_archive.get().groups.iter()
                                                                .find(|item| item.id == group_id_for_count)
                                                                .map(|item| item.tasks.len())
                                                                .unwrap_or(0)
                                                                .to_string()
                                                        }}</span>
                                                    </header>
                                                    <div class="todo-create-row">
                                                        <input
                                                            class="todo-input"
                                                            type="text"
                                                            placeholder="Nuova attività"
                                                            autocomplete="off"
                                                            node_ref=todo_task_input_ref
                                                            bind:value=(todo_task_input, set_todo_task_input)
                                                            on:keydown=move |event: web_sys::KeyboardEvent| {
                                                                if event.key() == "Enter" {
                                                                    event.prevent_default();
                                                                    let mut archive = todo_archive.get();
                                                                    match archive.add_task(&group_id_for_input, &todo_task_input.get()) {
                                                                        Ok(id) => {
                                                                            set_todo_selected_task_id.set(id);
                                                                            set_todo_expanded_group_id.set(group_id_for_input.clone());
                                                                            set_todo_task_input.set(String::new());
                                                                            persist_todo_archive(archive, set_todo_archive, set_todo_status);
                                                                        }
                                                                        Err(error) => {
                                                                            if error.starts_with("Esiste già ") {
                                                                            todo_select_duplicate_task(
                                                                                &archive,
                                                                                &group_id_for_input,
                                                                                &todo_task_input.get(),
                                                                                set_todo_selected_group_id,
                                                                                set_todo_selected_task_id,
                                                                                set_todo_expanded_group_id,
                                                                                set_todo_duplicate_target,
                                                                            );
                                                                            set_todo_duplicate_alert_open.set(true);
                                                                        }
                                                                            set_todo_status.set(error);
                                                                        },
                                                                    }
                                                                }
                                                            }
                                                        />
                                                        <button
                                                            class="todo-button todo-add-button"
                                                            type="button"
                                                            on:click=move |_| {
                                                                let mut archive = todo_archive.get();
                                                                match archive.add_task(&group_id, &todo_task_input.get()) {
                                                                    Ok(id) => {
                                                                        set_todo_selected_task_id.set(id);
                                                                        set_todo_expanded_group_id.set(group_id.clone());
                                                                        set_todo_task_input.set(String::new());
                                                                        persist_todo_archive(archive, set_todo_archive, set_todo_status);
                                                                    }
                                                                    Err(error) => {
                                                                        if error.starts_with("Esiste già ") {
                                                                            todo_select_duplicate_task(
                                                                                &archive,
                                                                                &group_id,
                                                                                &todo_task_input.get(),
                                                                                set_todo_selected_group_id,
                                                                                set_todo_selected_task_id,
                                                                                set_todo_expanded_group_id,
                                                                                set_todo_duplicate_target,
                                                                            );
                                                                            set_todo_duplicate_alert_open.set(true);
                                                                        }
                                                                        set_todo_status.set(error);
                                                                    },
                                                                }
                                                            }
                                                            aria-label="Aggiungi attività"
                                                            title="Aggiungi attività"
                                                        >
                                                            <img class="todo-button-icon" src="assets/icons/list-plus.svg" alt="" aria-hidden="true" />
                                                        </button>
                                                    </div>
                                                    <div class="todo-task-list">
                                                        <For
                                                            each=move || {
                                                                let mut tasks = todo_archive.get().groups.into_iter()
                                                                    .find(|item| item.id == group_id_for_task_list)
                                                                    .map(|item| item.tasks)
                                                                    .unwrap_or_default();
                                                                tasks.sort_by(|left, right| left.text.to_lowercase().cmp(&right.text.to_lowercase()));
                                                                tasks
                                                            }
                                                            key=|task| task.id.clone()
                                                            children=move |task| {
                                                                let task_id = task.id.clone();
                                                                let task_id_for_toggle = task.id.clone();
                                                                let task_id_for_select = task.id.clone();
                                                                let task_id_for_selection_class = task.id.clone();
                                                                let task_id_for_delete = task.id.clone();
                                                                let task_id_for_completed_class = task.id.clone();
                                                                let task_id_for_completed_aria = task.id.clone();
                                                                let task_id_for_completed_label = task.id.clone();
                                                                let task_id_for_completed_icon = task.id.clone();
                                                                let group_id_for_duplicate_highlight = group_id_for_task_actions.clone();
                                                                let task_id_for_duplicate_highlight = task.id.clone();
                                                                let task_dom_id = format!("todo-task-desktop-{}", task.id);
                                                                let group_id_for_toggle = group_id_for_task_actions.clone();
                                                                let group_id_for_select = group_id_for_task_actions.clone();
                                                                let group_id_for_selection_class = group_id_for_task_actions.clone();
                                                                let group_id_for_class = group_id_for_task_actions.clone();
                                                                let group_id_for_delete = group_id_for_task_actions.clone();
                                                                let group_id_for_completed_class = group_id_for_task_actions.clone();
                                                                let group_id_for_completed_aria = group_id_for_task_actions.clone();
                                                                let group_id_for_completed_label = group_id_for_task_actions.clone();
                                                                let group_id_for_completed_icon = group_id_for_task_actions.clone();
                                                                view! {
                                                                    <div
                                                                        id=task_dom_id
                                                                        class="todo-task"
                                                                        class:duplicate-highlight=move || {
                                                                            let target = todo_duplicate_highlight.get();
                                                                            target.0 == group_id_for_duplicate_highlight
                                                                                && target.1 == task_id_for_duplicate_highlight
                                                                        }
                                                                    >
                                                                        <button
                                                                            class="todo-check"
                                                                            class:checked=move || todo_archive.get().groups.iter()
                                                                                .find(|item| item.id == group_id_for_completed_class)
                                                                                .and_then(|item| item.tasks.iter().find(|item| item.id == task_id_for_completed_class))
                                                                                .map(|item| item.completed)
                                                                                .unwrap_or(false)
                                                                            type="button"
                                                                            aria-pressed=move || if todo_archive.get().groups.iter()
                                                                                .find(|item| item.id == group_id_for_completed_aria)
                                                                                .and_then(|item| item.tasks.iter().find(|item| item.id == task_id_for_completed_aria))
                                                                                .map(|item| item.completed)
                                                                                .unwrap_or(false) { "true" } else { "false" }
                                                                            aria-label=move || if todo_archive.get().groups.iter()
                                                                                .find(|item| item.id == group_id_for_completed_label)
                                                                                .and_then(|item| item.tasks.iter().find(|item| item.id == task_id_for_completed_label))
                                                                                .map(|item| item.completed)
                                                                                .unwrap_or(false) { "Riapri attività" } else { "Completa attività" }
                                                                            on:click=move |_| {
                                                                                let mut archive = todo_archive.get();
                                                                                match archive.toggle_task(&group_id_for_toggle, &task_id_for_toggle) {
                                                                                    Ok(_) => {
                                                                                        set_todo_selected_group_id.set(group_id_for_toggle.clone());
                                                                                        set_todo_selected_task_id.set(task_id_for_toggle.clone());
                                                                                        set_todo_expanded_group_id.set(group_id_for_toggle.clone());
                                                                                        persist_todo_archive(archive, set_todo_archive, set_todo_status);
                                                                                    }
                                                                                    Err(error) => set_todo_status.set(error),
                                                                                }
                                                                            }
                                                                        >
                                                                            {move || if todo_archive.get().groups.iter()
                                                                                .find(|item| item.id == group_id_for_completed_icon)
                                                                                .and_then(|item| item.tasks.iter().find(|item| item.id == task_id_for_completed_icon))
                                                                                .map(|item| item.completed)
                                                                                .unwrap_or(false) { "✓" } else { "" }}
                                                                        </button>
                                                                        <button
                                                                            class="todo-task-label"
                                                                            class:completed=move || todo_archive.get().groups.iter()
                                                                                .find(|item| item.id == group_id_for_class)
                                                                                .and_then(|item| item.tasks.iter().find(|item| item.id == task_id))
                                                                                .map(|item| item.completed)
                                                                                .unwrap_or(false)
                                                                            class:selected=move || todo_selected_group_id.get() == group_id_for_selection_class && todo_selected_task_id.get() == task_id_for_selection_class
                                                                            type="button"
                                                                            on:click=move |_| {
                                                                                set_todo_selected_group_id.set(group_id_for_select.clone());
                                                                                set_todo_selected_task_id.set(task_id_for_select.clone());
                                                                                set_todo_expanded_group_id.set(group_id_for_select.clone());
                                                                            }
                                                                        >
                                                                            {task.text.clone()}
                                                                        </button>
                                                                        <button
                                                                            class="todo-icon-button todo-delete-button"
                                                                            type="button"
                                                                            aria-label="Elimina attività"
                                                                            title="Elimina attività"
                                                                            on:click=move |_| {
                                                                                set_todo_delete_request.set((group_id_for_delete.clone(), task_id_for_delete.clone()));
                                                                            }
                                                                        >
                                                                            <img class="todo-action-icon" src="assets/icons/trash-2.svg" alt="" aria-hidden="true" />
                                                                        </button>
                                                                    </div>
                                                                }
                                                            }
                                                        />
                                                        <Show when=move || todo_archive.get().groups.iter()
                                                            .find(|item| item.id == group_id_for_empty)
                                                            .map_or(true, |item| item.tasks.is_empty())
                                                            fallback=|| ()>
                                                            <p class="todo-empty">"Questo gruppo non contiene ancora attività."</p>
                                                        </Show>
                                                    </div>
                                                }
                                            }
                                        />
                                    </Show>
                                </section>
                            </div>

                            <div class="todo-mobile-workspace" aria-label="To Do mobile">
                                <div class="todo-mobile-create">
                                    <div class="todo-create-row">
                                        <input
                                            class="todo-input"
                                            type="text"
                                            placeholder="Nuovo gruppo"
                                            autocomplete="off"
                                            bind:value=(todo_group_input, set_todo_group_input)
                                            on:keydown=move |event: web_sys::KeyboardEvent| {
                                                if event.key() == "Enter" {
                                                    event.prevent_default();
                                                    let mut archive = todo_archive.get();
                                                    match archive.add_group(&todo_group_input.get()) {
                                                        Ok(id) => {
                                                            set_todo_expanded_group_id.set(id.clone());
                                                            set_todo_selected_group_id.set(id);
                                                            set_todo_selected_task_id.set(String::new());
                                                            set_todo_group_input.set(String::new());
                                                            set_todo_task_focus_request.update(|request| *request += 1);
                                                            persist_todo_archive(archive, set_todo_archive, set_todo_status);
                                                        }
                                                        Err(error) => {
                                                            if error.starts_with("Esiste già ") {
                                                                todo_select_duplicate_group(
                                                                    &archive,
                                                                    &todo_group_input.get(),
                                                                    set_todo_selected_group_id,
                                                                    set_todo_selected_task_id,
                                                                    set_todo_expanded_group_id,
                                                                    set_todo_duplicate_target,
                                                                );
                                                                set_todo_duplicate_alert_open.set(true);
                                                            }
                                                            set_todo_status.set(error);
                                                        },
                                                    }
                                                }
                                            }
                                        />
                                        <button
                                            class="todo-button todo-add-button"
                                            type="button"
                                            on:click=move |_| {
                                                let mut archive = todo_archive.get();
                                                match archive.add_group(&todo_group_input.get()) {
                                                    Ok(id) => {
                                                        set_todo_expanded_group_id.set(id.clone());
                                                        set_todo_selected_group_id.set(id);
                                                        set_todo_selected_task_id.set(String::new());
                                                        set_todo_group_input.set(String::new());
                                                        set_todo_task_focus_request.update(|request| *request += 1);
                                                        persist_todo_archive(archive, set_todo_archive, set_todo_status);
                                                    }
                                                    Err(error) => {
                                                        if error.starts_with("Esiste già ") {
                                                                todo_select_duplicate_group(
                                                                    &archive,
                                                                    &todo_group_input.get(),
                                                                    set_todo_selected_group_id,
                                                                    set_todo_selected_task_id,
                                                                    set_todo_expanded_group_id,
                                                                    set_todo_duplicate_target,
                                                                );
                                                                set_todo_duplicate_alert_open.set(true);
                                                            }
                                                        set_todo_status.set(error);
                                                    },
                                                }
                                            }
                                            aria-label="Crea gruppo"
                                            title="Crea gruppo"
                                        >
                                            <img class="todo-button-icon" src="assets/icons/folder-plus.svg" alt="" aria-hidden="true" />
                                        </button>
                                    </div>
                                    <div class="todo-create-row">
                                        <input
                                            class="todo-input"
                                            type="text"
                                            placeholder="Nuova attività"
                                            autocomplete="off"
                                            node_ref=todo_task_input_mobile_ref
                                            bind:value=(todo_task_input, set_todo_task_input)
                                            on:keydown=move |event: web_sys::KeyboardEvent| {
                                                if event.key() == "Enter" {
                                                    event.prevent_default();
                                                    let group_id = todo_selected_group_id.get();
                                                    if group_id.is_empty() { return; }
                                                    let mut archive = todo_archive.get();
                                                    match archive.add_task(&group_id, &todo_task_input.get()) {
                                                        Ok(id) => {
                                                            set_todo_selected_task_id.set(id);
                                                            set_todo_expanded_group_id.set(group_id);
                                                            set_todo_task_input.set(String::new());
                                                            persist_todo_archive(archive, set_todo_archive, set_todo_status);
                                                        }
                                                        Err(error) => {
                                                            if error.starts_with("Esiste già ") {
                                                                            todo_select_duplicate_task(
                                                                                &archive,
                                                                                &group_id,
                                                                                &todo_task_input.get(),
                                                                                set_todo_selected_group_id,
                                                                                set_todo_selected_task_id,
                                                                                set_todo_expanded_group_id,
                                                                                set_todo_duplicate_target,
                                                                            );
                                                                            set_todo_duplicate_alert_open.set(true);
                                                                        }
                                                            set_todo_status.set(error);
                                                        },
                                                    }
                                                }
                                            }
                                        />
                                        <button
                                            class="todo-button todo-add-button"
                                            type="button"
                                            disabled=move || todo_selected_group_id.get().is_empty()
                                            on:click=move |_| {
                                                let group_id = todo_selected_group_id.get();
                                                if group_id.is_empty() { return; }
                                                let mut archive = todo_archive.get();
                                                match archive.add_task(&group_id, &todo_task_input.get()) {
                                                    Ok(id) => {
                                                        set_todo_selected_task_id.set(id);
                                                        set_todo_expanded_group_id.set(group_id);
                                                        set_todo_task_input.set(String::new());
                                                        persist_todo_archive(archive, set_todo_archive, set_todo_status);
                                                    }
                                                    Err(error) => {
                                                        if error.starts_with("Esiste già ") {
                                                                            todo_select_duplicate_task(
                                                                                &archive,
                                                                                &group_id,
                                                                                &todo_task_input.get(),
                                                                                set_todo_selected_group_id,
                                                                                set_todo_selected_task_id,
                                                                                set_todo_expanded_group_id,
                                                                                set_todo_duplicate_target,
                                                                            );
                                                                            set_todo_duplicate_alert_open.set(true);
                                                                        }
                                                        set_todo_status.set(error);
                                                    },
                                                }
                                            }
                                            aria-label="Aggiungi attività"
                                            title="Aggiungi attività"
                                        >
                                            <img class="todo-button-icon" src="assets/icons/list-plus.svg" alt="" aria-hidden="true" />
                                        </button>
                                    </div>
                                </div>

                                <div class="todo-mobile-group-list">
                                    <For
                                        each=move || todo_list_rows(&todo_archive.get(), &todo_expanded_group_id.get())
                                        key=|row| row.key.clone()
                                        children=move |row| view! {
                                            <TodoMobileRow
                                                row=row
                                                archive=todo_archive
                                                set_archive=set_todo_archive
                                                set_status=set_todo_status
                                                expanded_group_id=todo_expanded_group_id
                                                set_expanded_group_id=set_todo_expanded_group_id
                                                selected_group_id=todo_selected_group_id
                                                selected_task_id=todo_selected_task_id
                                                set_selected_group_id=set_todo_selected_group_id
                                                set_selected_task_id=set_todo_selected_task_id
                                                set_delete_request=set_todo_delete_request
                                                duplicate_highlight=todo_duplicate_highlight
                                            />
                                        }
                                    />
                                    <Show when=move || todo_archive.get().groups.is_empty() fallback=|| ()>
                                        <p class="todo-empty">"Non ci sono ancora gruppi. Creane uno, ad esempio Spesa."</p>
                                    </Show>
                                </div>
                            </div>

                            <p class="todo-status" role="status" aria-live="polite">
                                {move || todo_status.get()}
                            </p>
                        </section>
                    </Show>

                </div>

                <Show when=move || !todo_delete_request.get().0.is_empty() fallback=|| ()>
                    <div class="todo-confirm-overlay">
                        <section
                            class="todo-confirm-dialog"
                            role="alertdialog"
                            aria-modal="true"
                            aria-labelledby="todo-confirm-title"
                        >
                            <h2 id="todo-confirm-title">"Conferma eliminazione"</h2>
                            <p>
                                {move || {
                                    let (_, task_id) = todo_delete_request.get();
                                    if task_id.is_empty() {
                                        "Eliminare il gruppo e tutte le attività?".to_owned()
                                    } else {
                                        "Eliminare l'attività selezionata?".to_owned()
                                    }
                                }}
                            </p>
                            <div class="todo-confirm-actions">
                                <button
                                    class="todo-confirm-cancel"
                                    type="button"
                                    on:click=move |_| set_todo_delete_request.set((String::new(), String::new()))
                                >"Annulla"</button>
                                <button
                                    class="todo-confirm-delete"
                                    type="button"
                                    on:click=move |_| {
                                        let (group_id, task_id) = todo_delete_request.get();
                                        if group_id.is_empty() { return; }
                                        let mut archive = todo_archive.get();
                                        let result = if task_id.is_empty() {
                                            archive.delete_group(&group_id)
                                        } else {
                                            archive.delete_task(&group_id, &task_id)
                                        };
                                        match result {
                                            Ok(()) => {
                                                if task_id.is_empty() {
                                                    set_todo_selected_group_id.set(String::new());
                                                    set_todo_selected_task_id.set(String::new());
                                                    set_todo_expanded_group_id.set(String::new());
                                                } else if todo_selected_group_id.get() == group_id
                                                    && todo_selected_task_id.get() == task_id {
                                                    set_todo_selected_task_id.set(String::new());
                                                }
                                                persist_todo_archive(archive, set_todo_archive, set_todo_status);
                                            }
                                            Err(error) => set_todo_status.set(error),
                                        }
                                        set_todo_delete_request.set((String::new(), String::new()));
                                    }
                                >"Elimina"</button>
                            </div>
                        </section>
                    </div>
                </Show>

                <Show when=move || todo_duplicate_alert_open.get() fallback=|| ()>
                    <div class="todo-confirm-overlay">
                        <section
                            class="todo-confirm-dialog"
                            role="alertdialog"
                            aria-modal="true"
                            aria-labelledby="todo-duplicate-title"
                        >
                            <h2 id="todo-duplicate-title">"Elemento già presente"</h2>
                            <p>{move || todo_status.get()}</p>
                            <div class="todo-confirm-actions">
                                <button
                                    class="todo-confirm-continue"
                                    type="button"
                                    on:click=move |_| {
                                        let target = todo_duplicate_target.get();
                                        set_todo_duplicate_alert_open.set(false);
                                        set_todo_status.set(String::new());
                                        trigger_todo_duplicate_highlight(target, set_todo_duplicate_highlight);
                                    }
                                >"OK"</button>
                            </div>
                        </section>
                    </div>
                </Show>

                <Show when=move || todo_import_confirm_open.get() fallback=|| ()>
                    <div class="todo-confirm-overlay">
                        <section
                            class="todo-confirm-dialog"
                            role="alertdialog"
                            aria-modal="true"
                            aria-labelledby="todo-import-confirm-title"
                        >
                            <h2 id="todo-import-confirm-title">"Conferma importazione"</h2>
                            <p>"L'importazione sostituirà l'archivio locale. Vuoi continuare?"</p>
                            <div class="todo-confirm-actions">
                                <button
                                    class="todo-confirm-cancel"
                                    type="button"
                                    on:click=move |_| set_todo_import_confirm_open.set(false)
                                >"Annulla"</button>
                                <button
                                    class="todo-confirm-continue"
                                    type="button"
                                    on:click=move |_| {
                                        set_todo_import_confirm_open.set(false);
                                        if let Some(input) = todo_import_input.get() { input.click(); }
                                    }
                                >"Continua"</button>
                            </div>
                        </section>
                    </div>
                </Show>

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


/// Apre il database IndexedDB privato di questa origine browser.
async fn open_todo_database() -> Result<Rexie, String> {
    Rexie::builder("ciao-gui-local")
        .version(1)
        .add_object_store(ObjectStore::new("todo"))
        .build()
        .await
        .map_err(|error| format!("apertura IndexedDB fallita: {error}"))
}

/// Legge l'archivio corrente dal database del browser.
async fn load_todo_archive() -> Result<TodoArchive, String> {
    let database = open_todo_database().await?;
    let transaction = database
        .transaction(&["todo"], TransactionMode::ReadOnly)
        .map_err(|error| format!("transazione IndexedDB fallita: {error}"))?;
    let store = transaction
        .store("todo")
        .map_err(|error| format!("archivio IndexedDB non disponibile: {error}"))?;
    let value = store
        .get(wasm_bindgen::JsValue::from_str("current"))
        .await
        .map_err(|error| format!("lettura IndexedDB fallita: {error}"))?;
    transaction
        .done()
        .await
        .map_err(|error| format!("chiusura lettura IndexedDB fallita: {error}"))?;
    database.close();

    match value {
        Some(value) => serde_wasm_bindgen::from_value(value)
            .map_err(|error| format!("archivio IndexedDB non valido: {error}")),
        None => Ok(TodoArchive::new()),
    }
}

/// Salva l'intero archivio dopo ogni modifica.
async fn save_todo_archive(archive: &TodoArchive) -> Result<(), String> {
    let database = open_todo_database().await?;
    let transaction = database
        .transaction(&["todo"], TransactionMode::ReadWrite)
        .map_err(|error| format!("transazione IndexedDB fallita: {error}"))?;
    let store = transaction
        .store("todo")
        .map_err(|error| format!("archivio IndexedDB non disponibile: {error}"))?;
    let value = serde_wasm_bindgen::to_value(archive)
        .map_err(|error| format!("conversione archivio fallita: {error}"))?;
    store
        .put(&value, Some(&wasm_bindgen::JsValue::from_str("current")))
        .await
        .map_err(|error| format!("scrittura IndexedDB fallita: {error}"))?;
    transaction
        .done()
        .await
        .map_err(|error| format!("salvataggio IndexedDB fallito: {error}"))?;
    database.close();
    Ok(())
}

/// Aggiorna subito la UI e persiste in modo asincrono.
fn persist_todo_archive(
    archive: TodoArchive,
    set_archive: WriteSignal<TodoArchive>,
    set_status: WriteSignal<String>,
) {
    set_archive.set(archive.clone());
    set_status.set("Salvataggio locale…".to_owned());
    spawn_local(async move {
        match save_todo_archive(&archive).await {
            Ok(()) => set_status.set("Modifiche salvate in questo browser.".to_owned()),
            Err(error) => set_status.set(format!("Salvataggio non riuscito: {error}")),
        }
    });
}

/// Restituisce un intero casuale compreso tra 1 e 100 usando il browser.
fn random_number() -> u32 {
    (js_sys::Math::random() * 100.0).floor() as u32 + 1
}

fn main() {
    // Monta l'applicazione Web nel body del documento HTML.
    leptos::mount::mount_to_body(App);
}
