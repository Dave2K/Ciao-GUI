//! Logica condivisa dalle interfacce native Slint e Web Leptos.
//!
//! # Esempio: gioco
//!
//! ```
//! use ciao_core::{GuessGame, GuessOutcome};
//!
//! let mut game = GuessGame::new(42);
//! assert_eq!(
//!     game.submit_guess("42", || 17),
//!     GuessOutcome::Correct { attempts: 1 },
//! );
//! ```
//!
//! # Esempio: archivio To Do
//!
//! ```
//! use ciao_core::TodoArchive;
//!
//! let mut archive = TodoArchive::new();
//! let group = archive.add_group("Spesa").unwrap();
//! let task = archive.add_task(&group, "Pane").unwrap();
//! assert!(archive.toggle_task(&group, &task).unwrap());
//!
//! let json = archive.to_json().unwrap();
//! let restored = TodoArchive::from_json(&json).unwrap();
//! assert_eq!(restored.groups[0].tasks[0].text, "Pane");
//! ```

mod greeting;
mod guess;
mod todo;

pub use greeting::{prepare_greeting, GreetingOutcome};
pub use guess::{GuessGame, GuessOutcome};
pub use todo::{TODO_SCHEMA_VERSION, TodoArchive, TodoError, TodoGroup, TodoTask};

