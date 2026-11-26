# Ciao-GUI

A small Rust application that asks for a name and displays a greeting.

The project demonstrates two UI front ends sharing the same Rust application logic:

- **Native UI:** Slint, intended for Linux, Windows, macOS, Android, and iOS.
- **Web UI:** Leptos with client-side rendering (WebAssembly).

## Workspace layout

```text
ciao-gui/
├── apps/
│   ├── native/       # Slint application
│   └── web/          # Leptos WebAssembly application
├── crates/
│   └── ciao-core/    # Shared greeting logic
├── Cargo.toml
└── README.md
```

## Run the native desktop application

From the repository root:

```sh
cargo run -p ciao-gui-native
```

The native application uses Slint. The same Slint UI and Rust logic are the basis for the future Android and iOS packages; their platform packaging and signing configuration will be added separately.

## Run the Web application

Install the WebAssembly target and Trunk once:

```sh
rustup target add wasm32-unknown-unknown
cargo install trunk
```

Then start the development server:

```sh
cd apps/web
trunk serve --open
```

Trunk serves the Leptos application locally. To create a production build:

```sh
trunk build --release
```

The generated static site is written to `apps/web/dist/`.

## Test the shared Rust logic

From the repository root:

```sh
cargo test -p ciao-core
```

## Build output directories

Keep build artifacts outside the shared repository. Set `CARGO_TARGET_DIR` to a system-local directory before building, for example:

- Linux: `~/source/linux/ciao-gui`
- Windows: `%USERPROFILE%\source\windows\ciao-gui`
- macOS: `~/source/macos/ciao-gui`

Do not commit local OS-specific Cargo configuration or generated `target` and `dist` directories.

## Mobile targets

Slint supports Android and iOS. The mobile toolchains and packaging projects will be configured after the desktop and Web versions have been built and tested.

- Android requires the Android SDK, NDK, and an Android Rust target.
- iOS requires Xcode and the iOS Rust targets; packaging and signing are handled through Xcode tooling.

## Licensing note

Before distributing a proprietary application that uses Slint, review Slint's current licensing options and obligations.
