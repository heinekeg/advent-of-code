use std::path::PathBuf;

use std::env;
use std::fs;

fn get_current_working_dir() -> PathBuf {
    return env::current_dir().unwrap();
}

pub fn read_file_in_cwd(file: &str) -> String {
    let file_path = get_current_working_dir().join(file);
    return fs::read_to_string(file_path).unwrap();
}

pub fn read_input_file(year: u16, day: u8) -> String {
    read_file_in_cwd(
        &format!(
            "src/year_{}/days/day{}.data",
            year.to_owned(),
            day.to_owned()
        )
        .to_owned(),
    )
}
