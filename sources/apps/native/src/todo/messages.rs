//! Adattatore dei messaggi To Do per l'interfaccia nativa.

use ciao_core::TodoError;
use ciao_i18n::{Locale, todo_error_message as catalog_todo_error_message};

pub(super) fn todo_error_message(error: &TodoError) -> String {
    catalog_todo_error_message(Locale::default(), error)
}
