//! Pagina del gioco "Indovina un numero" nella versione Web.

use leptos::{html, prelude::*};

use ciao_core::GuessGame;

pub(super) fn random_number() -> u32 {
    (js_sys::Math::random() * 100.0).floor() as u32 + 1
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
                                    node_ref=guess_input_ref
                                />
                                <button class="primary-button" type="submit">"Prova"</button>
                            </form>

                            <p class="game-message" role="status" aria-live="polite">
                                {move || game_message.get()}
                            </p>
                        </section>
    }
}
