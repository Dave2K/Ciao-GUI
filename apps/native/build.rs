fn main() {
    // Passing the project directory makes slint-build load
    // slint-project.json, including the configured language edition.
    slint_build::compile(".")
        .expect("Could not compile the Slint user interface");
}
