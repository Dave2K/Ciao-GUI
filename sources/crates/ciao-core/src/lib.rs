//! Logica condivisa dalle interfacce native Slint e Web Leptos.

mod greeting;
mod guess;
mod todo;

pub use greeting::{GreetingOutcome, prepare_greeting};
pub use guess::{GuessGame, GuessOutcome};
pub use todo::{TODO_SCHEMA_VERSION, TodoArchive, TodoError, TodoGroup, TodoTask};

#[cfg(test)]
mod tests;
