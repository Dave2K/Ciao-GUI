# Traduzioni dei widget Slint

Il catalogo applicativo `ciao-i18n` non traduce automaticamente le stringhe interne dei widget standard Slint. Per le voci marcate da Slint con `@tr`, il Native incorpora cataloghi Gettext `.po` nel binario.

## Configurazione

Catalogo italiano:

```
sources/apps/native/translations/it/LC_MESSAGES/ciao-gui-native.po
```

- Lingua: `it`.
- Dominio: `ciao-gui-native`, uguale al package Cargo Native.
- Contesti: `TextEditBase` e `TextEdit` per gli stili desktop e Cupertino.
- `sources/apps/native/build.rs` configura `with_bundled_translations("translations")`.
- `sources/apps/native/src/lib.rs` seleziona esplicitamente `it` tramite `slint::select_bundled_translation("it")`.

Il menu contestuale traduce Undo/Redo/Cut/Copy/Paste/Select All in Annulla/Ripeti/Taglia/Copia/Incolla/Seleziona tutto. La traduzione non cambia il comportamento nativo di selezione e clipboard.

## Regole

- Non confondere le stringhe dei widget Slint con i messaggi applicativi in `ciao-i18n`.
- I dialoghi di errore usano testo selezionabile/copiabile; dialoghi informativi e conferme non devono esserlo.
- Dopo aggiornamenti Slint verificare che contesti e stringhe siano ancora corretti.
- Verificare ogni stile e target Native separatamente; un controllo su Windows non certifica Android o iOS.

**Cronologia introdotta:** 2026-12-21 17:29 (Europe/Rome).