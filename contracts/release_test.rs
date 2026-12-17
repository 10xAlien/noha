use super::std;

// Shared by the account suites. Developer builds take precedence over the shipped Wasm.
pub fn load(name: &str) -> std::vec::Vec<u8> {
    let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("..");
    let built = root.join("target/wasm32v1-none/release").join(name);
    let path = if built.exists() {
        built
    } else {
        root.join("release").join(name)
    };
    std::fs::read(path).expect("restore contracts/release or rebuild with make contracts")
}
