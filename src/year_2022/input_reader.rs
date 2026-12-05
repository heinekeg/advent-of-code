use std::env;
use std::fs;
use std::path::PathBuf;

// Cargo sets CARGO_MANIFEST_DIR to the package dir (src/year_2022).
// The data files live at <manifest>/days/dayN.data, so reads no longer
// depend on the current working directory.
fn manifest_dir() -> PathBuf {
    PathBuf::from(env::var("CARGO_MANIFEST_DIR").unwrap())
}

pub fn read_file_in_manifest_dir(file: &str) -> String {
    let file_path = manifest_dir().join(file);
    fs::read_to_string(file_path).unwrap()
}

pub fn read_input_file(day: u8) -> String {
    read_file_in_manifest_dir(&format!("days/day{}.data", day))
}
