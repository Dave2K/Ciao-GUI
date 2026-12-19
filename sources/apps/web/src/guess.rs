//! Pagina del gioco "Indovina un numero" nella versione Web.

use leptos::{html, prelude::*};

use ciao_core::GuessGame;
use ciao_i18n::{guess_outcome_message, Locale};

pub(super) fn random_number() -> u32 {
    (js_sys::Math::random() * 100.0).floor() as u32 + 1
}

/// Aggiunge una cifra dal tastierino, mantenendo lo stesso limite di tre cifre del Native.
fn append_guess_digit(
    guess_input: ReadSignal<String>,
    set_guess_input: WriteSignal<String>,
    digit: char,
) {
    let mut value = guess_input.get();
    if value.chars().count() < 3 {
        value.push(digit);
        set_guess_input.set(value);
    }
}

/// Rimuove l'ultima cifra inserita nel tastierino.
fn delete_last_guess_digit(
    guess_input: ReadSignal<String>,
    set_guess_input: WriteSignal<String>,
) {
    let mut value = guess_input.get();
    value.pop();
    set_guess_input.set(value);
}

#[component]
pub(super) fn GuessPage(
    guess_input: ReadSignal<String>,
    set_guess_input: WriteSignal<String>,
    game_message: ReadSignal<String>,
    set_game_message: WriteSignal<String>,
    guess_game: ReadSignal<GuessGame>,
    set_guess_game: WriteSignal<GuessGame>,
    guess_input_ref: NodeRef<html::Input>,
) -> impl IntoView {
    view! {
        <section class="page guess-page" aria-labelledby="guess-title">
            <h1 id="guess-title">"Indovina il numero!"</h1>
            <p class="instruction">"Ho pensato a un numero da 1 a 100."</p>

            <form class="form" on:submit=move |event: leptos::ev::SubmitEvent| {
                event.prevent_default();
                let input = guess_input.get();
                let mut game = guess_game.get();
                let outcome = game.submit_guess(&input, random_number);
                set_guess_game.set(game);
                set_game_message.set(guess_outcome_message(Locale::default(), outcome));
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
                    node_ref=guess_input_ref
                />
                <div class="guess-keypad" role="group" aria-label="Tastierino numerico">
                    <button class="guess-key" type="button" on:click=move |_| append_guess_digit(guess_input, set_guess_input, '1')>"1"</button>
                    <button class="guess-key" type="button" on:click=move |_| append_guess_digit(guess_input, set_guess_input, '2')>"2"</button>
                    <button class="guess-key" type="button" on:click=move |_| append_guess_digit(guess_input, set_guess_input, '3')>"3"</button>
                    <button class="guess-key" type="button" on:click=move |_| append_guess_digit(guess_input, set_guess_input, '4')>"4"</button>
                    <button class="guess-key" type="button" on:click=move |_| append_guess_digit(guess_input, set_guess_input, '5')>"5"</button>
                    <button class="guess-key" type="button" on:click=move |_| append_guess_digit(guess_input, set_guess_input, '6')>"6"</button>
                    <button class="guess-key" type="button" on:click=move |_| append_guess_digit(guess_input, set_guess_input, '7')>"7"</button>
                    <button class="guess-key" type="button" on:click=move |_| append_guess_digit(guess_input, set_guess_input, '8')>"8"</button>
                    <button class="guess-key" type="button" on:click=move |_| append_guess_digit(guess_input, set_guess_input, '9')>"9"</button>
                    <button class="guess-key guess-key-clear" type="button" aria-label="Cancella numero" on:click=move |_| set_guess_input.set(String::new())>"C"</button>
                    <button class="guess-key" type="button" on:click=move |_| append_guess_digit(guess_input, set_guess_input, '0')>"0"</button>
                    <button class="guess-key guess-key-backspace" type="button" aria-label="Cancella ultima cifra" on:click=move |_| delete_last_guess_digit(guess_input, set_guess_input)>"⌫"</button>
                </div>
                <button class="primary-button" type="submit">"Prova"</button>
            </form>

            <p class="game-message" role="status" aria-live="polite">
                {move || game_message.get()}
            </p>
        </section>
    }
}
