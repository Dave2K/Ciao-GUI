slint::include_modules!();

pub fn run() -> Result<(), slint::PlatformError> {
    let window = MainWindow::new()?;
    let window_weak = window.as_weak();

    window.on_greet(move |name, source| {
        if let Some(window) = window_weak.upgrade() {
            window.set_debug_status(format!("BREAKPOINT GREET: {source}").into());
            let message = ciao_core::greeting(name.as_str());
            window.set_greeting(message.into());
        }
    });

    window.run()
}

#[cfg(target_os = "android")]
#[unsafe(no_mangle)]
fn android_main(app: slint::android::AndroidApp) {
    slint::android::init(app).expect("Could not initialize Slint on Android");
    run().expect("Could not run Ciao-GUI on Android");
}
