fn main() {
    slint_build::compile("ui/main.slint")
        .expect("Could not compile the Slint user interface");
}
