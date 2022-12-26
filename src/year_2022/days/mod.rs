mod day1;
mod day2;
mod day3;

pub fn run(day: u8) {
    match day {
        1 => day1::run(),
        2 => day2::run(),
        3 => day3::run(),
        _ => println!("Invalid day"),
    }
}
